"""Pure motion-contract value types. No ROS, sockets or physical device adapters."""
from dataclasses import dataclass, fields
import hashlib
import hmac
import math
import struct
import uuid

MS = 1_000_000
U64 = 2**64 - 1
MAJOR = 1
MINOR = 0
KEY_ID = "synthetic-caregiver"
FOOTPRINT = "synthetic-forward-v1"
POLICY = "synthetic-v1"
# Only a synthetic crawl envelope, not derived from any measured geometry.
CRAWL = struct.unpack("<f", struct.pack("<f", 0.05))[0]


def uid():
    return uuid.uuid4().bytes


def uint(value, bits=64):
    return type(value) is int and 0 <= value < 2**bits


def ident(value):
    return type(value) is bytes and len(value) == 16 and any(value)


def real(value):
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def bounded_text(value, size):
    return type(value) is str and 0 < len(value) <= size and value.isascii()


def str_bytes(value):
    data = value.encode("ascii")
    return bytes([len(data)]) + data


@dataclass(frozen=True)
class Context:
    robot_boot: bytes
    mcu_boot: bytes
    edge_boot: bytes
    arm_epoch: bytes
    grant_id: bytes
    goal_id: bytes
    authority_session: bytes

    def valid(self):
        return all(ident(getattr(self, f.name)) for f in fields(self))

    def canonical(self):
        if not self.valid():
            raise ValueError("context")
        return b"".join(getattr(self, f.name) for f in fields(self))


@dataclass(frozen=True)
class Primitive:
    kind: int = 0  # forward; turn is explicitly not supported in this lab
    distance_m: float = 0.25
    angle_rad: float = 0.0
    max_v_m_s: float = CRAWL
    max_omega_rad_s: float = 0.0
    max_duration_ms: int = 10_000
    required_modalities: int = 0  # bits 0/1: synthetic eyes/mouth health
    footprint_revision: str = FOOTPRINT

    def valid(self):
        return (uint(self.kind, 8) and self.kind == 0
                and all(real(x) for x in (self.distance_m, self.angle_rad,
                                         self.max_v_m_s, self.max_omega_rad_s))
                and 0 < self.distance_m <= 0.5 and self.angle_rad == 0
                and 0 < self.max_v_m_s <= CRAWL and self.max_omega_rad_s == 0
                and uint(self.max_duration_ms, 32) and 0 < self.max_duration_ms <= 10_000
                and uint(self.required_modalities, 32) and self.required_modalities <= 3
                and self.footprint_revision == FOOTPRINT)

    def canonical(self):
        if not self.valid():
            raise ValueError("primitive")
        # Float64 canonical bytes preserve the exact decoded float32 value;
        # ROS clients must normalize to the generated float32 wire value BEFORE signing.
        return struct.pack("<BddddII", self.kind, self.distance_m, self.angle_rad,
                           self.max_v_m_s, self.max_omega_rad_s, self.max_duration_ms,
                           self.required_modalities) + str_bytes(self.footprint_revision)


@dataclass(frozen=True)
class Grant:
    context: Context
    primitive: Primitive
    issued_edge_ns: int
    admission_deadline_edge_ns: int
    clock_map_id: bytes
    nonce: bytes
    policy_revision: str = POLICY
    key_id: str = KEY_ID
    tag: bytes = b""

    def canonical(self):
        if not (uint(self.issued_edge_ns) and uint(self.admission_deadline_edge_ns)
                and 0 < self.admission_deadline_edge_ns - self.issued_edge_ns <= 5000*MS
                and ident(self.clock_map_id) and ident(self.nonce)
                and self.policy_revision == POLICY and self.key_id == KEY_ID):
            raise ValueError("grant")
        return (b"QUILLO-LAB/GRANT/1\0" + self.context.canonical() +
                self.primitive.canonical() + str_bytes(self.policy_revision)
                + str_bytes(self.key_id)
                + struct.pack("<QQ", self.issued_edge_ns, self.admission_deadline_edge_ns)
                + self.clock_map_id + self.nonce)


@dataclass(frozen=True)
class Permit:
    context: Context
    seq: int
    created_edge_ns: int
    ttl_ms: int
    clock_map_id: bytes
    trace_id: bytes
    key_id: str = KEY_ID
    tag: bytes = b""

    def canonical(self):
        if not (uint(self.seq) and 0 < self.seq < U64 and uint(self.created_edge_ns)
                and uint(self.ttl_ms, 16) and 0 < self.ttl_ms <= 250
                and ident(self.clock_map_id) and ident(self.trace_id)
                and self.key_id == KEY_ID):
            raise ValueError("permit")
        return (b"QUILLO-LAB/PERMIT/1\0" + self.context.canonical()
                + struct.pack("<QQH", self.seq, self.created_edge_ns, self.ttl_ms)
                + self.clock_map_id + self.trace_id + str_bytes(self.key_id))


def mac(key, value):
    return hmac.digest(key, value.canonical(), hashlib.sha256)


def verified(key, value):
    try:
        return type(value.tag) is bytes and len(value.tag) == 32 and hmac.compare_digest(
            value.tag, mac(key, value))
    except (ValueError, TypeError, AttributeError, OverflowError, struct.error):
        return False


@dataclass(frozen=True)
class ClockMap:
    """Receiver-local mapping from a four-timestamp, authenticated mock exchange.

    Bounds do not assume symmetric delay. The 1 ms + 100 ppm allowance
    is synthetic; it is not a measured clock qualification.
    """
    map_id: bytes
    edge_boot: bytes
    offset_ns: int
    error_ns: int
    observed_pi_ns: int

    @classmethod
    def from_exchange(cls, map_id, edge_boot, t0, t1, t2, t3):
        if not (ident(map_id) and ident(edge_boot) and
                all(uint(t) for t in (t0,t1,t2,t3)) and t0 <= t3 and t1 <= t2):
            raise ValueError("clock sample")
        low, high = t0-t1, t3-t2
        if high < low or t3-t0 > 500*MS:
            raise ValueError("clock interval")
        offset = (low+high)//2
        return cls(map_id, edge_boot, offset, high-offset+MS, t3)

    def error(self, now):
        elapsed = now-self.observed_pi_ns
        if elapsed < 0 or elapsed >= 1000*MS:
            raise ValueError("expired map")
        e = self.error_ns + (elapsed+9999)//10000
        if e > 50*MS:
            raise ValueError("uncertain map")
        return e

    def deadline(self, now, stamp, ttl_ns):
        if not uint(stamp) or not uint(ttl_ns):
            raise ValueError("stamp")
        error = self.error(now)
        age = now-(stamp+self.offset_ns)
        if age < -error or age+error >= ttl_ns:
            raise ValueError("stale/future")
        return now + ttl_ns-max(0,age+error)


@dataclass(frozen=True)
class ClockRequest:
    pi_boot: bytes
    nonce: bytes
    t0: int


@dataclass(frozen=True)
class ClockReply:
    request: ClockRequest
    edge_boot: bytes
    map_id: bytes
    t1: int
    t2: int
    tag: bytes = b""

    def canonical(self):
        r=self.request
        if not (all(ident(x) for x in (r.pi_boot,r.nonce,self.edge_boot,self.map_id))
                and all(uint(t) for t in (r.t0,self.t1,self.t2)) and self.t1<=self.t2):
            raise ValueError("clock reply")
        return (b"QUILLO-LAB/CLOCK/1\0"+r.pi_boot+r.nonce+self.edge_boot+self.map_id
                +struct.pack("<QQQ",r.t0,self.t1,self.t2))


class ClockExchange:
    """One outstanding request, authenticated reply, local t3 (no remote receipt oracle)."""
    def __init__(self,pi_boot,edge_boot,key,map_id):
        self.pi_boot,self.edge_boot,self.key,self.map_id=pi_boot,edge_boot,key,map_id
        self.pending=None

    def begin(self,now):
        self.pending=ClockRequest(self.pi_boot,uid(),now)
        return self.pending

    def finish(self,reply,now):
        if (self.pending is None or reply.request!=self.pending
                or reply.edge_boot!=self.edge_boot or reply.map_id!=self.map_id
                or not verified(self.key,reply)):
            raise ValueError("unmatched or unauthenticated clock reply")
        self.pending=None
        return ClockMap.from_exchange(self.map_id,self.edge_boot,reply.request.t0,
                                      reply.t1,reply.t2,now)
