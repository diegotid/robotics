"""Head protocol v1: envelope, schema validation and binary frames.

Normative specification: ``docs/software/head-protocol.md`` and
``docs/software/head-protocol.schema.json``. The schema file is read from the repository (or from
the path in ``HEAD_PROTOCOL_SCHEMA``); it is not copied here, so it cannot drift.

Error codes follow ``apps/head/conformance/README.md``.
"""

from __future__ import annotations

import enum
import functools
import json
import os
import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema.exceptions import best_match

PROTOCOL_VERSION = 1
MAX_TEXT_BYTES = 64 * 1024
MAX_BINARY_BYTES = 256 * 1024
HEADER_SIZE = 17
MIC_PAYLOAD_BYTES = 640
MAX_SEQ = 4294967295
SCHEMA_ENV = "HEAD_PROTOCOL_SCHEMA"

# How far ahead a timed command may be scheduled (head-protocol.md, section 4.3).
MAX_FUTURE_MS = 10_000
# Commands older than this are dropped silently by the app.
MAX_PAST_MS = 1_000


class Err:
    """Error and close codes (head-protocol.md, section 7)."""

    UNSUPPORTED_VERSION = 1001
    MALFORMED = 1002
    UNKNOWN_TYPE = 1003
    INVALID_FIELD = 1004
    FRAME_TOO_LARGE = 1005
    MIC_ALREADY_OPEN = 2001
    NO_SUCH_SESSION = 2002
    UNKNOWN_SOUND = 2003
    BINARY_OUTSIDE_WINDOW = 2004
    CAMERA_UNAVAILABLE = 3001
    PERMISSION_DENIED = 3002
    THERMAL_REFUSAL = 3003
    AUDIO_INTERRUPTED = 3004
    CAPABILITY_MISSING = 3005
    CLOSE_NORMAL_HANDOVER = 4000
    CLOSE_BUSY = 4001
    CLOSE_HEARTBEAT_TIMEOUT = 4002
    CLOSE_NO_COMMON_VERSION = 4003


class ProtocolError(Exception):
    """A protocol violation. ``code`` is the error code reported to the peer."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------


def find_schema_path() -> Path:
    override = os.environ.get(SCHEMA_ENV)
    if override:
        path = Path(override)
        if not path.is_file():
            raise FileNotFoundError(f"{SCHEMA_ENV} does not point to a file: {override}")
        return path
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "docs" / "software" / "head-protocol.schema.json"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "head-protocol.schema.json not found; run from a repository checkout or set "
        f"{SCHEMA_ENV}"
    )


@functools.lru_cache(maxsize=1)
def load_schema() -> dict[str, Any]:
    with open(find_schema_path(), encoding="utf-8") as handle:
        return json.load(handle)


@functools.lru_cache(maxsize=1)
def get_validator() -> jsonschema.protocols.Validator:
    """Draft 2020-12 validator with format checking (``format: date`` in ``hello``)."""
    schema = load_schema()
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())


def message_types() -> frozenset[str]:
    return frozenset(load_schema()["properties"]["type"]["enum"])


def app_types() -> frozenset[str]:
    """Types the app sends (``x-direction.app``)."""
    return frozenset(load_schema()["x-direction"]["app"])


def bridge_types() -> frozenset[str]:
    """Types the bridge sends (``x-direction.bridge``)."""
    return frozenset(load_schema()["x-direction"]["bridge"])


# ---------------------------------------------------------------------------
# Text messages
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Message:
    """One text message. ``t`` is common-clock milliseconds, or None before clock sync."""

    type: str
    seq: int
    t: int | None
    body: dict[str, Any] = field(default_factory=dict)
    re: int | None = None

    def to_object(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "v": PROTOCOL_VERSION,
            "type": self.type,
            "seq": self.seq,
            "t": self.t,
        }
        if self.re is not None:
            obj["re"] = self.re
        obj["body"] = self.body
        return obj


class SequenceCounter:
    """``seq`` of outgoing messages: starts at 1, wraps from 4294967295 to 1."""

    def __init__(self, start_after: int = 0) -> None:
        self._last = start_after

    def next(self) -> int:
        self._last = 1 if self._last >= MAX_SEQ else self._last + 1
        return self._last


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _reject_constant(name: str) -> Any:
    raise ValueError(f"{name} is not valid JSON")


_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _check_schema(obj: dict[str, Any]) -> None:
    error = best_match(get_validator().iter_errors(obj))
    if error is not None:
        path = ".".join(str(part) for part in error.absolute_path)
        where = f" at {path}" if path else ""
        raise ProtocolError(Err.INVALID_FIELD, f"{error.message[:160]}{where}")
    # RFC 3339 full-date only: Python 3.11 accepts more ISO 8601 shapes than the schema means.
    if obj["type"] == "hello":
        expires = obj["body"].get("profile_expires")
        if expires is not None and not _DATE.match(expires):
            raise ProtocolError(Err.INVALID_FIELD, "profile_expires must be YYYY-MM-DD")


def decode_text(raw: str | bytes) -> Message:
    """Parse and validate one text frame. Raises ``ProtocolError`` with the code to report."""
    data = raw.encode("utf-8") if isinstance(raw, str) else raw
    if len(data) > MAX_TEXT_BYTES:
        raise ProtocolError(Err.FRAME_TOO_LARGE, "text frame larger than 64 KiB")
    try:
        obj = json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
    except (ValueError, RecursionError) as error:  # UnicodeDecodeError is a ValueError
        raise ProtocolError(Err.MALFORMED, f"malformed JSON: {error}"[:200]) from None
    if not isinstance(obj, dict):
        raise ProtocolError(Err.MALFORMED, "message is not a JSON object")

    version = obj.get("v")
    if not _is_int(version):
        raise ProtocolError(Err.MALFORMED, "v is missing or not an integer")
    if version != PROTOCOL_VERSION:
        raise ProtocolError(Err.UNSUPPORTED_VERSION, f"unsupported protocol version {version}")

    type_name = obj.get("type")
    if not isinstance(type_name, str):
        raise ProtocolError(Err.MALFORMED, "type is missing or not a string")
    seq = obj.get("seq")
    if not _is_int(seq) or not 1 <= seq <= MAX_SEQ:
        raise ProtocolError(Err.MALFORMED, "seq is missing or out of range")
    if "t" not in obj:
        raise ProtocolError(Err.MALFORMED, "t is missing")
    t = obj["t"]
    if t is not None and (not _is_int(t) or t < 0):
        raise ProtocolError(Err.MALFORMED, "t must be a non-negative integer or null")
    re_value = obj.get("re")
    if "re" in obj and (not _is_int(re_value) or not 1 <= re_value <= MAX_SEQ):
        raise ProtocolError(Err.MALFORMED, "re is out of range")
    body = obj.get("body")
    if not isinstance(body, dict):
        raise ProtocolError(Err.MALFORMED, "body is missing or not an object")

    if type_name not in message_types():
        raise ProtocolError(Err.UNKNOWN_TYPE, f"unknown message type {type_name}")
    _check_schema(obj)
    return Message(type=type_name, seq=seq, t=t, body=body, re=re_value)


def encode(message: Message) -> str:
    """Serialize one message, refusing anything the schema does not accept."""
    obj = message.to_object()
    _check_schema(obj)
    text = json.dumps(obj, separators=(",", ":"), allow_nan=False, ensure_ascii=False)
    if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
        raise ProtocolError(Err.FRAME_TOO_LARGE, "text frame larger than 64 KiB")
    return text


def check_timed_command(at: int | None, now_ms: int) -> None:
    """Refuse a command scheduled more than 10 s ahead (the app would answer error 1004)."""
    if at is not None and at > now_ms + MAX_FUTURE_MS:
        raise ValueError("at is more than 10 s in the future")


# ---------------------------------------------------------------------------
# Binary frames
# ---------------------------------------------------------------------------


class BinaryKind(enum.IntEnum):
    MIC_PCM = 0x01  # app -> bridge, stream = microphone session
    TTS_PCM = 0x02  # bridge -> app, stream = utterance
    JPEG = 0x03  # app -> bridge, stream = 0


# kind u8, stream u32, seq u32, t_us u64; "<" means little-endian with no padding.
_HEADER = struct.Struct("<BIIQ")
assert _HEADER.size == HEADER_SIZE


@dataclass(frozen=True)
class BinaryFrame:
    kind: BinaryKind
    stream: int
    seq: int
    t_us: int
    payload: bytes = b""


def encode_binary(frame: BinaryFrame) -> bytes:
    if HEADER_SIZE + len(frame.payload) > MAX_BINARY_BYTES:
        raise ProtocolError(Err.FRAME_TOO_LARGE, "binary frame larger than 256 KiB")
    try:
        header = _HEADER.pack(int(frame.kind), frame.stream, frame.seq, frame.t_us)
    except struct.error as error:
        raise ProtocolError(Err.INVALID_FIELD, f"binary header field out of range: {error}") from None
    return header + frame.payload


def decode_binary(data: bytes) -> BinaryFrame:
    if len(data) > MAX_BINARY_BYTES:
        raise ProtocolError(Err.FRAME_TOO_LARGE, "binary frame larger than 256 KiB")
    if len(data) < HEADER_SIZE:
        raise ProtocolError(Err.INVALID_FIELD, "binary frame shorter than the 17-byte header")
    kind, stream, seq, t_us = _HEADER.unpack_from(data, 0)
    try:
        kind_enum = BinaryKind(kind)
    except ValueError:
        raise ProtocolError(Err.INVALID_FIELD, f"unknown binary frame kind {kind}") from None
    return BinaryFrame(kind_enum, stream, seq, t_us, bytes(data[HEADER_SIZE:]))


def validate_payload(frame: BinaryFrame, tts_sample_rate: int | None = None) -> None:
    """Check the payload against its kind (head-protocol.md, section 5)."""
    size = len(frame.payload)
    if frame.kind is BinaryKind.MIC_PCM:
        if size != MIC_PAYLOAD_BYTES:
            raise ProtocolError(Err.INVALID_FIELD, "microphone frame must carry exactly 640 bytes")
    elif frame.kind is BinaryKind.TTS_PCM:
        if size % 2 != 0:
            raise ProtocolError(Err.INVALID_FIELD, "TTS payload must be whole 16-bit samples")
        if tts_sample_rate is not None:
            samples = size // 2
            if not 20 * tts_sample_rate <= samples * 1000 <= 200 * tts_sample_rate:
                raise ProtocolError(Err.INVALID_FIELD, "TTS frame must last 20 to 200 ms")
    elif size == 0:
        raise ProtocolError(Err.INVALID_FIELD, "JPEG payload must not be empty")
