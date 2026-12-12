"""head_bridge: host-side client of the robot head protocol v1."""

from .client import BridgeConfig, HandshakeError, HeadClient, backoff_delays, run_forever
from .clock import ClockEstimate, ClockEstimator, MonotonicClock, estimate
from .protocol import (
    BinaryFrame,
    BinaryKind,
    Err,
    Message,
    ProtocolError,
    decode_binary,
    decode_text,
    encode,
    encode_binary,
)
from .simulator import PhoneSimulator, SimConfig

__all__ = [
    "BinaryFrame",
    "BinaryKind",
    "BridgeConfig",
    "ClockEstimate",
    "ClockEstimator",
    "Err",
    "HandshakeError",
    "HeadClient",
    "Message",
    "MonotonicClock",
    "PhoneSimulator",
    "ProtocolError",
    "SimConfig",
    "backoff_delays",
    "decode_binary",
    "decode_text",
    "encode",
    "encode_binary",
    "estimate",
    "run_forever",
]
