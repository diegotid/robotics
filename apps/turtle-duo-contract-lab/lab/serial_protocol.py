"""Complete bounded E1 virtual serial profile, version 2 (not deployed firmware).

Little-endian fixed payloads, CRC-32C, COBS and zero delimiter; maximum decoded
frame 192 bytes. Version 1 remains intact in wire.py for historical regressions.
No device access is implemented here. Every telemetry datum has its own validity.
"""
from dataclasses import dataclass
import math
import struct
from .contracts import CRAWL, ident, uint
from .wire import HEADER, MAX_DECODED, crc32c, cobs_encode, cobs_decode

VERSION = 2
REGISTER, COMMAND, INHIBIT = 1, 2, 3
HELLO, HELLO_ACK, STATE, RANGES, EVENT, CHALLENGE, ACK, FAULT = range(4, 12)
REVISION, CAPS = 1, 1  # Synthetic forward-only revision; no physical calibration.
HELLO_FIELDS = struct.Struct('<16s16s16sII')  # Pi/MCU boots, nonce, revision, caps
REGISTER_FIELDS = struct.Struct('<16s16s16sIHIffBI Iff'.replace(' ', ''))
COMMAND_FIELDS = struct.Struct('<16sIHffffI')  # goal, challenge, lease, v,w,remaining,turn,time
STATE_FIELDS = struct.Struct('<Q16sBI4B I H qq ff B f B'.replace(' ', ''))
RANGE_READING = struct.Struct('<BQ B f'.replace(' ', ''))
RANGE_FIELDS = struct.Struct('<B' + 'BQBf'*4)  # count plus fixed four slots, no variable allocation
EVENT_FIELDS = struct.Struct('<QIBB16s')
CHALLENGE_FIELDS = struct.Struct('<IQQ')
ACK_FIELDS = struct.Struct('<IBBQ')
FAULT_FIELDS = struct.Struct('<QBI')
LAYOUTS = {REGISTER: REGISTER_FIELDS, COMMAND: COMMAND_FIELDS,
           INHIBIT: struct.Struct('<B'), HELLO: HELLO_FIELDS, HELLO_ACK: HELLO_FIELDS,
           STATE: STATE_FIELDS, RANGES: RANGE_FIELDS, EVENT: EVENT_FIELDS,
           CHALLENGE: CHALLENGE_FIELDS, ACK: ACK_FIELDS, FAULT: FAULT_FIELDS}


@dataclass(frozen=True)
class Packet:
    kind: int
    session: bytes
    seq: int
    values: tuple


def validate(kind, values):
    layout = LAYOUTS.get(kind)
    if layout is None:
        raise ValueError('unknown serial type')
    try:
        payload = layout.pack(*values)
    except (struct.error, OverflowError, TypeError) as error:
        raise ValueError('serial payload bounds') from error
    # Check decoded values, including float32 overflow/normalization.
    v = layout.unpack(payload)
    if any(type(x) is float and not math.isfinite(x) for x in v):
        raise ValueError('nonfinite serial field')
    if kind in (HELLO, HELLO_ACK):
        if not all(ident(x) for x in v[:3]) or v[3:] != (REVISION, CAPS):
            raise ValueError('handshake identity or revision')
    elif kind == REGISTER:
        arm, grant, goal, challenge, lease, duration, distance, speed, primitive, modalities, revision, angle, omega = v
        if (not all(ident(x) for x in (arm, grant, goal)) or not 0 < challenge < 2**32-1
                or not 0 < lease <= 150 or not 0 < duration <= 10000
                or not 0 < distance <= .5 or not 0 < speed <= CRAWL or primitive != 0
                or modalities != 0 or revision != REVISION or angle != 0 or omega != 0):
            raise ValueError('unqualified registration')
    elif kind == COMMAND:
        goal, challenge, lease, speed, omega, distance, turn, remaining_ms = v
        if (not ident(goal) or not 0 < challenge < 2**32-1 or not 0 < lease <= 150
                or not 0 <= speed <= CRAWL or omega != 0 or not 0 < distance <= .5
                or turn != 0 or not 0 < remaining_ms <= 10000):
            raise ValueError('command bounds')
    elif kind == STATE:
        if (v[2] > 4 or any(x > 1 for x in (v[4], v[5], v[6], v[-1]))
                or v[7] > 15 or v[-3] > 7 or v[-2] < 0 or any(abs(x) > CRAWL for x in v[12:14])):
            raise ValueError('state flags')
    elif kind == RANGES:
        if not 0 <= v[0] <= 4:
            raise ValueError('range count')
        zones = set()
        for i in range(4):
            zone, tick, validity, distance = v[1+i*4:5+i*4]
            if i < v[0]:
                if zone > 3 or zone in zones or validity > 5 or (validity == 1 and not 0 < distance <= 4) or (validity != 1 and distance != 0):
                    raise ValueError('range validity')
                zones.add(zone)
            elif (zone, tick, validity, distance) != (0, 0, 0, 0):
                raise ValueError('unused range slot')
    elif kind == EVENT:
        if v[2] > 27 or v[3] > 2:
            raise ValueError('event enum')
    elif kind == CHALLENGE:
        if not 0 < v[0] < 2**32-1 or not 0 < v[2]-v[1] <= 150_000_000:
            raise ValueError('challenge lifetime')
    elif kind == ACK:
        if not 0 < v[0] < 2**32-1 or v[1] > 1 or v[2] > 27:
            raise ValueError('ack enum')
    elif kind in (FAULT, INHIBIT):
        if v[1 if kind == FAULT else 0] > 27:
            raise ValueError('reason enum')
    return payload


def encode(packet):
    if not ident(packet.session) or not uint(packet.seq, 32) or not 0 < packet.seq < 2**32-1:
        raise ValueError('serial session or sequence')
    payload = validate(packet.kind, packet.values)
    raw = HEADER.pack(VERSION, packet.kind, len(payload), packet.session, packet.seq) + payload
    if len(raw)+4 > MAX_DECODED:
        raise ValueError('serial size')
    return cobs_encode(raw + struct.pack('<I', crc32c(raw))) + b'\0'


def decode(data):
    if type(data) is not bytes or not 2 <= len(data) <= MAX_DECODED+2 or data[-1] != 0 or 0 in data[:-1]:
        raise ValueError('serial framing')
    raw = cobs_decode(data[:-1])
    if not HEADER.size+4 <= len(raw) <= MAX_DECODED:
        raise ValueError('serial size')
    version, kind, length, session, seq = HEADER.unpack_from(raw)
    if version != VERSION or kind not in LAYOUTS or length != LAYOUTS[kind].size or length != len(raw)-HEADER.size-4:
        raise ValueError('serial version/type/length')
    if crc32c(raw[:-4]) != struct.unpack('<I', raw[-4:])[0]:
        raise ValueError('serial CRC')
    packet = Packet(kind, session, seq, LAYOUTS[kind].unpack(raw[HEADER.size:-4]))
    encode(packet)  # Same strict semantic boundary on both sides.
    return packet


class StreamParser:
    """One fixed-size partial slot, 25 ms partial timeout, discard through delimiter.

    Invalid, timed-out and oversized frames yield no packet and cannot renew any
    lease. A caller must tick this parser even when no further byte arrives.
    """
    def __init__(self):
        self.buffer = bytearray()
        self.started = None
        self.discard = False
        self.errors = 0
        self.last_now = 0

    def tick(self, now):
        if now < self.last_now or (self.started is not None and now-self.started >= 25_000_000):
            self.buffer.clear()
            self.started = None
            self.discard = True
            self.errors += 1
        self.last_now = now

    def feed(self, data, now):
        self.tick(now)
        result = []
        for byte in data:
            if byte == 0:
                if self.buffer and not self.discard:
                    try:
                        result.append(decode(bytes(self.buffer)+b'\0'))
                    except ValueError:
                        self.errors += 1
                self.buffer.clear()
                self.started, self.discard = None, False
            elif not self.discard:
                if self.started is None:
                    self.started = now
                self.buffer.append(byte)
                if len(self.buffer) > MAX_DECODED+1:
                    self.buffer.clear()
                    self.started, self.discard = None, True
                    self.errors += 1
        return result


class Session:
    """Strict receiver sequence and direction; handshake always retires authority."""
    def __init__(self, inbound):
        self.inbound = frozenset(inbound)
        self.session = None
        self.seq = 0

    def establish(self, packet, pi_boot, mcu_boot, nonce):
        if packet.kind not in (HELLO, HELLO_ACK) or packet.values != (pi_boot, mcu_boot, nonce, REVISION, CAPS):
            raise ValueError('unmatched handshake')
        self.session, self.seq = packet.session, packet.seq

    def accept(self, packet):
        if packet.kind not in self.inbound or packet.session != self.session or packet.seq <= self.seq:
            raise ValueError('serial direction/session/replay')
        self.seq = packet.seq
        return packet
