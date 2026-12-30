"""In-memory E2 boundary probes. No ROS graph, device, credentials or motion."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import flow_authority as adapter


def write_probe(delta, *, encoded=False, register=False, counter=1):
    """Advance only the simulated time consumed reading the fixture fault word."""
    deadline = 100 * adapter.MS
    stamp = deadline - 1
    writes = []

    class Mode:
        @property
        def value(self):
            nonlocal stamp
            stamp = deadline + delta
            return 0

    cfg = {key: bytes([i + 1]) * 16 for i, key in enumerate(
        ('pi_boot', 'mcu_boot', 'edge_boot', 'grant_id', 'goal_id', 'session',
         'serial_session', 'nonce'))}
    cfg['root'] = None
    shared = dict(gate_pid=SimpleNamespace(value=1), active=SimpleNamespace(value=1),
                  epoch=b'a'*16, fault=Mode(), gateway_fault=Mock(), gateway_ready=Mock())
    stop = Mock()
    stop.is_set.side_effect = [False, True]
    header = adapter.LatestCommand.HEADER.pack(
        adapter.context(cfg, shared['epoch']).canonical(), cfg['pi_boot'],
        cfg['serial_session'], 1, deadline-3*adapter.MS, deadline+(5*adapter.MS if encoded else 0))
    sp = adapter.sp
    hello = sp.Packet(sp.HELLO_ACK, cfg['serial_session'], 1,
                      (cfg['pi_boot'], cfg['mcu_boot'], cfg['nonce'], sp.REVISION, sp.CAPS))
    issue = deadline-10*adapter.MS
    challenge = sp.Packet(sp.CHALLENGE, cfg['serial_session'], 2, (counter, issue, issue+20*adapter.MS))
    lease = 10 if encoded else 80
    values = ((shared['epoch'], cfg['grant_id'], cfg['goal_id'], 1, lease, 500, .25, .02,
               0, 0, sp.REVISION, 0., 0.) if register else
              (cfg['goal_id'], 1, lease, .01, 0., .25, 0., 500))
    raw = sp.encode(sp.Packet(sp.REGISTER if register else sp.COMMAND, cfg['serial_session'], 2, values))
    serial = SimpleNamespace(master=-1, slave=-1)
    with patch.multiple(adapter, now=lambda: stamp, PrivateListener=Mock(),
                        read_serial=lambda *_: [hello, challenge], write_serial=Mock(), send_latest=Mock(),
                        receive_latest=lambda _: header + raw,
                        write_raw_serial=lambda *_: writes.append(stamp-deadline),
                        select=Mock(), os=Mock()), patch.object(adapter.Records, 'finish'):
        adapter.gateway(cfg, shared, Mock(), stop, serial)
    return writes, shared['gateway_fault'].set.called


class GatewayTiming(unittest.TestCase):
    def test_encoded_lease_precedes_ipc_deadline(self):
        for register in (True, False):
            for delta in (-1, 0, 1):
                with self.subTest(register=register, delta=delta):
                    self.assertEqual(write_probe(delta, encoded=True, register=register),
                                     ([-1], False) if delta<0 else ([], True))

    def test_replaced_challenge_denied(self):
        self.assertEqual(write_probe(-1, counter=2), ([], True))

    def test_write_before_deadline(self):
        self.assertEqual(write_probe(-1), ([-1], False))

    def test_expiry_during_mode_read(self):
        for delta in (0, 1):
            with self.subTest(delta=delta):
                self.assertEqual(write_probe(delta), ([], True))


def paired():
    """Synthetic in-memory key and clocks, real envelope and pair verification."""
    from secrets import token_bytes
    from lab.model import FakePhysical
    key = token_bytes(32)
    store = SimpleNamespace(active=1, key=lambda *_: key,
                            credential=lambda *_: (key, 600_000*adapter.MS))
    mcu = adapter.ProcessMCU(FakePhysical())
    cfg = dict(mcu_boot=mcu.boot, serial_session=adapter.uid())
    wire = adapter.ProcessWire(cfg, {}, None)
    pi = adapter.MockPi(adapter.uid(), adapter.uid(), None, wire)
    cfg.update(pi_boot=pi.boot)
    pi.session = cfg['serial_session']
    wire.pi = pi
    pair = adapter.Pair(store, pi.boot, pi.edge_boot, 0, maintenance=True, drive_off=True,
                        session=pi.authority_session)
    pair.accept(*pair.prove(0), 0)
    pi.authority_freshness = pair.freshness_deadline
    pi.motion_verifier = pair.verify_motion
    return pair, pi, mcu


def exchange(pair, start, outbound):
    request, tag = pair.begin(start)
    entry = start + outbound
    response, proof = pair.reply(request, tag, entry, entry+adapter.MS, credential_now=entry)
    return pair.finish(response, proof, entry+11*adapter.MS)


def clock_probe(outbound_ms):
    ms = adapter.MS
    pair, pi, _ = paired()
    old = exchange(pair, 100*ms, 10*ms)
    if not pi.set_mapping(old, 122*ms, 122*ms):
        raise AssertionError('missing initial map')
    candidate = exchange(pair, 625*ms, outbound_ms*ms)
    check = candidate.observed_pi_ns + ms
    accepted = pi.set_mapping(candidate, check, check)
    return dict(error=candidate.error_ns, installed=accepted,
                old_remaining=min(adapter.map_limits(old).values())-check,
                reason=None if accepted else adapter.map_rejection(candidate, old, False, pi.edge_boot, check))


def permit_probe(arrival_ms):
    """Same 20 Hz synthetic origin schedule. Vary only permit 2 delivery."""
    from dataclasses import replace
    from lab.model import Snapshot
    ms, base = adapter.MS, 1000*adapter.MS
    pair, pi, mcu = paired()
    wire = pi.wire
    mapping = exchange(pair, base-100*ms, 10*ms)
    if not pi.set_mapping(mapping, base, base):
        raise AssertionError('initial mapping')
    mcu.handshake(pi.boot, pi.session, base)
    mcu.evidence = adapter.Evidence(base, beam_stamps=(base,)*4)
    mcu.hw.set_off(False)
    mcu.local_arm(False, base)
    epoch = mcu.local_arm(True, base)
    c = adapter.Context(pi.boot, mcu.boot, pi.edge_boot, epoch, adapter.uid(), adapter.uid(), pair.session)
    wire.c = c

    def observe(at):
        mcu.evidence = adapter.Evidence(at, beam_stamps=(at,)*4)
        ev = adapter.Evidence(at-2*ms, beam_stamps=(at-2*ms,)*4)
        if not pi.observe(Snapshot(mcu.boot, pi.boot, at, epoch, mcu.state, 'NONE',
                                   False, ev, at+98*ms), at, at):
            raise AssertionError('missing observation')

    def signed(value, at):
        return replace(value, tag=pair.sign_motion(value, at))

    def receive(value, offset):
        at = base+offset*ms
        if not pi.permit(value, at, at):
            raise AssertionError('missing permit')

    def dispatch(offset):
        issue = base+(offset-8)*ms
        at = base+offset*ms
        observe(issue)
        challenge = mcu.issue_challenge(issue)
        wire.challenge_deadline = issue+20*ms
        with patch('process_lab.now', return_value=at+ms), patch('process_lab.send_latest') as send:
            pi.command(at, at, challenge, issue)
        raw = send.call_args.args[1][adapter.LatestCommand.HEADER.size:]
        packet = adapter.sp.decode(raw)
        ok, _ = adapter.apply_stub_packet(mcu, packet, clock=lambda: at+4*ms)
        if not ok or not wire.acknowledge(packet.seq, ok, mcu.lease, at+7*ms):
            raise AssertionError('expected accepted command and ACK')
        return mcu.lease

    observe(base)
    primitive = adapter.Primitive()
    grant = adapter.Grant(c, primitive, base, base+5000*ms, pair.map_id, adapter.uid())
    if not pi.admit(signed(grant, base), primitive, c, base, base):
        raise AssertionError('missing positive grant')

    def permit(seq):
        origin = base+(seq-1)*50*ms
        return signed(adapter.Permit(c, seq, origin, 250, pair.map_id, adapter.uid()), origin)

    receive(permit(1), 0)
    dispatch(43)
    second = permit(2)
    if arrival_ms < 100:
        receive(second, arrival_ms)
    third = permit(3)
    lease = dispatch(100)
    if arrival_ms >= 100:
        receive(second, arrival_ms)
    if mcu.lease != lease or not mcu.output:
        raise AssertionError('unexpected lease mutation or missing control')
    if lease < base+145*ms:
        mcu.tick(lease)
    receive(third, 145)
    mcu.tick(base+150*ms)
    return dict(lease_from_control=lease-(base+100*ms), active_at_next_release=mcu.output>0,
                reason=mcu.reason, valid_permits=pi.last_permit_seq)


class TimingMechanisms(unittest.TestCase):
    def test_map_rejection_while_previous_live(self):
        for outbound in (87, 88, 89):
            result = clock_probe(outbound)
            self.assertGreater(result['old_remaining'], 0)
            self.assertEqual(result['installed'], outbound==87)
            if not result['installed']:
                self.assertEqual(result['reason'], 'candidate uncertain map')

    def test_permit_arrival_cannot_rewrite_prior_lease(self):
        for arrival, remaining in ((90,77), (120,37)):
            result = permit_probe(arrival)
            self.assertEqual(result['valid_permits'], 3)
            self.assertEqual(result['lease_from_control'], remaining*adapter.MS)
            self.assertEqual(result['active_at_next_release'], arrival==90)
            self.assertEqual(result['reason'], 'NONE' if arrival==90 else 'SERIAL_LOSS')

    def test_old_map_expiry_excludes_phase_inference(self):
        from authority_timing import phase_bounds
        previous = dict(observed_ns=0, error_ns=10*adapter.MS, offset_ns=0)
        self.assertIsNone(phase_bounds(1,2,3,1000*adapter.MS,previous))
        self.assertFalse(phase_bounds(1,50*adapter.MS,50*adapter.MS,10*adapter.MS,previous)['consistent'])
