#!/usr/bin/env python3
"""Finite loopback-only W0 service fixture. No ROS authority or device interface.

This diagnostic worker IPC is not the production inference API or E1 profile.
It uses a disposable, mode-0600 synthetic key and bounded frames/connections.
Client receipt time owns expiry. Fault injection is explicit and lab-only.
"""
import argparse
import asyncio
import hashlib
import hmac
import json
import os
import pathlib
import socket
import stat
import struct
import time

REVISION = 'e2-w0-native-v1'
MAX_FRAME = 4096
DEADLINE_NS = 1_000_000_000
FIELDS = {'kind', 'role', 'session', 'seq', 'created_ns', 'deadline_ns',
          'token', 'schema', 'worker', 'input_age_ms', 'fault'}
FAULTS = {'none', 'delay', 'late', 'wrong_schema', 'wrong_worker',
          'bad_token', 'duplicate', 'crash'}


def read_key(path):
    p = pathlib.Path(path)
    if p.is_symlink() or not p.is_file() or stat.S_IMODE(p.stat().st_mode) != 0o600:
        raise ValueError('regular mode-0600 synthetic key required')
    key = p.read_bytes()
    if len(key) != 32:
        raise ValueError('32-byte synthetic key required')
    return key


def packet(key, body):
    text = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False)
    raw = json.dumps([text, hmac.new(key, text.encode(), hashlib.sha256).hexdigest()],
                     separators=(',', ':')).encode()
    if len(raw) > MAX_FRAME:
        raise ValueError('frame bound')
    return struct.pack('!I', len(raw))+raw


def verified(key, raw):
    if len(raw) > MAX_FRAME:
        raise ValueError('frame bound')
    pair = json.loads(raw)
    if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) for s in pair):
        raise ValueError('envelope')
    text, tag = pair
    if not hmac.compare_digest(hmac.new(key, text.encode(), hashlib.sha256).hexdigest(), tag):
        raise ValueError('authentication')
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError('body')
    return value


def request(session, seq, fault='none'):
    now = time.monotonic_ns()
    return dict(kind='w0_request', role='client', session=session, seq=seq,
                created_ns=now, deadline_ns=now+DEADLINE_NS,
                token=hashlib.sha256(str(seq).encode()).hexdigest()+'00'*8,
                schema=1, worker=REVISION, input_age_ms=0, fault=fault)


def result_reason(reply, req, received_ns, *, cancelled=False, revoked=False):
    if cancelled:
        return 'cancelled'
    if revoked:
        return 'revoked'
    if received_ns >= req['deadline_ns']:
        return 'expired'
    if (reply.get('kind') != 'w0_result' or reply.get('role') != 'worker'
            or reply.get('session') != req['session'] or type(reply.get('seq')) is not int
            or reply.get('seq') != req['seq']):
        return 'context'
    if type(reply.get('schema')) is not int or reply.get('schema') != 1 or reply.get('worker') != REVISION:
        return 'schema_or_worker'
    if reply.get('deadline_ns') != req['deadline_ns']:
        return 'deadline_binding'
    if reply.get('status') != 'OK':
        return reply.get('status', 'invalid_status')
    if reply.get('token') != req['token']:
        return 'wrong_token'
    return 'usable'


def exchange(port, key, req, *, observe_ms=0, cancelled=False, revoked=False, corrupt=False):
    """One client transaction, with bounded diagnostic observation after expiry.

    The observation extension never changes acceptance or the original deadline.
    Normal calls have no extension. Duplicate replies can cause at most one use.
    """
    start = req['created_ns']
    stop = req['deadline_ns']+int(observe_ms*1e6)
    replies = []
    accepted = False
    error = None
    data = packet(key, req)
    if corrupt:
        data = data[:-3]+bytes([data[-3] ^ 1])+data[-2:]
    try:
        with socket.socket() as sock:
            sock.settimeout(max(.001, (stop-time.monotonic_ns())/1e9))
            sock.connect(('127.0.0.1', port))
            sock.sendall(data)
            def receive(n):
                raw = b''
                while len(raw) < n:
                    remaining = (stop-time.monotonic_ns())/1e9
                    if remaining <= 0:
                        raise TimeoutError('original deadline or diagnostic observation ended')
                    sock.settimeout(remaining)
                    chunk = sock.recv(n-len(raw))
                    if not chunk:
                        raise EOFError('worker closed')
                    raw += chunk
                return raw
            while len(replies) < 2:
                size = struct.unpack('!I', receive(4))[0]
                if size > MAX_FRAME:
                    raise ValueError('response frame bound')
                raw = receive(size)
                stamp = time.monotonic_ns()
                try:
                    value = verified(key, raw)
                    reason = result_reason(value, req, stamp,
                                           cancelled=cancelled() if callable(cancelled) else cancelled,
                                           revoked=revoked() if callable(revoked) else revoked)
                except (ValueError, TypeError, KeyError):
                    reason = 'invalid_response'
                if reason == 'usable':
                    if accepted:
                        reason = 'duplicate'
                    else:
                        accepted = True
                replies.append(dict(reason=reason, elapsed_ms=(stamp-start)/1e6))
    except EOFError:
        pass
    except (OSError, ValueError, TimeoutError) as exc:
        error = type(exc).__name__
    return dict(seq=req['seq'], usable=accepted, replies=replies, error=error,
                terminal='OK' if accepted else (replies[0]['reason'] if replies else 'UNAVAILABLE'),
                elapsed_ms=(time.monotonic_ns()-start)/1e6)


class Worker:
    def __init__(self, key, session, faults=False):
        self.key, self.session, self.faults = key, session, faults
        self.busy = False
        self.connections = 0
        self.high_connections = 0
        self.high_executing = 0
        self.last_seq = -1
        self.counts = {}

    def count(self, status):
        self.counts[status] = self.counts.get(status, 0)+1
        if self.faults:
            print(json.dumps(dict(event='worker_counter', status=status,
                                  count=self.counts[status])), flush=True)

    async def handle(self, reader, writer):
        if self.connections >= 2:
            self.count('connection_cap')
            writer.close()
            await writer.wait_closed()
            return
        self.connections += 1
        self.high_connections = max(self.high_connections, self.connections)
        running = False
        try:
            async def frame():
                size = struct.unpack('!I', await reader.readexactly(4))[0]
                if size > MAX_FRAME:
                    raise ValueError('frame bound')
                return await reader.readexactly(size)
            raw = await asyncio.wait_for(frame(), .25)
            try:
                req = verified(self.key, raw)
            except (ValueError, TypeError):
                self.count('unauthenticated')
                return
            now = time.monotonic_ns()
            status = 'OK'
            if (set(req) != FIELDS or req.get('kind') != 'w0_request'
                    or req.get('role') != 'client' or req.get('session') != self.session):
                status = 'POLICY_DENIED'
            elif (type(req['seq']) is not int or req['seq'] <= self.last_seq
                  or type(req['schema']) is not int or req['schema'] != 1 or req['worker'] != REVISION):
                status = 'INVALID'
            elif (type(req['created_ns']) is not int or type(req['deadline_ns']) is not int
                  or req['deadline_ns']-req['created_ns'] != DEADLINE_NS
                  or req['created_ns'] > now or now >= req['deadline_ns']):
                status = 'TIMEOUT'
            elif (not isinstance(req['token'], str) or len(req['token']) != 80
                  or any(c not in '0123456789abcdef' for c in req['token'])
                  or type(req['input_age_ms']) is not int or not 0 <= req['input_age_ms'] < 1000):
                status = 'INVALID'
            elif req['fault'] not in FAULTS or (req['fault'] != 'none' and not self.faults):
                status = 'POLICY_DENIED'
            else:
                self.last_seq = req['seq']
                if self.busy:
                    status = 'OVERLOADED'
                else:
                    self.busy = running = True
                    self.high_executing = 1
                    fault = req['fault']
                    if self.faults:
                        print(json.dumps(dict(event='request_admitted', seq=req['seq'],
                                              fault=fault, t_ns=now)), flush=True)
                    if fault == 'crash':
                        print(json.dumps(dict(event='injected_crash', seq=req['seq'])), flush=True)
                        os._exit(23)
                    if fault in ('delay', 'late'):
                        await asyncio.sleep(.3 if fault == 'delay' else 1.1)
            reply = dict(kind='w0_result', role='worker', session=self.session,
                         seq=req.get('seq'), schema=1, worker=REVISION, status=status,
                         token=req.get('token', ''), deadline_ns=req.get('deadline_ns'))
            if running:
                fault = req['fault']
                if fault == 'wrong_schema':
                    reply['schema'] = 2
                elif fault == 'wrong_worker':
                    reply['worker'] = 'unregistered-worker'
                elif fault == 'bad_token':
                    reply['token'] = '00'*40
            self.count(status)
            writer.write(packet(self.key, reply))
            if running and req['fault'] == 'duplicate':
                writer.write(packet(self.key, reply))
            await writer.drain()
        except (ValueError, TypeError, KeyError, asyncio.TimeoutError,
                asyncio.IncompleteReadError, ConnectionError):
            self.count('malformed_or_closed')
        finally:
            if running:
                self.busy = False
            self.connections -= 1
            writer.close()
            try:
                await writer.wait_closed()
            except ConnectionError:
                pass


async def serve(args):
    worker = Worker(read_key(args.key_file), args.session, args.faults_enabled)
    server = await asyncio.start_server(worker.handle, '127.0.0.1', 0,
                                        limit=MAX_FRAME+4, backlog=2)
    print(json.dumps(dict(event='ready', port=server.sockets[0].getsockname()[1],
                          revision=REVISION)), flush=True)
    async with server:
        await asyncio.sleep(args.duration)
    server.close()
    await server.wait_closed()
    # Finite normal runs stop only after their client has finished and drained.
    await asyncio.sleep(1.2)
    print(json.dumps(dict(event='worker_summary', counts=worker.counts,
                          max_connections=worker.high_connections,
                          max_executing=worker.high_executing,
                          active_at_end=worker.connections)), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--key-file', required=True)
    p.add_argument('--session', required=True)
    p.add_argument('--duration', type=float, required=True)
    p.add_argument('--faults-enabled', action='store_true')
    a = p.parse_args()
    if not 0 < a.duration <= 420 or len(a.session) != 32 or any(c not in '0123456789abcdef' for c in a.session):
        p.error('bounded duration and synthetic hex session required')
    asyncio.run(serve(a))


if __name__ == '__main__':
    main()
