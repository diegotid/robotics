"""Binary header and clock estimation. Mirrors BinaryFrameTests.swift and ClockSyncTests.swift."""

from __future__ import annotations

import pytest
from head_bridge import clock
from head_bridge.protocol import (
    MAX_BINARY_BYTES,
    BinaryFrame,
    BinaryKind,
    Err,
    ProtocolError,
    decode_binary,
    encode_binary,
    validate_payload,
)

HEADER = BinaryFrame(BinaryKind.MIC_PCM, 0x01020304, 5, 0x1122334455667788)


def test_header_is_seventeen_bytes_little_endian() -> None:
    assert encode_binary(HEADER) == bytes(
        [0x01, 0x04, 0x03, 0x02, 0x01, 0x05, 0, 0, 0, 0x88, 0x77, 0x66, 0x55, 0x44, 0x33, 0x22, 0x11]
    )


def test_frame_round_trip() -> None:
    frame = BinaryFrame(BinaryKind.MIC_PCM, 3, 9, 123456789, bytes(range(250)) * 2 + bytes(140))
    assert decode_binary(encode_binary(frame)) == frame


@pytest.mark.parametrize("kind", list(BinaryKind))
def test_every_kind_is_accepted(kind) -> None:
    assert decode_binary(encode_binary(BinaryFrame(kind, 0, 0, 0))).kind is kind


def test_short_header_and_unknown_kind_are_rejected_with_1004() -> None:
    good = encode_binary(HEADER)
    for bad in (good[:16], bytes([9]) + good[1:]):
        with pytest.raises(ProtocolError) as caught:
            decode_binary(bad)
        assert caught.value.code == Err.INVALID_FIELD


def test_frame_over_256_kib_is_rejected_with_1005() -> None:
    with pytest.raises(ProtocolError) as caught:
        decode_binary(encode_binary(HEADER) + bytes(MAX_BINARY_BYTES))
    assert caught.value.code == Err.FRAME_TOO_LARGE
    with pytest.raises(ProtocolError) as caught:
        encode_binary(BinaryFrame(BinaryKind.JPEG, 0, 0, 0, bytes(MAX_BINARY_BYTES)))
    assert caught.value.code == Err.FRAME_TOO_LARGE


def test_frame_of_exactly_the_maximum_size_is_accepted() -> None:
    frame = BinaryFrame(BinaryKind.JPEG, 0, 0, 0, bytes(MAX_BINARY_BYTES - 17))
    assert len(decode_binary(encode_binary(frame)).payload) == MAX_BINARY_BYTES - 17


def test_payload_rules() -> None:
    mic = lambda n: BinaryFrame(BinaryKind.MIC_PCM, 1, 0, 0, bytes(n))  # noqa: E731
    tts = lambda n: BinaryFrame(BinaryKind.TTS_PCM, 1, 0, 0, bytes(n))  # noqa: E731
    validate_payload(mic(640))
    with pytest.raises(ProtocolError):
        validate_payload(mic(639))
    validate_payload(tts(640), 16000)
    validate_payload(tts(6400), 16000)
    validate_payload(tts(882), 22050)
    for bad in (320, 6402):
        with pytest.raises(ProtocolError):
            validate_payload(tts(bad), 16000)
    with pytest.raises(ProtocolError):
        validate_payload(tts(641))
    with pytest.raises(ProtocolError):
        validate_payload(BinaryFrame(BinaryKind.JPEG, 0, 0, 0))


# ---------------------------------------------------------------- clock

PHONE_AHEAD_US = 5_000_000


def sample(outbound: int, inbound: int, t0: int = 1_000_000) -> tuple[int, int, int, int]:
    t1 = t0 + outbound + PHONE_AHEAD_US
    t2 = t1 + 100
    t3 = t2 - PHONE_AHEAD_US + inbound
    return t0, t1, t2, t3


def test_symmetric_delays_give_the_exact_offset() -> None:
    result = clock.estimate(*sample(500, 500))
    assert result is not None
    assert result.offset_us == -PHONE_AHEAD_US
    assert result.rtt_us == 1000
    assert result.rtt_ms == pytest.approx(1.0)
    assert result.error_ms == pytest.approx(0.5)


def test_arithmetic_example_shared_with_swift() -> None:
    assert clock.estimate(1_000_000, 6_000_500, 6_000_600, 1_001_100) == clock.ClockEstimate(-5_000_000, 1000)


def test_asymmetric_delays_stay_within_half_the_round_trip() -> None:
    result = clock.estimate(*sample(2000, 500))
    assert result is not None and result.rtt_us == 2500
    error = abs(result.offset_us + PHONE_AHEAD_US)
    assert error == 750
    assert error / 1000 <= result.error_ms


@pytest.mark.parametrize(
    "stamps",
    [(100, 0, 0, 50), (0, 500, 400, 1000), (0, 0, 2000, 1000), (-1, 0, 0, 10)],
)
def test_inconsistent_timestamps_are_rejected(stamps) -> None:
    assert clock.estimate(*stamps) is None


def test_offset_rounds_toward_negative_infinity() -> None:
    result = clock.estimate(0, 2, 2, 1)
    assert result is not None and result.offset_us == -2


def test_estimator_picks_the_lowest_round_trip_and_forgets_old_samples() -> None:
    estimator = clock.ClockEstimator()
    for index, delay in enumerate([450, 200, 600]):
        assert estimator.add(*sample(delay, delay, t0=index * 1_000_000))
    assert estimator.best is not None and estimator.best.rtt_us == 400

    small = clock.ClockEstimator(window=2)
    for delay in (50, 300, 400):
        small.add(*sample(delay, delay))
    assert small.sample_count == 2
    assert small.best is not None and small.best.rtt_us == 600
    assert not small.add(100, 0, 0, 50)


def test_clock_set_body_matches_the_schema_fields() -> None:
    result = clock.estimate(*sample(500, 500))
    assert result is not None
    assert result.clock_set_body() == {"offset_us": -5_000_000, "rtt_ms": 1.0, "error_ms": 0.5}
