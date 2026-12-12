"""The shared corpus in apps/head/conformance, also run by the Swift package."""

from __future__ import annotations

import json

import pytest
from conftest import CONFORMANCE
from head_bridge import protocol

VALID = sorted((CONFORMANCE / "valid").glob("*.json"))
INVALID = sorted((CONFORMANCE / "invalid").glob("*.json"))


def test_corpus_is_present() -> None:
    assert VALID, f"no valid files under {CONFORMANCE}"
    assert INVALID, f"no invalid files under {CONFORMANCE}"


def test_validator_is_draft_2020_12() -> None:
    assert type(protocol.get_validator()).__name__ == "Draft202012Validator"


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_valid_message_decodes_and_round_trips(path) -> None:
    message = protocol.decode_text(path.read_text(encoding="utf-8"))
    assert protocol.decode_text(protocol.encode(message)) == message


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_schema_accepts_valid_message(path) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    assert protocol.get_validator().is_valid(obj)


def test_valid_corpus_covers_every_message_type() -> None:
    seen = {protocol.decode_text(p.read_text(encoding="utf-8")).type for p in VALID}
    assert seen == protocol.message_types()


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.name)
def test_invalid_message_is_rejected_with_the_expected_code(path) -> None:
    expected = int(path.name[:4])
    with pytest.raises(protocol.ProtocolError) as caught:
        protocol.decode_text(path.read_text(encoding="utf-8"))
    assert caught.value.code == expected, caught.value.message


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.name)
def test_schema_rejects_invalid_message(path) -> None:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        pytest.skip("not JSON; rejected before the schema")
    assert not protocol.get_validator().is_valid(obj)


def test_text_frame_over_64_kib_is_rejected_with_1005() -> None:
    with pytest.raises(protocol.ProtocolError) as caught:
        protocol.decode_text(" " * (protocol.MAX_TEXT_BYTES + 1))
    assert caught.value.code == protocol.Err.FRAME_TOO_LARGE


def test_encoding_refuses_an_out_of_range_body() -> None:
    message = protocol.Message("gaze.set", seq=1, t=0, body={"yaw_deg": 60, "pitch_deg": 0})
    with pytest.raises(protocol.ProtocolError) as caught:
        protocol.encode(message)
    assert caught.value.code == protocol.Err.INVALID_FIELD


def test_encoding_writes_explicit_null_time() -> None:
    text = protocol.encode(protocol.Message("blink", seq=1, t=None, body={}))
    assert json.loads(text) == {"v": 1, "type": "blink", "seq": 1, "t": None, "body": {}}


def test_sequence_counter_starts_at_one_and_wraps_to_one() -> None:
    counter = protocol.SequenceCounter()
    assert [counter.next(), counter.next()] == [1, 2]
    near_end = protocol.SequenceCounter(start_after=protocol.MAX_SEQ - 1)
    assert [near_end.next(), near_end.next()] == [protocol.MAX_SEQ, 1]


def test_direction_sets_partition_the_message_types() -> None:
    assert protocol.app_types() | protocol.bridge_types() == protocol.message_types()
    assert protocol.app_types() & protocol.bridge_types() == {"error"}


def test_timed_command_more_than_10_s_ahead_is_refused() -> None:
    protocol.check_timed_command(None, 1000)
    protocol.check_timed_command(11_000, 1000)
    with pytest.raises(ValueError):
        protocol.check_timed_command(11_001, 1000)
