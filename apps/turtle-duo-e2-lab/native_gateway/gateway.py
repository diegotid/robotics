"""Native synthetic authority; portable imports and its own monotonic clock only."""
from dataclasses import asdict, replace
import time

from .endpoints import Endpoint
from .portable import Pair, ClockPacket, Context, Grant, Permit, Primitive, PROFILE, MS, uid
from .typed import TYPES


class Gateway(Endpoint):
    def __init__(self, rpc, binding, store, challenge, clock=time.monotonic_ns):
        super().__init__(rpc, binding)
        self.clock = clock
        self.pair = Pair(store, binding['pi_boot'], binding['edge_boot'], clock(),
                         maintenance=True, drive_off=True, session=binding['session'], map_id=binding['map_id'])
        self.pair.challenge = challenge
        self.sequence = 0; self.last_permit = None; self.next_slot = None; self.skipped = 0
        self.retired = False
        self.last_clock_reply = None

    def bound(self, value):
        return (value['profile'] == PROFILE and value['credential_epoch'] == self.pair.epoch
                and all(value[field] == self.binding[key] for field, key in
                        [('pi_boot', 'pi_boot'), ('edge_boot', 'edge_boot'),
                         ('authority_session', 'session'), ('clock_map_id', 'map_id')]))

    def request(self, row):
        entered = self.clock()  # Native responder entry; not VM or ingress time.
        value = self.decode(row)
        if self.retired or not self.bound(value): raise PermissionError('native pair/clock binding')
        if row['method'] == 'pair':
            if value['challenge'] != self.pair.challenge: raise PermissionError('pair challenge')
            _, proof = self.pair.prove(self.clock())
            self.pair.accept(value['pi_proof'], proof, self.clock())
            self.respond(row, dict(accepted=True, edge_proof=proof))
        elif row['method'] == 'clock':
            packet, tag = self.pair.reply(ClockPacket(value['nonce'], value['t0_pi_ns']),
                value['auth_tag'], entered, self.clock(), credential_now=self.clock())
            body = {key: value[key] for key in ('profile', 'credential_epoch', 'pi_boot', 'edge_boot', 'authority_session', 'clock_map_id')}
            body.update(authenticated=True, nonce=packet.nonce, t0_pi_ns=packet.t0,
                        t1_edge_rx_ns=packet.t1, t2_edge_tx_ns=packet.t2, auth_tag=tag)
            self.respond(row, body)
            self.last_clock_reply = self.clock()
            self.rpc.channel.record('clock_reply', t0_ns=packet.t0, entry_ns=entered, t2_ns=packet.t2)
        else: raise PermissionError('no native remote API')

    def goal(self, context, primitive=None):
        if self.retired or self.action_id is not None: raise PermissionError('one finite goal only')
        self.live_responder()
        # The encode/decode step normalizes all float32 fields BEFORE signing.
        raw = asdict(primitive or Primitive())
        import struct
        for field in ('distance_m', 'angle_rad', 'max_v_m_s', 'max_omega_rad_s'):
            raw[field] = struct.unpack('<f', struct.pack('<f', raw[field]))[0]
        p = Primitive(**raw); stamp = self.clock()
        g = Grant(context, p, stamp, stamp+5000*MS, self.binding['map_id'], uid())
        grant = dict(context=asdict(context), primitive=raw, policy_revision=g.policy_revision,
                     caregiver_key_id=g.key_id, issued_edge_steady_ns=stamp,
                     admission_deadline_edge_ns=g.admission_deadline_edge_ns,
                     clock_map_id=g.clock_map_id, grant_nonce=g.nonce,
                     signature=self.pair.sign_motion(g, self.clock()))
        self.action_id = uid(); self.goal_id = context.goal_id
        body = dict(action_id=self.action_id, goal=dict(context=asdict(context), primitive=raw, grant=grant))
        return self.send('execute', body, timeout_ns=5000*MS)

    def permit(self, context):
        stamp = self.clock()
        if self.retired or self.terminal is not None: raise PermissionError('retired authority')
        self.live_responder()
        if self.last_permit is not None and stamp-self.last_permit < 50*MS: return None
        if self.next_slot is not None and stamp < self.next_slot: return None
        if self.next_slot is None: self.next_slot = stamp
        missed = max(0, (stamp-self.next_slot)//(50*MS)); self.skipped += missed
        self.next_slot += (missed+1)*50*MS
        self.sequence += 1
        p = Permit(context, self.sequence, stamp, 250, self.binding['map_id'], uid())
        body = dict(envelope=dict(context=asdict(context), seq=p.seq, created_edge_ns=stamp,
                    ttl_ms=250, clock_map_id=p.clock_map_id, trace_id=p.trace_id),
                    key_id=p.key_id, auth_tag=self.pair.sign_motion(p, self.clock()))
        self.last_permit = stamp
        self.rpc.channel.record('permit_created', seq=p.seq, created_ns=stamp, skipped=missed)
        return self.send('permit', body, kind='notify')

    def poll(self):
        try:
            self.rpc.pump(self.request)
            while self.rpc.notifications: self.observe_action(self.rpc.notifications.popleft())
        except BaseException:
            self.retire(); raise

    def live_responder(self):
        # This is native-local responder freshness, not an invented inverse
        # map/t3. The Pi alone installs/checks the original four-timestamp map.
        if self.last_clock_reply is None or not 0 <= self.clock()-self.last_clock_reply < 1000*MS:
            self.retire(); raise PermissionError('native clock responder stale/stepped')

    def retire(self):
        self.retired = True; self.pair.close(); self.rpc.channel.close('native retired')
        self.rpc.pending.clear(); self.rpc.responses.clear(); self.rpc.notifications.clear()
