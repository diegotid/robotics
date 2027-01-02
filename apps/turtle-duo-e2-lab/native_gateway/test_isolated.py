"""Focused registered isolation checks; no E1 launcher, Pi or existing router."""
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import sys
import threading
import time
import unittest

from .bench import Material
from .endpoints import Endpoint
from .gateway import Gateway
from .portable import Context, Grant, Permit, Primitive, Pair, ClockPacket, MS, uid, canonical, signed_bytes
from .transport import Channel, RPC, context, authenticate, strict_json, FRAME, FRAME_NS
from .typed import TYPES, METHODS, shape


class Clock:
    def __init__(self): self.value = 10_000*MS
    def __call__(self): return self.value


class Socket:
    """Deterministic blocked/partial transport, separate from actual TLS tests."""
    def __init__(self, data=b''): self.data = bytearray(data); self.output = bytearray(); self.blocked = False; self.closed = False
    def send(self, data):
        if self.blocked: raise BlockingIOError()
        size = min(7, len(data)); self.output.extend(data[:size]); return size
    def recv(self, size):
        if not self.data: raise BlockingIOError()
        part = bytes(self.data[:size]); del self.data[:size]; return part
    def close(self): self.closed = True


def connect_pair(material, client='mac', server_pin=None, missing=False):
    listener = socket.socket()
    try:
        listener.bind(('127.0.0.1', 0)); listener.listen(1); listener.settimeout(1)
    except BaseException:
        listener.close(); raise
    results = {}; errors = []
    root = material.root
    server_context = context(True, root/'ca.crt', root/'pi.crt', root/'pi.key')
    client_context = context(False, root/'ca.crt', root/(client+'.crt'), root/(client+'.key'))
    if missing:
        client_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); client_context.check_hostname = False
        client_context.verify_mode = ssl.CERT_REQUIRED; client_context.load_verify_locations(str(root/'ca.crt'))
        client_context.set_alpn_protocols(['quillo-e2-native/1'])
    def server():
        raw = None
        try:
            raw, _ = listener.accept()
            results['pi'] = authenticate(raw, server_context, True, server_pin or material.pin('mac'))
        except Exception as exc:
            if raw: raw.close()
            errors.append(type(exc).__name__)
        finally: listener.close()
    thread = threading.Thread(target=server); thread.start()
    raw = None
    try:
        raw = socket.create_connection(listener.getsockname(), timeout=.5)
        results['mac'] = authenticate(raw, client_context, False, material.pin('pi'))
    except Exception as exc:
        if raw: raw.close()
        errors.append(type(exc).__name__)
    thread.join(2)
    if thread.is_alive(): raise AssertionError('unbounded TLS handshake closure')
    if errors:
        for sock in results.values(): sock.close()
        return None, errors
    return results, errors


class Isolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.material = Material()
    @classmethod
    def tearDownClass(cls): cls.material.close()

    def test_01_tls_valid_and_rejected_identities(self):
        socks, errors = connect_pair(self.material)
        self.assertFalse(errors); self.assertEqual(socks['mac'].version(), 'TLSv1.2')
        for sock in socks.values(): sock.close()
        for role, missing in [('other', False), ('untrusted', False), ('mac', True)]:
            socks, errors = connect_pair(self.material, role, missing=missing)
            self.assertIsNone(socks); self.assertTrue(errors)
        self.assertEqual(os.stat(self.material.root).st_mode & 0o777, 0o700)
        self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in self.material.root.iterdir()))

    def test_02_strict_parser_widths_and_float_bits(self):
        for data in [b'{"a":1,"a":2}', b'{"a":NaN}', b'['*25+b']'*25]:
            with self.assertRaises(ValueError): strict_json(data)
        for name in set(x for _, req, res in METHODS.values() for x in (req, res) if x):
            original = TYPES.default(name); wire = TYPES.convert(name, original, 'encode')
            self.assertEqual(TYPES.convert(name, TYPES.convert(name, wire, 'decode'), 'encode'), wire)
            with self.assertRaises(ValueError): TYPES.convert(name, dict(wire, unknown='1'), 'decode')
        for name in ('ExecutePrimitive.Feedback', 'ActionTerminal', 'StopRequest', 'MotionStatus'):
            body = TYPES.default(name); mirror = TYPES.convert(name, body, 'encode')
            self.assertEqual(TYPES.convert(name, TYPES.convert(name, mirror, 'decode'), 'encode'), mirror)
        self.assertEqual(TYPES.scalar('float32', -0.0, 'encode'), '00000080')
        self.assertEqual(TYPES.scalar('uint64', str(2**64-1), 'decode'), 2**64-1)
        for bad in ['01', '-1', '1.0', '18446744073709551616', 3, True]:
            with self.assertRaises(ValueError): TYPES.scalar('uint64', bad, 'decode')
        for bad in ['0000807f', '0000c07f', '0000000000000000']:
            with self.assertRaises(ValueError): TYPES.scalar('float32', bad, 'decode')
        with self.assertRaises(ValueError): TYPES.scalar('float32', .1, 'encode')
        with self.assertRaises(ValueError): TYPES.scalar('uint8[16]', '00'*15, 'decode')
        self.assertEqual(TYPES.scalar('string<=4', 'sí', 'decode'), 'sí')
        with self.assertRaises(ValueError): TYPES.scalar('string<=2', 'sí', 'decode')

    def test_03_frame_limits_binding_sequence_duplicates(self):
        def packet(**changes):
            row = dict(version='1', session='synthetic', seq='1', id='1', method='query', kind='request', body={}, canonical='')
            row.update(changes); data = json.dumps(row).encode(); return struct.pack('!I', len(data))+data
        for data in [struct.pack('!I', FRAME+1), struct.pack('!I', 0), packet(unknown=0), packet(seq='2'), packet(session='old')]:
            c = Channel(Socket(data), 'synthetic', 'pi')
            with self.assertRaises((ValueError, ConnectionError)): c.pump(lambda _: None)
            self.assertTrue(c.closed)
        c = Channel(Socket(packet()+packet()), 'synthetic', 'pi'); rpc = RPC(c)
        with self.assertRaises(ConnectionError): rpc.pump(lambda _: None)
        self.assertTrue(c.closed)

    def test_04_backpressure_incomplete_frame_write_and_rpc_deadlines(self):
        clock = Clock(); sock = Socket(b'\x00'); c = Channel(sock, 'synthetic', 'pi', clock)
        c.pump(lambda _: None); clock.value += FRAME_NS
        with self.assertRaises(ConnectionError): c.pump(lambda _: None)
        sock = Socket(); sock.blocked = True; c = Channel(sock, 'synthetic', 'pi', clock); rpc = RPC(c)
        rpc.send('query', {})
        rpc.pump(lambda _: None); clock.value += FRAME_NS
        with self.assertRaises(ConnectionError): rpc.pump(lambda _: None)
        self.assertFalse(rpc.pending); self.assertTrue(rpc.retired)
        for overflow in ('frames', 'size'):
            c = Channel(Socket(), 'synthetic', 'pi', clock)
            with self.assertRaises(ConnectionError):
                for _ in range(8 if overflow == 'frames' else 1): c.enqueue(dict(body='x'*(FRAME if overflow=='size' else 0)))
            self.assertTrue(c.closed); self.assertLessEqual(c.peak_frames, 7); self.assertLessEqual(c.peak_bytes, 131072)
        c = Channel(Socket(), 'synthetic', 'pi', clock); rpc = RPC(c); rid = rpc.send('clock', {})
        with self.assertRaises(ConnectionError): rpc.send('pair', {})
        c = Channel(Socket(), 'synthetic', 'pi', clock); rpc = RPC(c); rid = rpc.send('clock', {})
        clock.value += 500*MS
        with self.assertRaises(ConnectionError): rpc.receive(dict(id=rid, method='clock', kind='response'), lambda _: None)
        with self.assertRaises(ConnectionError): rpc.send('query', {})

    def test_05_real_tls_pair_clock_signed_bytes_and_native_pacing(self):
        socks, errors = connect_pair(self.material); self.assertFalse(errors)
        self.addCleanup(lambda: [s.close() for s in socks.values()])
        clock = Clock(); native_store, pi_store = self.material.credentials(clock)
        binding = self.material.binding
        pi = Pair(pi_store, binding['pi_boot'], binding['edge_boot'], clock(), maintenance=True,
                  drive_off=True, session=binding['session'], map_id=binding['map_id'])
        pi.challenge = self.material.challenge
        mac_rpc = RPC(Channel(socks['mac'], binding['session'].hex(), 'mac', clock))
        pi_rpc = RPC(Channel(socks['pi'], binding['session'].hex(), 'pi', clock))
        native = Gateway(mac_rpc, binding, native_store, self.material.challenge, clock)
        ingress = Endpoint(pi_rpc, binding); received = []
        def request(row): received.append((row, ingress.decode(row)))
        def spin(condition):
            end = time.monotonic()+1
            while not condition() and time.monotonic()<end:
                native.poll(); pi_rpc.pump(request); time.sleep(.0005)
            self.assertTrue(condition(), 'finite loopback operation')
        proof, _ = pi.prove(clock())
        base = dict(profile=1, credential_epoch=1, pi_boot=pi.pi_boot, edge_boot=pi.edge_boot,
                    authority_session=pi.session, clock_map_id=pi.map_id)
        rid = ingress.send('pair', dict(base, challenge=pi.challenge, pi_proof=proof))
        spin(lambda: rid in pi_rpc.responses)
        result = ingress.take(rid); self.assertTrue(result['accepted']); pi.accept(proof, result['edge_proof'], clock())
        packet, tag = pi.begin(clock()); rid = ingress.send('clock', dict(base, nonce=packet.nonce, t0_pi_ns=packet.t0, auth_tag=tag))
        clock.value += 2*MS
        spin(lambda: rid in pi_rpc.responses); reply = ingress.take(rid)
        clock.value += 2*MS
        mapping = pi.finish(ClockPacket(reply['nonce'], reply['t0_pi_ns'], reply['t1_edge_rx_ns'], reply['t2_edge_tx_ns']), reply['auth_tag'], clock())
        self.assertEqual(mapping.observed_pi_ns, clock()); self.assertLessEqual(mapping.error_ns, 50*MS)
        c = Context(binding['pi_boot'], uid(), binding['edge_boot'], uid(), uid(), uid(), binding['session'])
        goal = native.goal(c, replace(Primitive(), angle_rad=-0.0)); spin(lambda: len(received) == 1)
        row, value = received.pop(); signed = signed_bytes('execute', value['goal'], binding)
        self.assertEqual(signed.hex(), row['canonical'])
        grant_body = value['goal']['grant']
        g = Grant(c, Primitive(**grant_body['primitive']), grant_body['issued_edge_steady_ns'],
                  grant_body['admission_deadline_edge_ns'], grant_body['clock_map_id'], grant_body['grant_nonce'], tag=grant_body['signature'])
        self.assertTrue(pi.verify_motion(g, clock()))
        ingress.respond(row, dict(action_id=value['action_id'], accepted=True)); spin(lambda: goal in mac_rpc.responses); native.take(goal)
        native.permit(c); self.assertIsNone(native.permit(c)); spin(lambda: len(received) == 1)
        row, value = received.pop(); self.assertEqual(row['canonical'], signed_bytes('permit', value, binding).hex())
        clock.value += 220*MS; native.permit(c)
        self.assertEqual(native.sequence, 2); self.assertEqual(native.skipped, 3)
        spin(lambda: len(received) == 1); received.pop()
        # Wrong canonical bytes and directions cannot be forwarded by ingress.
        row['canonical'] = '00'
        with self.assertRaises(ValueError): ingress.decode(row)
        native.retire()
        with self.assertRaises(PermissionError): native.permit(c)
        end = time.monotonic()+.5
        while not pi_rpc.channel.closed and time.monotonic()<end:
            try: pi_rpc.pump(request)
            except ConnectionError: break
            time.sleep(.001)
        self.assertTrue(pi_rpc.channel.closed, 'disconnect was not bounded/observed')
        self.assertFalse(pi_rpc.pending)

    def test_06_action_terminals_exact_identity_once(self):
        binding = self.material.binding; rpc = RPC(Channel(Socket(), binding['session'].hex(), 'mac'))
        endpoint = Endpoint(rpc, binding); endpoint.action_id = uid()
        body = dict(action_id=endpoint.action_id, status=6, result=TYPES.default('ExecutePrimitive.Result'))
        mirror, transcript = endpoint.encode('execute', 'terminal', body)
        row = dict(method='execute', kind='terminal', body=mirror, canonical=transcript)
        endpoint.observe_action(row)
        with self.assertRaises(ValueError): endpoint.observe_action(row)
        endpoint.terminal = None; row['body']['action_id'] = uid().hex()
        with self.assertRaises(ValueError): endpoint.observe_action(row)

    def test_07_ingress_static_no_secret_device_or_remote_arm(self):
        import ast
        source = (Path(__file__).parent/'ingress.py').read_text(); tree = ast.parse(source)
        calls = {node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id
                 for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, (ast.Attribute, ast.Name))}
        self.assertFalse(calls & {'open', 'sign', 'sign_motion', 'provision', 'local_arm', 'write_serial', 'VirtualSerial'})
        self.assertNotIn('CredentialStore', source)
        self.assertNotIn('process_lab', sys.modules)
        self.assertNotIn('flow_authority', sys.modules)

    def test_08_immutable_queue_priority_and_complete_partial_writes(self):
        sock = Socket(); channel = Channel(sock, 'synthetic', 'mac')
        body = dict(value='original')
        channel.enqueue(dict(id='1', method='query', kind='request', body=body, canonical=''))
        body['value'] = 'mutated'
        channel.enqueue(dict(id='2', method='stop', kind='request', body={}, canonical=''), priority=True)
        for _ in range(100): channel.pump(lambda _: None)
        data = bytes(sock.output); rows = []
        while data:
            size = struct.unpack('!I', data[:4])[0]
            rows.append(strict_json(data[4:4+size])); data = data[4+size:]
        self.assertEqual([(x['id'], x['seq']) for x in rows], [('2', '1'), ('1', '2')])
        self.assertEqual(rows[1]['body']['value'], 'original')
        self.assertEqual(channel.queued_bytes, 0)
        channel.close(); channel.close(); self.assertTrue(sock.closed)

    def test_09_outstanding_bounds_and_typed_role_rejection(self):
        rpc = RPC(Channel(Socket(), 'synthetic', 'pi'))
        for i in range(8): rpc.responses[str(i+1)] = {}
        with self.assertRaises(ConnectionError): rpc.send('query', {})
        endpoint = Endpoint(RPC(Channel(Socket(), 'synthetic', 'pi')), self.material.binding)
        wire = TYPES.convert('GetMotionState.Request', dict(goal_id=bytes(16)), 'encode')
        with self.assertRaises(ValueError):
            endpoint.decode(dict(method='query', kind='request', body=dict(wire, extra='0'), canonical=''))
        with self.assertRaises(ValueError):
            endpoint.decode(dict(method='unknown', kind='request', body={}, canonical=''))
        mac_endpoint = Endpoint(RPC(Channel(Socket(), 'synthetic', 'mac')), self.material.binding)
        with self.assertRaises(ValueError):
            mac_endpoint.decode(dict(method='query', kind='request', body=wire, canonical=''))

    def test_10_native_clock_expiry_and_private_configuration(self):
        from .__main__ import config
        clock = Clock()
        with tempfile_material() as material:
            store, _ = material.credentials(clock)
            rpc = RPC(Channel(Socket(), material.binding['session'].hex(), 'mac', clock))
            native = Gateway(rpc, material.binding, store, material.challenge, clock)
            native.last_clock_reply = clock(); clock.value += 1000*MS
            with self.assertRaises(PermissionError): native.live_responder()
            self.assertTrue(native.retired and rpc.channel.closed)
            material.write('E2_NATIVE_SYNTHETIC', b'QUILLO-E2-NATIVE-SYNTHETIC-ONLY\n')
            body = dict(binding={k: v.hex() if type(v) is bytes else v for k,v in material.binding.items()},
                challenge=material.challenge.hex(), host='127.0.0.1', port=23456,
                pi_pin=material.pin('pi'), mac_pin=material.pin('mac'), interface_hash='synthetic')
            material.write('config.json', json.dumps(body).encode())
            p = material.root/'config.json'; self.assertEqual(config(p)['binding'], material.binding)
            os.chmod(p, 0o644)
            with self.assertRaises(PermissionError): config(p)
            os.chmod(p, 0o600); body['host'] = '192.0.2.1'; p.write_text(json.dumps(body))
            with self.assertRaises(PermissionError): config(p)

    def test_11_ab_missing_evidence_is_incomplete(self):
        from .evaluate import evaluate
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            self.assertEqual(evaluate(path)['verdict'], 'INCOMPLETE')
            for record in ['[]', '{"ab_observation":null}', '{"ab_observation":{"planned_stop_pi_ns":-1}}']:
                (path/'result.json').write_text(record)
                self.assertEqual(evaluate(path)['verdict'], 'INCOMPLETE')
            (path/'result.json').write_text('{}')
            self.assertEqual(evaluate(path)['verdict'], 'INCOMPLETE')
            (path/'result.json').write_text(json.dumps(dict(ab_observation=dict(
                planned_stop_pi_ns=3_000_000_000, offer_first_pi_upper_ns=1,
                post_observation_end_pi_ns=5_000_000_000))))
            self.assertEqual(evaluate(path)['verdict'], 'INCOMPLETE')


from contextlib import contextmanager
@contextmanager
def tempfile_material():
    material = Material()
    try: yield material
    finally: material.close()


if __name__ == '__main__': unittest.main(verbosity=2)
