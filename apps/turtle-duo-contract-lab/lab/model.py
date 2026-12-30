"""Desktop state machines, entirely virtual. No motor sink exists.

Times passed to each component are its own steady clock in nanoseconds.
The test scheduler, not a component, knows the relationship between clocks.
"""
from dataclasses import dataclass, replace
from collections import deque
import math
import secrets
from .contracts import (MS, CRAWL, Context, Primitive, Grant, Permit, ClockMap,
                        uid, mac, verified, real, ident)
from .wire import Frame, encode, decode, REG, CMD, INH, REGISTER, COMMAND, INHIBIT


@dataclass(frozen=True)
class Evidence:
    stamp: int
    # Four independently sampled beams; 0 means unknown, not distance.
    ranges: tuple = (1.0, 1.0, 1.0, 1.0)
    beam_stamps: tuple = ()
    wheel_valid: bool = True
    no_progress: bool = False
    overspeed: bool = False
    traveled_m: float = 0.0
    modalities: int = 3

    def reason(self, now, required=0):
        if (not 0 <= now-self.stamp < 100*MS or len(self.ranges) != 4
                or len(self.beam_stamps) != 4 or not self.wheel_valid
                or not real(self.traveled_m) or self.traveled_m < 0):
            return "SENSOR_UNKNOWN"
        if any(not real(r) or r <= 0 or r > 4 or not 0 <= now-t < 300*MS
               for r,t in zip(self.ranges,self.beam_stamps)):
            return "SENSOR_UNKNOWN"
        if min(self.ranges) <= .25:
            return "OBSTACLE"
        if self.no_progress:
            return "NO_PROGRESS"
        if self.overspeed:
            return "OVERSPEED"
        if required & self.modalities != required:
            return "REQUIRED_PHONE_LOST"
        return None


class FakePhysical:
    """Independent latch/watchdog, not owned by ROS/MCU control."""
    def __init__(self):
        self.off = True
        self.held = False
        self.healthy = True
        self.epoch = None
        self.watchdog_deadline = 0
        self.reason = "PHYSICAL_OFF"

    def trip(self, reason):
        self.epoch = None
        self.reason = reason
        self.watchdog_deadline = 0

    def set_off(self, off):
        self.off = off
        if off:
            self.trip("PHYSICAL_OFF")

    def arm_switch(self, pressed, now, ready):
        edge = pressed and not self.held
        self.held = pressed
        if edge and ready and not self.off and self.healthy and self.epoch is None:
            self.epoch = uid()
            self.watchdog_deadline = now+150*MS
            self.reason = "NONE"
        return self.epoch

    def tick(self, now):
        if self.off or not self.healthy:
            self.trip("PHYSICAL_OFF" if self.off else "BUMPER")
        elif self.epoch and now >= self.watchdog_deadline:
            self.trip("WATCHDOG")


@dataclass(frozen=True)
class Snapshot:
    boot: bytes
    pi_boot: bytes
    seq: int
    epoch: bytes
    state: str
    reason: str
    stopped: bool
    evidence: Evidence
    # Pi-clock translated conservative deadline from mock gateway
    valid_until: int


class FakeMCU:
    def __init__(self, physical):
        self.hw = physical
        self.boot = uid()
        self.session = None
        self.pi_boot = None
        self.seq = 0
        self.challenge_seq = 0
        self.challenge = None
        self.goal = None
        self.arm_deadline = 0
        self.lease = 0
        self.goal_deadline = 0
        self.required = 0
        self.last_command_tick = None
        self.evidence = None
        self.v = 0.0  # numeric audit field only; never connected to output
        self.state = "DISARMED"
        self.reason = "NONE"
        self.stop_confirmable = True
        self.last_now = 0
        self.audit = deque(maxlen=256)
        self.snapshot_seq = 0

    @property
    def output(self):
        # Observe independent simulated cutoff even if MCU processing is frozen.
        return self.v if self.hw.epoch and not self.hw.off and self.hw.healthy else 0.0

    def green_press(self, now):
        if self.state != "DISARMED":
            self.stop("GREEN_STOP",now)

    def stop(self, reason, now):
        if self.state in ("ARMED_IDLE","EXECUTING") or self.hw.epoch:
            self.reason = reason
        self.hw.trip(reason)
        self.v = 0.0
        self.goal = None
        self.challenge = None
        self.lease = 0
        self.state = "DISARMED" if reason in ("COMPLETE","CANCELLED","PHYSICAL_OFF") else "FAULT_LATCHED"

    def handshake(self, pi_boot, session, now):
        # Startup only, always clears prior authority. No implicit arm.
        self.stop("PHYSICAL_OFF",now)
        self.pi_boot, self.session, self.seq = pi_boot,session,0
        self.challenge_seq = 0

    def local_arm(self, pressed, now):
        self.tick(now)
        previous = self.hw.epoch
        ready = bool(self.session and self.evidence and not self.evidence.reason(now)
                     and self.v == 0 and self.stop_confirmable)
        epoch = self.hw.arm_switch(pressed,now,ready)
        if epoch and epoch != previous:
            self.state, self.reason = "ARMED_IDLE","NONE"
            self.arm_deadline = now+10_000*MS
            self.goal = None
            self.challenge = None
        return epoch

    def tick(self, now):
        self.hw.tick(now)
        if now < self.last_now:
            self.stop("CLOCK_INVALID",now)
        self.last_now = now
        if self.state not in ("ARMED_IDLE","EXECUTING"):
            return
        if not self.hw.epoch:
            self.stop(self.hw.reason,now)
            return
        reason = self.evidence.reason(now,self.required) if self.evidence else "SENSOR_UNKNOWN"
        if reason:
            self.stop(reason,now)
        elif self.state == "ARMED_IDLE" and now >= self.arm_deadline:
            self.stop("NOT_ARMED",now)
        elif self.state == "EXECUTING":
            if now >= self.lease or now >= self.goal_deadline:
                self.stop("SERIAL_LOSS" if now >= self.lease else "GOAL_LIMIT",now)
            elif self.evidence.traveled_m >= self.goal[2]:
                self.stop("COMPLETE",now)
        if self.hw.epoch:
            # Qualified-iteration heartbeat simulation, not electrical proof.
            self.hw.watchdog_deadline = now+150*MS

    def issue_challenge(self, now):
        self.tick(now)
        if not self.hw.epoch:
            return None
        if self.challenge and now < self.challenge[1]+150*MS:
            return None  # one outstanding; never refresh creation tick
        self.challenge_seq += 1
        if self.challenge_seq >= 2**32-1:
            self.stop("PROTOCOL_INVALID",now)
            return None
        self.challenge = (self.challenge_seq,now)
        return self.challenge_seq

    def receive(self, data, now, *, remaining_ms=None, profile2=False):
        self.tick(now)
        try:
            frame = decode(data)
        except (ValueError,TypeError):
            return False
        if frame.session != self.session or frame.seq <= self.seq:
            return False
        if frame.kind == INHIBIT:
            self.seq = frame.seq
            self.stop("CANCELLED",now)
            return True
        if not self.hw.epoch or not self.challenge:
            return False
        if frame.kind == REGISTER:
            arm,grant,goal,challenge,lease,duration,distance,speed = REG.unpack(frame.payload)
            if (self.state != "ARMED_IDLE" or self.goal or arm != self.hw.epoch
                    or not ident(grant) or not ident(goal)
                    or not 0 < duration <= 10_000 or not math.isfinite(distance)
                    or not 0 < distance <= .5 or not math.isfinite(speed) or not 0 < speed <= CRAWL):
                return False
        else:
            goal,challenge,lease,v,omega,remaining = CMD.unpack(frame.payload)
            if (self.state != "EXECUTING" or not self.goal or goal != self.goal[0]
                    or not all(math.isfinite(x) for x in (v,omega,remaining))
                    or not 0 <= v <= self.goal[3] or omega != 0
                    or now-self.last_command_tick < 45*MS
                    or v-self.v > .25*(now-self.last_command_tick)/1e9+1e-8
                    or not 0 < remaining <= self.goal[2]
                    or self.evidence.traveled_m >= self.goal[2]):
                return False
        if challenge != self.challenge[0] or not 0 < lease <= 150:
            return False
        deadline = self.challenge[1]+lease*MS
        if now >= deadline or (profile2 and frame.kind==REGISTER and now>=self.challenge[1]+duration*MS):
            return False
        # Profile 2 carries a remaining goal duration. Anchor to the original
        # challenge, never to receipt; it can only tighten the registered goal.
        goal_deadline = self.goal_deadline
        if remaining_ms is not None:
            if frame.kind != COMMAND or not 0 < remaining_ms <= 10000:
                return False
            goal_deadline = min(goal_deadline, self.challenge[1]+remaining_ms*MS)
            if now >= goal_deadline:
                return False
        challenge_created = self.challenge[1]
        self.seq, self.challenge = frame.seq,None
        if frame.kind == REGISTER:
            self.goal = (goal, grant, distance, speed)
            self.last_command_tick = now
            self.goal_deadline = (challenge_created if profile2 else now)+duration*MS
            self.state = "EXECUTING"
            self.lease = min(deadline,self.goal_deadline)
            self.v = 0.0  # registration never moves
        else:
            self.goal_deadline = goal_deadline
            if profile2:
                # The reported remaining distance can only tighten the local
                # registered bound; wheel evidence remains independently checked.
                self.goal = (self.goal[0],self.goal[1],
                             min(self.goal[2],self.evidence.traveled_m+remaining),self.goal[3])
            self.lease = min(deadline,self.goal_deadline)
            self.v = v
            self.last_command_tick = now
            self.audit.append((now, v, omega, self.lease))
        return True

    def snapshot(self, pi_now, translated_evidence, age_upper_ns=0):
        # Mock gateway receives a fresh sample with an injected conservative age bound.
        # Not a real clock-mapping serial adapter.
        self.snapshot_seq += 1
        return Snapshot(self.boot,self.pi_boot,self.snapshot_seq,self.hw.epoch,self.state,self.reason,
                        self.stop_confirmable and self.v == 0 and self.hw.epoch is None,
                        translated_evidence,pi_now+100*MS-age_upper_ns)


class MemoryWire:
    """Single-writer capability, no device names, network, or public actuator API."""
    def __init__(self, mcu):
        self.mcu = mcu
        self._writer = object()
        self.connected = True

    def transmit(self, writer, data, mcu_now, *, authority_deadline=None):
        return writer is self._writer and self.connected and self.mcu.receive(data,mcu_now)


class MockEdge:
    def __init__(self):
        self.boot = uid()
        self.session = uid()
        self.key = secrets.token_bytes(32)  # process-local, never written or logged
        self.active = None
        self.seq = 0

    def confirm(self, context, primitive, now, map_id, *, caregiver=False):
        if not caregiver or context.edge_boot != self.boot or context.authority_session != self.session:
            return None
        grant = Grant(context,primitive,now,now+5000*MS,map_id,uid())
        try:
            signed = replace(grant,tag=mac(self.key,grant))
        except (ValueError,TypeError,OverflowError,AttributeError):
            return None
        self.active,self.seq = signed,0
        return signed

    def permit(self, now, map_id):
        if self.active is None:
            return None
        self.seq += 1
        p = Permit(self.active.context,self.seq,now,250,map_id,uid())
        return replace(p,tag=mac(self.key,p))

    def suggest(self, _intent):
        # Inference has only non-authoritative suggestions; no signing API.
        return "SUGGESTION_ONLY"


class MockPi:
    def __init__(self, edge_boot, authority_session, verification_key, wire):
        self.boot = uid()
        self.edge_boot,self.authority_session = edge_boot,authority_session
        self.key = verification_key
        self.wire = wire
        self.session = uid()
        self.expected_mcu_boot = wire.mcu.boot
        self.snapshot_seq = 0
        self.seq = 0
        self.map = None
        self.snapshot = None
        self.state = "DISARMED"
        self.grant = None
        self.last_permit_seq = 0
        self.permit_deadline = 0
        self.goal_deadline = 0
        self.last_now = 0
        self.registered = False
        self.retired_epoch = None
        self.results = deque(maxlen=16)
        self.reason = "NONE"
        self.last_valid_permit = None
        self.last_cmd_time = None
        self.last_cmd_v = 0.0
        # Legacy memory-only Rig preserves its historical oracle. Real E1
        # adapters install the exclusive Pair verifier and freshness decision.
        self.authority_freshness = None
        self.motion_verifier = None
        self.decision_clock = None  # process adapter uses aligned live monotonic clocks

    def observe(self, snapshot, now, mcu_now):
        # A stale or wrong-session status can never refresh an existing observation.
        if (snapshot.boot != self.expected_mcu_boot or snapshot.pi_boot != self.boot):
            if self.grant:
                self.stop("WRONG_CONTEXT",now,mcu_now)
            self.snapshot = None
            self.state = "FAULT_LATCHED"
            return False
        if (snapshot.seq <= self.snapshot_seq or now >= snapshot.valid_until
                or snapshot.valid_until > now+100*MS
                or snapshot.state not in ("DISARMED","ARMED_IDLE","EXECUTING","FAULT_LATCHED","UNKNOWN")):
            return False
        self.snapshot_seq = snapshot.seq
        self.snapshot = snapshot
        if self.grant and (snapshot.epoch != self.grant.context.arm_epoch
                           or snapshot.boot != self.grant.context.mcu_boot):
            self.stop(snapshot.reason if snapshot.reason != "NONE" else "WRONG_CONTEXT",now,mcu_now)
        elif not self.grant and snapshot.state == "ARMED_IDLE" and snapshot.epoch and snapshot.epoch != self.retired_epoch:
            self.state = "ARMED_IDLE"
        return True

    def set_mapping(self, mapping, now, mcu_now):
        try:
            mapping.error(now)
            if mapping.edge_boot != self.edge_boot:
                raise ValueError("edge boot")
            if self.map and self.grant:
                self.map.error(now)  # refresh after expiry cannot preserve authority
                if (mapping.map_id != self.map.map_id or
                        abs(mapping.offset_ns-self.map.offset_ns) >
                        mapping.error_ns+self.map.error_ns):
                    raise ValueError("clock step")
        except ValueError:
            self.map = None
            if self.grant:
                self.stop("CLOCK_INVALID",now,mcu_now)
            return False
        self.map = mapping
        return True  # never changes existing permit deadline

    def health(self, now, required):
        if (not self.snapshot or now >= self.snapshot.valid_until or not self.snapshot.epoch
                or self.snapshot.state not in ("ARMED_IDLE","EXECUTING")):
            return "STATUS_UNKNOWN"
        if self.snapshot.reason != "NONE" or self.snapshot.stopped:
            return "STATUS_UNKNOWN"
        reason = self.snapshot.evidence.reason(now,required)
        if reason:
            return reason
        try:
            if not self.map:
                raise ValueError("no map")
            self.map.error(now)
        except (ValueError, OSError):
            return "CLOCK_INVALID"
        return None

    def authenticate(self, value, now):
        if self.motion_verifier is not None:
            return self.motion_verifier(value, now)
        return verified(self.key, value)  # historical in-memory oracle only

    def admit(self, grant, primitive, context, now, mcu_now):
        self.tick(now,mcu_now)
        if (self.grant or self.state != "ARMED_IDLE" or not isinstance(grant,Grant)
                or not self.authenticate(grant,now) or grant.context != context
                or grant.primitive != primitive):
            return False
        if self.decision_clock is not None:
            now=mcu_now=self.decision_clock()
            self.tick(now,mcu_now)
        if (self.grant or self.state!="ARMED_IDLE" or self.health(now,primitive.required_modalities)
                or self.snapshot.state!="ARMED_IDLE"):
            return False
        c = grant.context
        if ((c.robot_boot,c.mcu_boot,c.edge_boot,c.arm_epoch,c.authority_session) !=
                (self.boot,self.snapshot.boot,self.edge_boot,self.snapshot.epoch,self.authority_session)
                or c.arm_epoch == self.retired_epoch or grant.clock_map_id != self.map.map_id):
            return False
        try:
            self.map.deadline(now,grant.issued_edge_ns,
                              grant.admission_deadline_edge_ns-grant.issued_edge_ns)
        except ValueError:
            return False
        self.grant = grant
        self.goal_deadline = now+primitive.max_duration_ms*MS
        self.permit_deadline = min(now+150*MS,self.goal_deadline)
        self.last_permit_seq = 0
        self.registered = False
        self.last_cmd_time = None
        self.last_cmd_v = 0.0
        self.state = "EXECUTING"
        return True

    def permit(self,p,now,mcu_now):
        self.tick(now,mcu_now)  # late renewal cannot resurrect expired context
        if (not self.grant or not isinstance(p,Permit) or not self.authenticate(p,now)):
            return False
        if self.decision_clock is not None:
            now=mcu_now=self.decision_clock()
            self.tick(now,mcu_now)
        if (not self.grant or p.context != self.grant.context or not self.map
                or p.clock_map_id != self.map.map_id or p.seq <= self.last_permit_seq):
            return False
        try:
            deadline = self.map.deadline(now,p.created_edge_ns,p.ttl_ms*MS)
        except ValueError:
            return False
        self.last_permit_seq = p.seq
        self.last_valid_permit = now
        self.permit_deadline = min(deadline,now+150*MS,self.goal_deadline)
        return True

    def frame(self, kind, payload):
        self.seq += 1
        return encode(Frame(kind,self.session,self.seq,payload))

    def original_deadline(self, now):
        deadlines = [self.permit_deadline,self.goal_deadline,self.snapshot.valid_until,
                     self.snapshot.evidence.stamp+100*MS,
                     *(t+300*MS for t in self.snapshot.evidence.beam_stamps),
                     self.map.observed_pi_ns+1000*MS,
                     self.map.observed_pi_ns+(50*MS-self.map.error_ns)*10000+1]
        if self.authority_freshness is not None:
            deadlines.append(self.authority_freshness(now))
        return min(deadlines)

    def command(self, now, mcu_now, challenge, received_pi_ns, *, deliver=True):
        self.tick(now,mcu_now)
        if not self.grant or not self.last_permit_seq or not challenge:
            return None
        if not self.map or received_pi_ns < self.map.observed_pi_ns or not 0 <= now-received_pi_ns < 50*MS:
            return None
        # Subtract a synthetic delay margin and all original deadlines.
        try:
            limit = self.original_deadline(now)
        except (ValueError, OSError):
            self.stop("CLOCK_INVALID",now,mcu_now)
            return None
        lease = min(150,(limit-now-5*MS)//MS)
        if lease <= 0:
            return None
        c,p = self.grant.context,self.grant.primitive
        if not self.registered:
            duration = (self.goal_deadline-now-5*MS)//MS
            payload = REG.pack(c.arm_epoch,c.grant_id,c.goal_id,challenge,lease,
                               duration,p.distance_m,p.max_v_m_s)
            kind = REGISTER
        else:
            rem = p.distance_m-self.snapshot.evidence.traveled_m
            if rem <= 0:
                self.stop("COMPLETE",now,mcu_now)
                return None
            # Synthetic fixed crawl proposal. No geometry/dynamics assumed.
            if self.last_cmd_time is None or now-self.last_cmd_time < 50*MS:
                return None
            v = min(p.max_v_m_s,self.last_cmd_v+.24*(now-self.last_cmd_time)/1e9)
            payload = CMD.pack(c.goal_id,challenge,lease,v,0,rem)
            kind = COMMAND
        frame = self.frame(kind,payload)
        try:
            accepted = deliver and self.wire.transmit(self.wire._writer, frame,mcu_now,
                                                       authority_deadline=limit)
        except (ValueError, OSError, BufferError, ConnectionError):
            self.stop("SERIAL_LOSS",now,mcu_now)
            return None
        if accepted:
            if kind == REGISTER:
                self.registered = True
                self.last_cmd_time = now
            else:
                self.last_cmd_time = now
                self.last_cmd_v = v
        return frame

    def tick(self, now, mcu_now):
        if self.grant:
            reason = ("CLOCK_INVALID" if now < self.last_now else
                      self.health(now,self.grant.primitive.required_modalities))
            if not reason and now >= self.goal_deadline:
                reason = "GOAL_LIMIT"
            if not reason and now >= self.permit_deadline:
                reason = "STALE_PERMIT"
            if reason:
                self.stop(reason,now,mcu_now)
        self.last_now = now

    def stop(self,reason,now,mcu_now):
        grant = self.grant
        if grant:
            self.retired_epoch = grant.context.arm_epoch
        elif self.snapshot:
            self.retired_epoch = self.snapshot.epoch
        # Retire local authority before any potentially failing transport.
        self.grant = None
        self.last_permit_seq = 0
        self.registered = False
        self.permit_deadline = self.goal_deadline = 0
        self.state = "FAULT_LATCHED"
        self.reason = "STATUS_UNKNOWN"
        try:
            frame = self.frame(INHIBIT,INH.pack(0))
            acknowledged = self.wire.transmit(self.wire._writer,frame,mcu_now)
        except (ValueError, OSError, BufferError, ConnectionError):
            acknowledged = False
        # ACK is not physical stop proof; only virtual local observation.
        confirmed = bool(acknowledged and self.wire.mcu.stop_confirmable
                         and self.wire.mcu.v == 0 and self.wire.mcu.hw.epoch is None)
        if grant:
            terminal = ("SUCCEEDED" if reason == "COMPLETE" else
                        "CANCELLED" if reason == "CANCELLED" else "ABORTED") if confirmed else "ABORTED"
            self.results.append((grant.context.goal_id,terminal,reason if confirmed else "STATUS_UNKNOWN",confirmed))
        self.grant = None
        self.last_permit_seq = 0
        self.registered = False
        self.state = "DISARMED" if confirmed and reason in ("COMPLETE","CANCELLED","PHYSICAL_OFF") else "FAULT_LATCHED"
        self.reason = reason if confirmed else "STATUS_UNKNOWN"

    def cancel(self, goal_id, now, mcu_now):
        if not self.grant or self.grant.context.goal_id != goal_id:
            return False
        self.stop("CANCELLED",now,mcu_now)
        return True
