"""The bridge client against the phone simulator: handshake, clock, commands, audio, faults.

No iPhone and no network beyond the loopback interface. Timing values are the protocol minimums
(heartbeat 500 ms, link timeout 1000 ms) so the whole file runs in tens of seconds.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import AsyncIterator, Callable

import pytest
from head_bridge import (
    BridgeConfig,
    HandshakeError,
    HeadClient,
    PhoneSimulator,
    SimConfig,
    run_forever,
)
from head_bridge.protocol import BinaryFrame, BinaryKind, Err, encode_binary


def fast(**overrides: object) -> BridgeConfig:
    values: dict[str, object] = {"clock_burst_interval_s": 0.02}
    values.update(overrides)
    return BridgeConfig(**values)  # type: ignore[arg-type]


@contextlib.asynccontextmanager
async def linked(
    sim: SimConfig | None = None, bridge: BridgeConfig | None = None
) -> AsyncIterator[tuple[HeadClient, PhoneSimulator]]:
    async with PhoneSimulator(sim) as phone:
        client = HeadClient(phone.url, bridge or fast())
        try:
            await client.connect()
            yield client, phone
        finally:
            await client.close()


async def until(predicate: Callable[[], bool], timeout: float = 3.0) -> None:
    async def poll() -> None:
        while not predicate():
            await asyncio.sleep(0.01)

    await asyncio.wait_for(poll(), timeout)


# ------------------------------------------------------------------ handshake


async def test_handshake_negotiates_the_session() -> None:
    async with linked() as (client, phone):
        assert client.role == "eyes"
        assert client.proto == 1
        assert client.hello is not None and client.hello.t is None  # no clock sync yet at hello
        assert client.hello.body["model"] == "iPhone 7"
        assert phone.helloed
        assert phone.params == {
            "proto": 1,
            "role": "eyes",
            "mic_max_ms": 15000,
            "heartbeat_ms": 1000,
            "link_timeout_ms": 3000,
        }


async def test_clock_offset_is_estimated_within_its_error_bound() -> None:
    async with linked() as (client, phone):
        await until(lambda: phone.clock_synced)
        estimate = client.clock_estimate
        assert estimate is not None
        true_offset = -phone.config.phone_clock_offset_us  # common = phone + offset
        assert abs(estimate.offset_us - true_offset) <= estimate.rtt_us / 2 + 1
        assert phone.clock_offset_us == estimate.offset_us


async def test_phone_processing_time_is_not_counted_in_the_round_trip() -> None:
    async with linked(SimConfig(ping_delay_s=0.01)) as (client, _phone):
        estimate = client.clock_estimate
        assert estimate is not None
        assert estimate.rtt_us < 8_000


async def test_heartbeat_arrives_after_clock_sync() -> None:
    async with linked() as (client, _phone):
        heartbeat = await client.wait_for("heartbeat")
        assert heartbeat.body["clock_synced"] is True
        assert heartbeat.t is not None
        assert client.last_heartbeat is not None


async def test_no_hello_fails_the_handshake() -> None:
    async with PhoneSimulator(SimConfig(send_hello=False)) as phone:
        client = HeadClient(phone.url, fast(hello_timeout_s=0.3))
        with pytest.raises(HandshakeError):
            await client.connect()


async def test_unanswered_pings_fail_the_handshake() -> None:
    async with PhoneSimulator(SimConfig(answer_pings=False)) as phone:
        client = HeadClient(phone.url, fast(pong_timeout_s=0.2))
        with pytest.raises(HandshakeError):
            await client.connect()


async def test_no_common_protocol_version_closes_with_4003() -> None:
    async with PhoneSimulator(SimConfig(proto=(2,))) as phone:
        client = HeadClient(phone.url, fast())
        with pytest.raises(HandshakeError):
            await client.connect()
        await until(lambda: "disconnected" in phone.events)
        assert "bridge_error:1001" in phone.events
        assert phone.close_codes[-1] == Err.CLOSE_NO_COMMON_VERSION


async def test_wrong_path_is_refused() -> None:
    async with PhoneSimulator() as phone:
        client = HeadClient(f"ws://{phone.config.host}:{phone.port}/other", fast())
        with pytest.raises(HandshakeError):
            await client.connect()


async def test_second_bridge_is_closed_with_4001() -> None:
    async with linked() as (client, phone):
        second = HeadClient(phone.url, fast())
        with pytest.raises(HandshakeError):
            await second.connect()
        assert second.close_code == Err.CLOSE_BUSY
        await client.set_expression("wink")
        await until(lambda: phone.expression == "wink")


async def test_mouth_phone_advertises_only_its_display() -> None:
    async with linked(SimConfig(role="mouth")) as (client, _phone):
        assert client.role == "mouth"
        assert client.hello is not None
        assert client.hello.body["capabilities"] == ["display.mouth"]
        assert client.hello.body["model"] == "iPhone 6s"
        reply = await client.video_config("snapshot")
        assert reply.body == {"ok": False, "code": Err.CAPABILITY_MISSING}


# ------------------------------------------------------------------- commands


async def test_face_commands_reach_the_phone() -> None:
    async with linked() as (client, phone):
        await client.set_expression("happy", transition_ms=200)
        await client.set_gaze(10, -5, converge_m=1.5)
        await client.blink(duration_ms=120)
        await client.sound_play("chime_01", gain=0.5)
        await client.mouth_track(7, client.clock.now_ms(), [0, 0.5, 1, 0.2], step_ms=40)
        await until(
            lambda: phone.expression == "happy"
            and phone.gaze == (10, -5)
            and phone.blinks == 1
            and phone.sounds == ["chime_01"]
            and len(phone.mouth_tracks) == 1
        )


async def test_timed_command_in_range_is_accepted_and_too_far_is_refused_locally() -> None:
    async with linked() as (client, phone):
        now = client.clock.now_ms()
        await client.set_expression("sad", at=now + 100)
        await until(lambda: phone.expression == "sad")
        with pytest.raises(ValueError):
            await client.set_expression("happy", at=now + 20_000)


async def test_phone_rejects_a_timed_command_more_than_10_s_ahead() -> None:
    async with linked() as (client, phone):
        body = {"name": "happy", "at": client.clock.now_ms() + 20_000}
        await client._send("expression.set", body)  # bypasses the local check on purpose
        error = await client.wait_for("error")
        assert error.body["code"] == Err.INVALID_FIELD
        assert phone.expression != "happy"


async def test_unknown_sound_is_reported_with_2003() -> None:
    async with linked() as (client, _phone):
        await client.sound_play("no_such_sound")
        error = await client.wait_for("error")
        assert error.body["code"] == Err.UNKNOWN_SOUND


async def test_video_snapshot_frames_are_delivered_only_after_configuration() -> None:
    async with linked() as (client, phone):
        reply = await client.video_config("snapshot", snapshot_fps=1, jpeg_quality=0.6)
        assert reply.body["ok"] is True
        await phone.send_jpeg(b"\xff\xd8\xff\xd9")
        frame = await client.next_frame()
        assert frame.kind is BinaryKind.JPEG and frame.payload == b"\xff\xd8\xff\xd9"
        await client.video_config("off")
        await phone.send_jpeg(b"\xff\xd8\xff\xd9", seq=1)
        await until(lambda: client.discarded_frames == 1)


# ------------------------------------------------------------- phone to bridge


async def test_faces_and_logs_are_received() -> None:
    async with linked() as (client, phone):
        face = {"track_id": 1, "box": {"x": 0.4, "y": 0.3, "w": 0.2, "h": 0.25}, "yaw_deg": None}
        await phone.send_faces([face])
        faces = await client.wait_for("faces")
        assert faces.body["faces"][0]["track_id"] == 1

        await phone.send_log("warn", "thermal", "state fair")
        log = await client.wait_for("log")
        assert log.body["message"] == "state fair"

        await phone.send_log("debug", "audio", "frame")
        dump = await client.log_request(max_lines=10, min_level="warn")
        assert dump.type == "log.dump"
        assert [line["message"] for line in dump.body["lines"]] == ["state fair"]


# ---------------------------------------------------------------------- audio


async def test_microphone_frames_flow_between_open_and_close() -> None:
    async with linked() as (client, phone):
        opened = await client.mic_open(3, max_ms=5000)
        assert opened.body == {"ok": True}
        frames = [await client.next_frame() for _ in range(3)]
        assert [frame.seq for frame in frames] == [0, 1, 2]
        assert all(f.kind is BinaryKind.MIC_PCM and f.stream == 3 for f in frames)
        assert all(len(f.payload) == 640 for f in frames)
        assert frames[0].t_us > 0

        second = await client.mic_open(4, max_ms=5000)
        assert second.body == {"ok": False, "code": Err.MIC_ALREADY_OPEN}

        closed = await client.mic_close(3)
        assert closed.body == {"ok": True}
        event = await client.wait_for("mic.closed")
        assert event.body == {"session": 3, "reason": "requested"}

        unknown = await client.mic_close(3)
        assert unknown.body == {"ok": False, "code": Err.NO_SUCH_SESSION}
        assert phone.mic_session is None


async def test_phone_closes_the_microphone_at_its_own_limit() -> None:
    async with linked(bridge=fast(mic_max_ms=1000)) as (client, _phone):
        await client.mic_open(5, max_ms=30_000)
        event = await client.wait_for("mic.closed", timeout=3)
        assert event.body == {"session": 5, "reason": "timeout"}


async def test_tts_utterance_is_played_and_reported_twice() -> None:
    async with linked() as (client, phone):
        await client.tts_begin(7, 16000)
        for _ in range(3):
            await client.tts_audio(bytes(640))
        await client.tts_end()
        started = await client.wait_for("tts.playout")
        ended = await client.wait_for("tts.playout")
        assert started.body["ended_at"] is None and started.body["cancelled"] is False
        assert ended.body["ended_at"] is not None and ended.body["utterance"] == 7
        assert (phone.tts_frames, phone.tts_bytes) == (3, 1920)
        with pytest.raises(RuntimeError):
            await client.tts_audio(bytes(640))


async def test_tts_cancel_is_acknowledged_and_reported() -> None:
    async with linked() as (client, _phone):
        await client.tts_begin(8, 16000)
        await client.tts_audio(bytes(640))
        reply = await client.tts_cancel(8)
        assert reply.body == {"ok": True}
        playout = await client.wait_for("tts.playout")
        assert playout.body["cancelled"] is True


async def test_audio_outside_its_window_is_reported_with_2004() -> None:
    async with linked() as (client, _phone):
        stray = BinaryFrame(BinaryKind.TTS_PCM, 99, 0, 0, bytes(640))
        await client._ws.send(encode_binary(stray))
        error = await client.wait_for("error")
        assert error.body["code"] == Err.BINARY_OUTSIDE_WINDOW


# ----------------------------------------------------------------- safe state


async def test_safe_state_command_closes_the_microphone_and_ends_with_the_next_command() -> None:
    async with linked() as (client, phone):
        await client.mic_open(6, max_ms=5000)
        reply = await client.safe_state("test")
        assert reply.body == {"ok": True}
        assert phone.safe_cause == "bridge:test"
        assert phone.expression == "neutral"
        event = await client.wait_for("mic.closed", predicate=lambda m: m.body["session"] == 6)
        assert event.body["reason"] == "safe_state"

        await client.set_expression("happy")
        await until(lambda: phone.safe_cause is None and phone.expression == "happy")
        assert "leave_safe" in phone.events


async def test_phone_enters_the_safe_state_when_the_bridge_goes_silent() -> None:
    quiet = fast(link_timeout_ms=1000, heartbeat_ms=500, keepalive_idle_s=60.0, clock_period_s=60.0)
    async with linked(bridge=quiet) as (client, phone):
        await until(lambda: phone.safe_cause == "link_timeout", timeout=4)
        assert phone.expression == "sleepy"
        await client.blink()
        await until(lambda: phone.safe_cause is None)


async def test_bridge_marks_the_head_degraded_when_heartbeats_stop() -> None:
    async with linked(SimConfig(send_heartbeats=False), fast(link_timeout_ms=1000)) as (client, phone):
        await asyncio.wait_for(client.wait_closed(), timeout=4)
        assert client.degraded is True
        await until(lambda: "disconnected" in phone.events)
        assert phone.close_codes[-1] == Err.CLOSE_HEARTBEAT_TIMEOUT


# ------------------------------------------------------- malformed phone traffic

BAD_FROM_PHONE = [
    ("not json at all", Err.MALFORMED),
    (json.dumps({"v": 2, "type": "heartbeat", "seq": 1, "t": None, "body": {}}), Err.UNSUPPORTED_VERSION),
    (json.dumps({"v": 1, "type": "nope", "seq": 1, "t": None, "body": {}}), Err.UNKNOWN_TYPE),
    (json.dumps({"v": 1, "type": "expression.set", "seq": 1, "t": None, "body": {"name": "happy"}}), Err.UNKNOWN_TYPE),
    (
        json.dumps(
            {
                "v": 1, "type": "heartbeat", "seq": 1, "t": None,
                "body": {
                    "battery_level": 0.5, "battery_state": "full", "thermal": "hot", "fps": 0,
                    "mic_open": False, "clock_synced": True, "video": "off",
                },
            }
        ),
        Err.INVALID_FIELD,
    ),
]


@pytest.mark.parametrize("raw,code", BAD_FROM_PHONE)
async def test_malformed_phone_message_is_answered_with_an_error_and_the_link_survives(raw, code) -> None:
    async with linked() as (client, phone):
        await phone.send_raw(raw)
        await until(lambda: f"bridge_error:{code}" in phone.events)
        await client.set_expression("happy")
        await until(lambda: phone.expression == "happy")


# ------------------------------------------------------------------ reconnection


async def test_run_forever_reconnects_after_the_phone_drops_the_link() -> None:
    async with PhoneSimulator() as phone:
        connected: list[HeadClient] = []
        sleeps: list[float] = []
        stop = asyncio.Event()

        async def url_source() -> str:
            return phone.url

        async def on_connected(client: HeadClient) -> None:
            connected.append(client)

        async def fake_sleep(delay: float) -> None:
            sleeps.append(delay)
            await asyncio.sleep(0.02)

        task = asyncio.create_task(
            run_forever(url_source, on_connected, config=fast(), stop=stop, sleep=fake_sleep)
        )
        await until(lambda: len(connected) == 1, timeout=5)
        await phone.close_connection(1012)
        await until(lambda: len(connected) == 2, timeout=8)
        assert sleeps and sleeps[0] == 0.5
        stop.set()
        await asyncio.wait_for(task, timeout=5)
