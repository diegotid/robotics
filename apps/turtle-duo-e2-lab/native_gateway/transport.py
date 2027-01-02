"""Finite mutually pinned TLS channel and bounded, nonblocking application IO.

Limits cover application work/payloads, not an unmeasured TLS/kernel RSS bound.
Any protocol/queue/deadline failure permanently retires this channel object.
"""
from collections import deque
import hashlib
import json
import os
import socket
import ssl
import stat
import struct
import time

FRAME = 16384
FRAMES = 8
BUFFER = 131072
FRAME_NS = 100_000_000
RPC_NS = 500_000_000
ALPN = 'quillo-e2-native/1'


def strict_json(data):
    # Bound nesting before recursive decoder work; quoted braces do not count.
    depth = 0; quoted = False; escaped = False
    for byte in data:
        if quoted:
            if escaped: escaped = False
            elif byte == 92: escaped = True
            elif byte == 34: quoted = False
        elif byte == 34: quoted = True
        elif byte in (91, 123):
            depth += 1
            if depth > 24: raise ValueError('JSON nesting bound')
        elif byte in (93, 125): depth -= 1
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: raise ValueError('duplicate JSON field')
            result[key] = value
        return result
    def integer(value):
        if len(value) > 20: raise ValueError('JSON integer parse bound')
        return int(value)
    return json.loads(data, object_pairs_hook=pairs, parse_int=integer,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def context(server, ca, cert, key):
    for path in (ca, cert, key):
        info = path.lstat(); parent = path.parent.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 16384
                or not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid()
                or stat.S_IMODE(parent.st_mode) != 0o700):
            raise PermissionError('private synthetic TLS files required')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False  # Exact DER pin below, plus CA and purpose verification.
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.options |= ssl.OP_NO_COMPRESSION
    ctx.set_ciphers('ECDHE+AESGCM:ECDHE+CHACHA20')
    ctx.set_alpn_protocols([ALPN])
    ctx.load_verify_locations(cafile=str(ca))
    ctx.load_cert_chain(str(cert), str(key))
    return ctx


def authenticate(raw, ctx, server, pin):
    """One bounded handshake. Caller owns at most one listener backlog slot."""
    raw.settimeout(.5)
    raw.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 8192)
    raw.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8192)
    raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock = None
    try:
        sock = ctx.wrap_socket(raw, server_side=server)
        if sock.selected_alpn_protocol() != ALPN or hashlib.sha256(sock.getpeercert(binary_form=True)).hexdigest() != pin:
            raise PermissionError('unapproved TLS peer/role')
        sock.setblocking(False)
        return sock
    except BaseException:
        (sock or raw).close()
        raise


class Channel:
    def __init__(self, sock, session, role, clock=time.monotonic_ns):
        if role not in ('pi', 'mac'): raise ValueError('role')
        self.sock, self.session, self.role, self.clock = sock, session, role, clock
        self.queue = deque(); self.writing = None; self.reading = bytearray()
        self.want = 4; self.started = None; self.rx = self.tx = 0
        self.closed = False; self.reason = None; self.queued_bytes = 0
        self.events = []; self.lost = 0; self.peak_frames = self.peak_bytes = 0

    def record(self, event, **values):
        if len(self.events) < 2000: self.events.append(dict(event=event, at_ns=self.clock(), **values))
        else: self.lost += 1

    def close(self, reason='explicit close'):
        if not self.closed:
            self.closed = True; self.reason = reason
            self.record('channel_retired', reason=reason, withdrawn=len(self.queue)+bool(self.writing))
            self.queue.clear(); self.writing = None; self.reading.clear(); self.queued_bytes = 0
            self.sock.close()  # No blocking TLS unwrap/shutdown handshake.

    def fail(self, reason):
        self.close(reason)
        raise ConnectionError(reason)

    def enqueue(self, payload, *, priority=False):
        if self.closed: raise ConnectionError('retired channel')
        # Keep seq first so its single reserved token can be replaced at dequeue.
        # Retain immutable encoded bytes, never caller-owned mutable dictionaries.
        row = dict(seq=str(2**64-1))
        row.update(payload); row.update(version='1', session=self.session, seq=str(2**64-1))
        data = json.dumps(row, separators=(',', ':'), allow_nan=False).encode('ascii')
        count = len(self.queue) + bool(self.writing)
        if len(data) > FRAME or count >= (FRAMES if priority else FRAMES-1) or self.queued_bytes+len(data)+4 > BUFFER:
            self.fail('outbound frame/queue overflow')
        item = [data, self.clock()+FRAME_NS, len(data)+4, priority]
        # A reserved stop/cancel slot precedes unstarted work. Sequence is assigned
        # only when selected; no live-authority frame is silently coalesced.
        if priority: self.queue.appendleft(item)
        else: self.queue.append(item)
        self.queued_bytes += item[2]
        self.peak_frames = max(self.peak_frames, count+1)
        self.peak_bytes = max(self.peak_bytes, self.queued_bytes)

    def pump(self, receive):
        if self.closed: return
        try:
            stamp = self.clock()
            if self.started is not None and stamp >= self.started+FRAME_NS: self.fail('incomplete frame expired')
            if any(stamp >= item[1] for item in self.queue): self.fail('queued frame expired')
            if self.writing is None and self.queue:
                data, deadline, reserved, _ = self.queue.popleft(); self.tx += 1
                if self.tx >= 2**64: self.fail('sequence exhausted')
                data = data.replace(b'"seq":"18446744073709551615"', b'"seq":"'+str(self.tx).encode()+b'"', 1)
                self.writing = [struct.pack('!I', len(data))+data, 0, deadline, reserved]
            if self.writing:
                data, pos, deadline, reserved = self.writing
                if stamp >= deadline: self.fail('blocked write expired')
                try:
                    sent = self.sock.send(memoryview(data)[pos:])
                    if not sent: self.fail('zero TLS write')
                    self.writing[1] += sent
                    if self.writing[1] == len(data):
                        self.queued_bytes -= reserved; self.writing = None
                except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError): pass
            # Fixed parser budget per pump; recv allocation never exceeds FRAME.
            for _ in range(8):
                try: data = self.sock.recv(self.want-len(self.reading))
                except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError): break
                if not data: self.fail('TLS peer disconnected')
                if self.started is None: self.started = self.clock()
                self.reading.extend(data)
                if len(self.reading) != self.want: break
                if self.want == 4:
                    self.want = struct.unpack('!I', self.reading)[0]; self.reading.clear()
                    if not 4 < self.want <= FRAME: self.fail('frame length bound')
                else:
                    row = strict_json(bytes(self.reading)); self.reading.clear(); self.want = 4; self.started = None
                    required = {'version', 'session', 'seq', 'id', 'method', 'kind', 'body', 'canonical'}
                    if not isinstance(row, dict) or set(row) != required or row['version'] != '1' or row['session'] != self.session or row['seq'] != str(self.rx+1) or self.rx+1 >= 2**64:
                        self.fail('frame binding/sequence/fields')
                    self.rx += 1; receive(row)
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            self.close(type(exc).__name__)
            raise


class RPC:
    """Connection-local IDs, original local deadlines, no retry or reconnection.

    Application bodies are typed/validated by the two endpoint dispatchers.
    """
    def __init__(self, channel):
        self.channel = channel; self.next_id = 0; self.pending = {}; self.seen = set()
        self.responses = {}; self.notifications = deque(); self.retired = False

    def send(self, method, body, *, canonical='', kind='request', timeout_ns=RPC_NS):
        self.check()
        if method in ('pair', 'clock') and any(v[0] in ('pair', 'clock') for v in self.pending.values()):
            self.channel.fail('pair/clock already outstanding')
        if len(self.pending)+len(self.responses) >= 8 or not 0 < timeout_ns <= 5_000_000_000:
            self.channel.fail('operation bound')
        self.next_id += 1
        if self.next_id > 1024: self.channel.fail('finite request budget')
        rid = str(self.next_id)
        try:
            self.channel.enqueue(dict(id=rid, method=method, kind=kind, body=body, canonical=canonical),
                                 priority=method in ('stop', 'stop_topic', 'cancel'))
        except Exception:
            if self.channel.closed: self.check()
            raise
        if kind == 'request': self.pending[rid] = (method, self.channel.clock()+timeout_ns)
        return rid

    def respond(self, row, body, *, canonical='', kind='response'):
        self.check()
        self.channel.enqueue(dict(id=row['id'], method=row['method'], kind=kind, body=body, canonical=canonical))

    def receive(self, row, request):
        if type(row['id']) is not str or not 1 <= len(row['id']) <= 4 or not row['id'].isdigit() or str(int(row['id'])) != row['id'] or not 0 < int(row['id']) <= 1024:
            self.channel.fail('request ID bound')
        if row['kind'] == 'response':
            operation = self.pending.pop(row['id'], None)
            if operation is None or operation[0] != row['method'] or self.channel.clock() >= operation[1]:
                self.channel.fail('late/unmatched response')
            if len(self.responses) >= 8: self.channel.fail('unconsumed response bound')
            self.responses[row['id']] = row
        elif row['kind'] in ('request', 'notify'):
            if row['id'] in self.seen or len(self.seen) >= 1024: self.channel.fail('duplicate/request budget')
            self.seen.add(row['id']); request(row)
        elif row['kind'] in ('feedback', 'terminal'):
            if len(self.notifications) >= 8: self.channel.fail('notification overflow')
            self.notifications.append(row)
        else: self.channel.fail('frame kind')

    def check(self):
        if self.retired or self.channel.closed:
            self.pending.clear(); self.responses.clear(); self.notifications.clear(); self.retired = True
            raise ConnectionError('requests retired')
        if any(self.channel.clock() >= v[1] for v in self.pending.values()):
            self.channel.close('operation expired'); self.check()

    def pump(self, request):
        try:
            self.check(); self.channel.pump(lambda row: self.receive(row, request))
        except BaseException:
            if self.channel.closed:
                self.pending.clear(); self.responses.clear(); self.notifications.clear(); self.retired = True
            raise
