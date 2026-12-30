"""Bounded synthetic serial codec: COBS + CRC-32C, little endian.

Only memory bytes are accepted/returned. No serial port or hardware API.
"""
import struct
from dataclasses import dataclass
from .contracts import ident, uint

VERSION = 1
REGISTER = 1
COMMAND = 2
INHIBIT = 3
MAX_DECODED = 192
HEADER = struct.Struct("<BBH16sI")
REG = struct.Struct("<16s16s16sI H I ff")  # arm/grant/goal, challenge, lease, duration, distance, speed
CMD = struct.Struct("<16sI H ff f")  # goal, challenge, lease, v, omega, remaining distance
INH = struct.Struct("<B")


def crc32c(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0x82F63B78 if crc & 1 else 0)
    return crc ^ 0xFFFFFFFF


def cobs_encode(data):
    out = bytearray(b"\0")
    code_index, code = 0, 1
    for b in data:
        if b == 0 or code == 255:
            out[code_index] = code
            code_index = len(out)
            out.append(0)
            code = 1
            if b == 0:
                continue
        out.append(b)
        code += 1
    out[code_index] = code
    return bytes(out)


def cobs_decode(data):
    result = bytearray()
    i = 0
    while i < len(data):
        code = data[i]
        if code == 0 or i+code > len(data):
            raise ValueError("COBS")
        result.extend(data[i+1:i+code])
        i += code
        if i < len(data) and code != 255:
            result.append(0)
    return bytes(result)


@dataclass(frozen=True)
class Frame:
    kind: int
    session: bytes
    seq: int
    payload: bytes


def encode(frame):
    if (frame.kind not in (REGISTER, COMMAND, INHIBIT) or not ident(frame.session)
            or not uint(frame.seq,32) or not 0 < frame.seq < 2**32-1
            or type(frame.payload) is not bytes):
        raise ValueError("header")
    raw = HEADER.pack(VERSION, frame.kind, len(frame.payload), frame.session, frame.seq) + frame.payload
    if len(raw)+4 > MAX_DECODED:
        raise ValueError("size")
    return cobs_encode(raw+struct.pack("<I",crc32c(raw)))+b"\0"


def decode(data):
    if type(data) is not bytes or not 2 <= len(data) <= MAX_DECODED+2 or data[-1] != 0 or 0 in data[:-1]:
        raise ValueError("framing")
    raw = cobs_decode(data[:-1])
    if not HEADER.size+4 <= len(raw) <= MAX_DECODED:
        raise ValueError("size")
    v, kind, n, session, seq = HEADER.unpack_from(raw)
    if v != VERSION or not ident(session) or not 0 < seq < 2**32-1:
        raise ValueError("version/session/seq")
    layout = {REGISTER:REG,COMMAND:CMD,INHIBIT:INH}.get(kind)
    if layout is None or n != layout.size or n != len(raw)-HEADER.size-4:
        raise ValueError("type/length")
    if crc32c(raw[:-4]) != struct.unpack("<I",raw[-4:])[0]:
        raise ValueError("CRC")
    return Frame(kind,session,seq,raw[HEADER.size:-4])
