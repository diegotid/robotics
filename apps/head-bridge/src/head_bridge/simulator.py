"""A fake phone: the app side of head protocol v1, for testing the bridge without an iPhone.

``PhoneSimulator`` is a WebSocket server on path ``/head`` that behaves like the app:

- sends ``hello`` and answers pings with the phone clock (shifted by a known offset, so the
  clock estimate can be checked);
- starts the heartbeat after the first ``clock.set``;
- keeps the state that the real app would show (expression, gaze, safe state, microphone,
  utterance, video mode) so tests can assert on it;
- enforces the rules of the specification that a bridge could break: one microphone session,
  ``at`` windows, unknown sounds, binary frames outside their window, a second connection
  (closed with 4001) and the link timeout (safe state on its own);
- sends only synthetic data.

It is a test double, not the app: it renders nothing and plays no sound.
"""

from __future__ import annotations

import asyncio
import math
import socket
import struct
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from .protocol import (
    MAX_FUTURE_MS,
    MAX_PAST_MS,
    BinaryFrame,
    BinaryKind,
    Err,
    Message,
    ProtocolError,
    SequenceCounter,
    bridge_types,
    decode_binary,
    decode_text,
    encode,
    encode_binary,
)

_ROLE_CAPABILITIES = {
    "eyes": [
        "camera.front",
        "faces.isp",
        "faces.vision",
        "mic",
        "speaker",
        "video.snapshot",
        "display.eyes",
    ],
    "mouth": ["display.mouth"],
}
_ROLE_MODEL = {"eyes": "iPhone 7", "mouth": "iPhone 6s"}
_LEVELS = {"debug": 0, "info": 1, "warn": 2, "error": 3}
# Commands that end the safe state (decision D4).
_COMMANDS = frozenset(
    {
        "expression.set",
        "gaze.set",
        "blink",
        "mouth.track",
        "mic.open",
        "sound.play",
        "tts.begin",
        "video.config",
    }
)


@dataclass
class SimConfig:
    role: str = "eyes"
    app_version: str = "0.0.0-sim"
    ios_version: str = "15.8.8"
    profile_expires: str | None = "2027-11-30"
    proto: tuple[int, ...] = (1,)
    capabilities: list[str] | None = None
    # Phone clock = bridge clock + this. The bridge must estimate the opposite sign.
    phone_clock_offset_us: int = 7_000_000_000
    send_hello: bool = True
    answer_pings: bool = True
    send_heartbeats: bool = True
    enforce_link_timeout: bool = True
    ping_delay_s: float = 0.0
    known_sounds: frozenset[str] = frozenset({"chime_01", "boing"})
    mic_frame_interval_s: float = 0.02
    host: str = "localhost"
    port: int = 0


class PhoneSimulator:
    """Use as ``async with PhoneSimulator(config) as phone:`` and connect to ``phone.url``."""

    def __init__(self, config: SimConfig | None = None) -> None:
        self.config = config or SimConfig()
        self.port = 0
        self._server: Any = None
        self._ws: Any = None
        self._tasks: list[asyncio.Task[None]] = []
        self._hb_task: asyncio.Task[None] | None = None
        self._mic_task: asyncio.Task[None] | None = None
        self._seq = SequenceCounter()
        self._log_ring: deque[dict[str, Any]] = deque(maxlen=1000)
        self._timed_out = False
        self._last_rx = 0.0

        # What tests inspect.
        self.received: list[Message] = []
        self.events: list[str] = []
        self.close_codes: list[int | None] = []  # close code of each ended connection
        self.connections = 0
        self.helloed = False
        self.params: dict[str, Any] = {}
        self.clock_synced = False
        self.clock_offset_us = 0
        self.expression = "neutral"
        self.gaze: tuple[float, float] | None = None
        self.blinks = 0
        self.sounds: list[str] = []
        self.mouth_tracks: list[dict[str, Any]] = []
        self.video_mode = "off"
        # Camera on for face detection only (video.config faces): no image leaves the phone.
        self.faces_enabled = False
        self.safe_cause: str | None = None
        self.mic_session: int | None = None
        self.tts_utterance: int | None = None
        self.tts_frames = 0
        self.tts_bytes = 0
        self._tts_started_ms: int | None = None

    # -------------------------------------------------------------- lifecycle

    @property
    def url(self) -> str:
        return f"ws://{self.config.host}:{self.port}/head"

    async def start(self) -> None:
        self._server = await serve(
            self._handler,
            self.config.host,
            self.config.port,
            process_request=self._process_request,
            max_size=1024 * 1024,
            ping_interval=None,
            family=socket.AF_INET,
        )
        self.port = self._server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

    async def __aenter__(self) -> PhoneSimulator:
        await self.start()
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.stop()

    def _process_request(self, connection: Any, request: Any) -> Any:
        if request.path != "/head":
            return connection.respond(HTTPStatus.NOT_FOUND, "Not Found\n")
        return None

    # ----------------------------------------------------------------- clocks

    def phone_us(self) -> int:
        return time.monotonic_ns() // 1000 + self.config.phone_clock_offset_us

    def common_ms(self) -> int | None:
        """The phone's idea of the common clock, or None before the first ``clock.set``."""
        if not self.clock_synced:
            return None
        return max(0, (self.phone_us() + self.clock_offset_us) // 1000)

    # ---------------------------------------------------------------- sending

    async def _send(self, type_: str, body: dict[str, Any], re: int | None = None) -> None:
        message = Message(type=type_, seq=self._seq.next(), t=self.common_ms(), body=body, re=re)
        try:
            await self._ws.send(encode(message))
        except ConnectionClosed:
            pass

    async def _send_error(self, code: int, text: str, re: int | None = None) -> None:
        await self._send("error", {"code": code, "message": text[:256]}, re=re)

    async def _ack(self, re: int, ok: bool = True, code: int | None = None) -> None:
        body: dict[str, Any] = {"ok": ok}
        if not ok and code is not None:
            body["code"] = code
        await self._send("ack", body, re=re)

    # Controls for tests ------------------------------------------------------

    async def send_faces(self, faces: list[dict[str, Any]], t_capture: int | None = None) -> None:
        capture = t_capture if t_capture is not None else (self.common_ms() or 0)
        await self._send(
            "faces", {"t_capture": capture, "frame": {"w": 640, "h": 480}, "faces": faces}
        )

    async def send_log(self, level: str, subsystem: str, message: str) -> None:
        self._log_ring.append({"t": self.common_ms(), "level": level, "subsystem": subsystem, "message": message})
        await self._send("log", {"level": level, "subsystem": subsystem, "message": message})

    async def send_raw(self, text: str) -> None:
        await self._ws.send(text)

    async def send_binary(self, data: bytes) -> None:
        await self._ws.send(data)

    async def send_jpeg(self, payload: bytes, seq: int = 0) -> None:
        frame = BinaryFrame(BinaryKind.JPEG, 0, seq, self._common_us(), payload)
        await self._ws.send(encode_binary(frame))

    async def close_connection(self, code: int = 1000) -> None:
        await self._ws.close(code)

    async def wait_until(self, predicate: Callable[[], bool], timeout: float = 2.0) -> None:
        """Poll until ``predicate()`` is true. Raises ``asyncio.TimeoutError`` otherwise."""

        async def poll() -> None:
            while not predicate():
                await asyncio.sleep(0.01)

        await asyncio.wait_for(poll(), timeout)

    def _common_us(self) -> int:
        if self.clock_synced:
            return max(0, self.phone_us() + self.clock_offset_us)
        return self.phone_us()

    # --------------------------------------------------------------- handler

    def _reset_session(self) -> None:
        self.helloed = False
        self.params = {}
        self.clock_synced = False
        self.clock_offset_us = 0
        self.safe_cause = None
        self.mic_session = None
        self.tts_utterance = None
        self.video_mode = "off"
        self.faces_enabled = False
        self._timed_out = False
        self._seq = SequenceCounter()

    async def _handler(self, ws: Any) -> None:
        if self._ws is not None:
            await ws.close(Err.CLOSE_BUSY, "busy")
            self.events.append("busy:rejected second connection")
            return
        self._ws = ws
        self.connections += 1
        self._reset_session()
        self._last_rx = asyncio.get_running_loop().time()
        self._tasks = [asyncio.create_task(self._liveness())]
        try:
            if self.config.send_hello:
                await self._send_hello()
            async for raw in ws:
                await self._on_raw(raw)
        except ConnectionClosed:
            pass
        finally:
            for task in [*self._tasks, self._hb_task, self._mic_task]:
                if task is not None:
                    task.cancel()
            await asyncio.gather(
                *[t for t in [*self._tasks, self._hb_task, self._mic_task] if t is not None],
                return_exceptions=True,
            )
            self._tasks = []
            self._hb_task = None
            self._mic_task = None
            self._ws = None
            self.close_codes.append(ws.close_code)
            self.events.append("disconnected")

    async def _send_hello(self) -> None:
        cfg = self.config
        await self._send(
            "hello",
            {
                "role": cfg.role,
                "proto": list(cfg.proto),
                "app_version": cfg.app_version,
                "ios_version": cfg.ios_version,
                "model": _ROLE_MODEL.get(cfg.role, "iPhone"),
                "capabilities": cfg.capabilities
                if cfg.capabilities is not None
                else list(_ROLE_CAPABILITIES[cfg.role]),
                "profile_expires": cfg.profile_expires,
            },
        )

    async def _liveness(self) -> None:
        """Safe state on its own when the bridge is silent for ``link_timeout_ms``."""
        loop = asyncio.get_running_loop()
        while True:
            await asyncio.sleep(0.05)
            if not self.config.enforce_link_timeout or self._timed_out:
                continue
            timeout_s = self.params.get("link_timeout_ms", 3000) / 1000
            if loop.time() - self._last_rx >= timeout_s:
                self._timed_out = True
                await self._enter_safe("link_timeout")

    # --------------------------------------------------------------- receiving

    async def _on_raw(self, raw: str | bytes) -> None:
        self._last_rx = asyncio.get_running_loop().time()
        self._timed_out = False
        if isinstance(raw, bytes):
            await self._on_binary(raw)
            return
        try:
            message = decode_text(raw)
        except ProtocolError as error:
            await self._send_error(error.code, error.message)
            return
        if message.type not in bridge_types():
            await self._send_error(Err.UNKNOWN_TYPE, f"{message.type} is not sent by the bridge", message.seq)
            return
        self.received.append(message)
        await self._dispatch(message)

    async def _on_binary(self, data: bytes) -> None:
        try:
            frame = decode_binary(data)
        except ProtocolError as error:
            await self._send_error(error.code, error.message)
            return
        if frame.kind is BinaryKind.TTS_PCM and frame.stream == self.tts_utterance:
            self.tts_frames += 1
            self.tts_bytes += len(frame.payload)
            if self._tts_started_ms is None:
                self._tts_started_ms = self.common_ms() or 0
        else:
            await self._send_error(Err.BINARY_OUTSIDE_WINDOW, "binary frame outside its window")

    def _timing_ok(self, at: int | None) -> bool | None:
        """True to run now, False to drop silently, None when rejected (error already due)."""
        now = self.common_ms()
        if at is None or now is None:
            return True
        if at > now + MAX_FUTURE_MS:
            return None
        if at < now - MAX_PAST_MS:
            return False
        return True

    async def _dispatch(self, message: Message) -> None:
        kind = message.type
        body = message.body
        if kind == "hello.ack":
            self.params = body
            self.helloed = True
            return
        if kind == "error":
            self.events.append(f"bridge_error:{body['code']}")
            return
        if not self.helloed:
            return
        if kind == "clock.ping":
            await self._on_ping(message)
        elif kind == "clock.set":
            self._on_clock_set(message)
        elif kind == "safe_state":
            await self._enter_safe(f"bridge:{body['reason']}")
            await self._ack(message.seq)
        elif kind in _COMMANDS:
            await self._on_command(message)
        elif kind == "mic.close":
            await self._on_mic_close(message)
        elif kind == "tts.end":
            await self._on_tts_end(message)
        elif kind == "tts.cancel":
            await self._on_tts_cancel(message)
        elif kind == "log.request":
            await self._on_log_request(message)

    async def _on_ping(self, message: Message) -> None:
        t1_us = self.phone_us()
        if self.config.ping_delay_s:
            await asyncio.sleep(self.config.ping_delay_s)
        if not self.config.answer_pings:
            return
        await self._send(
            "clock.pong",
            {"t0": message.body["t0"], "t1_us": t1_us, "t2_us": self.phone_us()},
            re=message.seq,
        )

    def _on_clock_set(self, message: Message) -> None:
        self.clock_offset_us = message.body["offset_us"]
        first = not self.clock_synced
        self.clock_synced = True
        if first:
            self._hb_task = asyncio.create_task(self._heartbeat())

    async def _heartbeat(self) -> None:
        period_s = self.params.get("heartbeat_ms", 1000) / 1000
        while True:
            if self.config.send_heartbeats:
                await self._send(
                    "heartbeat",
                    {
                        "battery_level": 0.8,
                        "battery_state": "charging",
                        "thermal": "nominal",
                        "fps": 15 if self.camera_on else 0,
                        "mic_open": self.mic_session is not None,
                        "clock_synced": True,
                        "video": self.video_mode,
                    },
                )
            await asyncio.sleep(period_s)

    # ---------------------------------------------------------------- commands

    async def _on_command(self, message: Message) -> None:
        kind = message.type
        body = message.body
        at = body.get("start_at") if kind == "mouth.track" else body.get("at")
        timing = self._timing_ok(at)
        if timing is None:
            await self._send_error(Err.INVALID_FIELD, "at is more than 10 s in the future", message.seq)
            return
        if timing is False:
            self.events.append(f"dropped:{kind}")
            return
        if self.safe_cause is not None:
            self.safe_cause = None
            self.events.append("leave_safe")

        if kind == "expression.set":
            self.expression = body["name"]
        elif kind == "gaze.set":
            self.gaze = (body["yaw_deg"], body["pitch_deg"])
        elif kind == "blink":
            self.blinks += 1
        elif kind == "mouth.track":
            self.mouth_tracks.append(body)
        elif kind == "sound.play":
            if body["id"] in self.config.known_sounds:
                self.sounds.append(body["id"])
            else:
                await self._send_error(Err.UNKNOWN_SOUND, f"unknown sound {body['id']}", message.seq)
        elif kind == "video.config":
            await self._on_video_config(message)
        elif kind == "tts.begin":
            self.tts_utterance = body["utterance"]
            self.tts_frames = 0
            self.tts_bytes = 0
            self._tts_started_ms = None
        elif kind == "mic.open":
            await self._on_mic_open(message)

    @property
    def camera_on(self) -> bool:
        """True while the camera runs, for images or for face detection only."""
        return self.config.role == "eyes" and (self.faces_enabled or self.video_mode != "off")

    async def _on_video_config(self, message: Message) -> None:
        mode = message.body["mode"]
        faces = bool(message.body.get("faces", False))
        capabilities = (
            self.config.capabilities
            if self.config.capabilities is not None
            else _ROLE_CAPABILITIES[self.config.role]
        )
        needed = {"snapshot": "video.snapshot", "webrtc": "video.webrtc"}.get(mode)
        if needed is not None and needed not in capabilities:
            await self._ack(message.seq, ok=False, code=Err.CAPABILITY_MISSING)
            return
        # Face detection needs the camera and a detector.
        detector = {"faces.isp", "faces.vision"} & set(capabilities)
        if faces and ("camera.front" not in capabilities or not detector):
            await self._ack(message.seq, ok=False, code=Err.CAPABILITY_MISSING)
            return
        self.video_mode = mode
        self.faces_enabled = faces
        await self._ack(message.seq)

    # Microphone ----------------------------------------------------------------

    async def _on_mic_open(self, message: Message) -> None:
        if self.mic_session is not None:
            await self._ack(message.seq, ok=False, code=Err.MIC_ALREADY_OPEN)
            return
        session = message.body["session"]
        max_ms = min(message.body["max_ms"], self.params.get("mic_max_ms", 15000))
        self.mic_session = session
        await self._ack(message.seq)
        self._mic_task = asyncio.create_task(self._mic_stream(session, max_ms))

    async def _mic_stream(self, session: int, max_ms: int) -> None:
        # One 20 ms frame of a quiet 440 Hz tone: 320 samples of 16-bit PCM at 16 kHz.
        samples = [int(2000 * math.sin(2 * math.pi * 440 * n / 16000)) for n in range(320)]
        payload = struct.pack("<320h", *samples)
        loop = asyncio.get_running_loop()
        started = loop.time()
        seq = 0
        try:
            while (loop.time() - started) * 1000 < max_ms and self.mic_session == session:
                frame = BinaryFrame(BinaryKind.MIC_PCM, session, seq, self._common_us(), payload)
                await self._ws.send(encode_binary(frame))
                seq += 1
                await asyncio.sleep(self.config.mic_frame_interval_s)
            if self.mic_session == session:
                self.mic_session = None
                await self._send("mic.closed", {"session": session, "reason": "timeout"})
        except ConnectionClosed:
            pass

    async def _on_mic_close(self, message: Message) -> None:
        session = message.body["session"]
        if self.mic_session != session:
            await self._ack(message.seq, ok=False, code=Err.NO_SUCH_SESSION)
            return
        self.mic_session = None
        if self._mic_task is not None:
            self._mic_task.cancel()
        await self._ack(message.seq)
        await self._send("mic.closed", {"session": session, "reason": "requested"})

    # Utterances ----------------------------------------------------------------

    async def _on_tts_end(self, message: Message) -> None:
        utterance = message.body["utterance"]
        if self.tts_utterance != utterance:
            await self._send_error(Err.NO_SUCH_SESSION, "no such utterance", message.seq)
            return
        started = self._tts_started_ms if self._tts_started_ms is not None else (self.common_ms() or 0)
        ended = max(started, self.common_ms() or 0)
        await self._send(
            "tts.playout",
            {"utterance": utterance, "started_at": started, "ended_at": None, "underruns": 0, "cancelled": False},
        )
        await self._send(
            "tts.playout",
            {"utterance": utterance, "started_at": started, "ended_at": ended, "underruns": 0, "cancelled": False},
        )
        self.tts_utterance = None

    async def _on_tts_cancel(self, message: Message) -> None:
        utterance = message.body["utterance"]
        if self.tts_utterance != utterance:
            await self._ack(message.seq, ok=False, code=Err.NO_SUCH_SESSION)
            return
        now = self.common_ms() or 0
        started = self._tts_started_ms if self._tts_started_ms is not None else now
        self.tts_utterance = None
        await self._ack(message.seq)
        await self._send(
            "tts.playout",
            {"utterance": utterance, "started_at": started, "ended_at": max(started, now), "underruns": 0, "cancelled": True},
        )

    # Logs ------------------------------------------------------------------------

    async def _on_log_request(self, message: Message) -> None:
        max_lines = message.body.get("max_lines", 200)
        minimum = _LEVELS[message.body.get("min_level", "info")]
        lines = [line for line in self._log_ring if _LEVELS[line["level"]] >= minimum]
        dropped = max(0, len(lines) - max_lines)
        await self._send("log.dump", {"lines": lines[len(lines) - min(len(lines), max_lines):], "dropped": dropped}, re=message.seq)

    # Safe state --------------------------------------------------------------------

    async def _enter_safe(self, cause: str) -> None:
        """Microphone closed, utterance cancelled, video off, neutral or sleepy expression."""
        self.safe_cause = cause
        self.events.append(f"safe_state:{cause}")
        self.expression = "sleepy" if cause == "link_timeout" else "neutral"
        self.video_mode = "off"
        self.faces_enabled = False
        self.tts_utterance = None
        if self.mic_session is not None:
            session, self.mic_session = self.mic_session, None
            if self._mic_task is not None and self._mic_task is not asyncio.current_task():
                self._mic_task.cancel()
            reason = "link_lost" if cause == "link_timeout" else "safe_state"
            await self._send("mic.closed", {"session": session, "reason": reason})
