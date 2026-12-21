"""``HeadClient``: the bridge side of one phone link.

Handshake and sequences follow head-protocol.md, section 6:

1. connect to ``/head``;
2. wait for ``hello`` and answer ``hello.ack``;
3. five ``clock.ping`` 200 ms apart, then ``clock.set`` with the lowest round-trip estimate;
4. normal operation: commands out; ``heartbeat``, ``faces``, ``log``, ``tts.playout``,
   ``mic.closed`` and binary frames in; a ping every 10 s, and after 1 s of silence as keepalive;
5. no ``heartbeat`` for ``link_timeout_ms``: mark the head degraded and close with 4002.

Interpretation decisions: ``apps/head/conformance/README.md``.
"""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from typing import Any

from websockets.asyncio.client import connect as ws_connect
from websockets.exceptions import ConnectionClosed, WebSocketException

from .clock import ClockEstimate, ClockEstimator, MonotonicClock
from .protocol import (
    BinaryFrame,
    BinaryKind,
    Err,
    Message,
    ProtocolError,
    SequenceCounter,
    app_types,
    check_timed_command,
    decode_binary,
    decode_text,
    encode,
    encode_binary,
    validate_payload,
)

logger = logging.getLogger("head_bridge")

# Most messages kept for `wait_for` (about 2 minutes of faces at 15 Hz).
INBOX_LIMIT = 2000

# Reconnection delays after a failure (head-protocol.md, section 6); the last one repeats.
BACKOFF_SECONDS = (0.5, 1.0, 2.0, 5.0)


class HandshakeError(Exception):
    """The link closed or misbehaved before normal operation started."""


@dataclass
class BridgeConfig:
    """Parameters sent in ``hello.ack`` and bridge-side timing."""

    mic_max_ms: int = 15_000
    heartbeat_ms: int = 1_000
    link_timeout_ms: int = 3_000
    supported_protocols: tuple[int, ...] = (1,)
    # Bridge-side timing that the specification does not fix (decision D11).
    connect_timeout_s: float = 5.0
    hello_timeout_s: float = 5.0
    pong_timeout_s: float = 2.0
    # Specified: 5 pings 200 ms apart, one every 10 s, keepalive after 1 s of silence.
    clock_burst: int = 5
    clock_burst_interval_s: float = 0.2
    clock_period_s: float = 10.0
    keepalive_idle_s: float = 1.0
    # websockets limit. Larger than the protocol limits so that oversized frames are seen and
    # reported with error 1005 instead of closing the socket with 1009.
    max_message_bytes: int = 1024 * 1024


def backoff_delays() -> Iterator[float]:
    """Endless iterator of reconnection delays: 0.5, 1, 2, 5, 5, 5... seconds."""
    yield from BACKOFF_SECONDS
    while True:
        yield BACKOFF_SECONDS[-1]


class HeadClient:
    """One WebSocket link to one phone. Create, ``await connect()``, use, ``await close()``.

    ``on_hello`` runs synchronously on receipt before handshake clock synchronization.
    ``retain_frames=False`` delivers accepted media only to ``on_frame``; ``next_frame``
    is then unused. Defaults preserve the queue-based interface for existing callers.
    """

    def __init__(
        self,
        url: str,
        config: BridgeConfig | None = None,
        *,
        clock: MonotonicClock | None = None,
        on_message: Callable[[Message], None] | None = None,
        on_frame: Callable[[BinaryFrame], None] | None = None,
        on_hello: Callable[[Message], None] | None = None,
        retain_frames: bool = True,
    ) -> None:
        self.url = url
        self.config = config or BridgeConfig()
        self.clock = clock or MonotonicClock()
        self._on_message = on_message
        self._on_frame = on_frame
        self._on_hello = on_hello
        self._retain_frames = retain_frames

        self.hello: Message | None = None
        self.role: str | None = None
        self.proto: int | None = None
        self.last_heartbeat: Message | None = None
        self.degraded = False
        self.close_code: int | None = None
        self.discarded_frames = 0

        self._ws: Any = None
        self._seq = SequenceCounter()
        self._tasks: list[asyncio.Task[None]] = []
        self._hello_future: asyncio.Future[Message] | None = None
        self._pending: dict[int, asyncio.Future[Message]] = {}
        self._pings: dict[int, tuple[int, bool]] = {}  # seq -> (t0_us, send clock.set after)
        self._estimator = ClockEstimator()
        self._clock_estimate: ClockEstimate | None = None
        self._last_sent_us = 0
        self._last_heartbeat_us = 0
        # Bounded: `faces` arrive at up to 15 Hz and a caller that only uses `on_message` never
        # drains the inbox. The oldest messages are dropped first.
        self._inbox: deque[Message] = deque(maxlen=INBOX_LIMIT)
        self._inbox_cond = asyncio.Condition()
        self._frames: asyncio.Queue[BinaryFrame] = asyncio.Queue()
        self._closed = asyncio.Event()
        self._mic_sessions: set[int] = set()
        self._tts_utterance: int | None = None
        self._tts_sample_rate: int | None = None
        self._tts_seq = 0
        self._snapshots_enabled = False

    # ------------------------------------------------------------------ state

    @property
    def clock_estimate(self) -> ClockEstimate | None:
        """The estimate sent in the last ``clock.set``."""
        return self._clock_estimate

    @property
    def is_closed(self) -> bool:
        return self._closed.is_set()

    async def wait_closed(self) -> None:
        await self._closed.wait()

    # ------------------------------------------------------------- connection

    async def connect(self) -> Message:
        """Open the link and complete the handshake and the first clock sync.

        Returns the phone's ``hello``. Raises ``HandshakeError`` (also on timeout) and closes the
        link when anything fails.
        """
        loop = asyncio.get_running_loop()
        self._hello_future = loop.create_future()
        try:
            self._ws = await ws_connect(
                self.url,
                max_size=self.config.max_message_bytes,
                ping_interval=None,
                open_timeout=self.config.connect_timeout_s,
            )
        except (OSError, asyncio.TimeoutError, WebSocketException) as error:
            raise HandshakeError(f"cannot connect to {self.url}: {error}") from error
        self._tasks.append(asyncio.create_task(self._reader(), name="head-reader"))
        try:
            try:
                hello = await asyncio.wait_for(self._hello_future, self.config.hello_timeout_s)
            except asyncio.TimeoutError:
                raise HandshakeError("no hello from the phone") from None
            await self._answer_hello(hello)
            await self._initial_clock_sync()
        except BaseException:
            await self.close()
            raise
        self._tasks.append(asyncio.create_task(self._maintenance(), name="head-maintenance"))
        return hello

    async def close(self, code: int = Err.CLOSE_NORMAL_HANDOVER, reason: str = "bridge closing") -> None:
        await self._close_ws(code, reason)
        current = asyncio.current_task()
        tasks = [task for task in self._tasks if task is not current]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks = [task for task in self._tasks if task is current]

    async def _close_ws(self, code: int, reason: str) -> None:
        if self._ws is None:
            return
        try:
            await self._ws.close(code, reason)
        except Exception:  # noqa: BLE001 - closing must never raise
            pass

    # ---------------------------------------------------------------- sending

    async def _send_seq(self, seq: int, type_: str, body: dict[str, Any], re: int | None) -> None:
        message = Message(type=type_, seq=seq, t=self.clock.now_ms(), body=body, re=re)
        text = encode(message)  # validates against the schema
        await self._ws.send(text)
        self._last_sent_us = self.clock.now_us()

    async def _send(self, type_: str, body: dict[str, Any], re: int | None = None) -> int:
        seq = self._seq.next()
        await self._send_seq(seq, type_, body, re)
        return seq

    async def _send_error(self, code: int, message: str, re: int | None = None) -> None:
        try:
            await self._send("error", {"code": code, "message": message[:256]}, re=re)
        except ConnectionClosed:
            pass

    async def request(self, type_: str, body: dict[str, Any], *, timeout: float = 2.0) -> Message:
        """Send a command and wait for its reply: ``ack``, ``log.dump`` or an ``error``."""
        seq = self._seq.next()
        future: asyncio.Future[Message] = asyncio.get_running_loop().create_future()
        self._pending[seq] = future
        try:
            await self._send_seq(seq, type_, body, None)
            return await asyncio.wait_for(future, timeout)
        finally:
            self._pending.pop(seq, None)

    # --------------------------------------------------------------- handshake

    async def _answer_hello(self, hello: Message) -> None:
        offered = hello.body["proto"]
        common = sorted(set(offered) & set(self.config.supported_protocols))
        if not common:
            await self._send_error(Err.UNSUPPORTED_VERSION, "no common protocol version", re=hello.seq)
            await self._close_ws(Err.CLOSE_NO_COMMON_VERSION, "no common protocol version")
            raise HandshakeError("no common protocol version")
        self.hello = hello
        self.role = hello.body["role"]
        self.proto = common[-1]
        await self._send(
            "hello.ack",
            {
                "proto": self.proto,
                "role": self.role,
                "mic_max_ms": self.config.mic_max_ms,
                "heartbeat_ms": self.config.heartbeat_ms,
                "link_timeout_ms": self.config.link_timeout_ms,
            },
        )

    # -------------------------------------------------------------- clock sync

    async def _send_ping(self, *, set_after: bool) -> None:
        seq = self._seq.next()
        t0_us = self.clock.now_us()
        self._pings[seq] = (t0_us, set_after)
        await self._send_seq(seq, "clock.ping", {"t0": t0_us // 1000}, None)

    async def _send_clock_set(self, estimate: ClockEstimate) -> None:
        self._clock_estimate = estimate
        await self._send("clock.set", estimate.clock_set_body())

    async def _initial_clock_sync(self) -> None:
        cfg = self.config
        for index in range(cfg.clock_burst):
            await self._send_ping(set_after=False)
            if index < cfg.clock_burst - 1:
                await asyncio.sleep(cfg.clock_burst_interval_s)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + cfg.pong_timeout_s
        while self._pings and loop.time() < deadline:
            await asyncio.sleep(0.005)
        self._pings.clear()
        best = self._estimator.best
        if best is None:
            raise HandshakeError("clock sync failed: no valid pong")
        await self._send_clock_set(best)
        self._last_heartbeat_us = self.clock.now_us()

    async def _on_pong(self, message: Message) -> None:
        entry = self._pings.pop(message.re or 0, None)
        if entry is None:
            return
        t0_us, set_after = entry
        body = message.body
        if body["t0"] != t0_us // 1000:
            logger.warning("pong with a t0 that does not match its ping; discarded")
            return
        t3_us = self.clock.now_us()
        if not self._estimator.add(t0_us, body["t1_us"], body["t2_us"], t3_us):
            logger.warning("pong with inconsistent timestamps; discarded")
            return
        best = self._estimator.best
        if set_after and best is not None:
            await self._send_clock_set(best)

    async def _maintenance(self) -> None:
        """Periodic ping, keepalive ping and the heartbeat watchdog."""
        cfg = self.config
        period_us = int(cfg.clock_period_s * 1_000_000)
        idle_us = int(cfg.keepalive_idle_s * 1_000_000)
        timeout_us = self.config.link_timeout_ms * 1000
        last_periodic_us = self.clock.now_us()
        try:
            while not self._closed.is_set():
                await asyncio.sleep(0.05)
                now_us = self.clock.now_us()
                if now_us - self._last_heartbeat_us > timeout_us:
                    self.degraded = True
                    logger.warning("no heartbeat for %d ms: head degraded", cfg.link_timeout_ms)
                    await self._close_ws(Err.CLOSE_HEARTBEAT_TIMEOUT, "heartbeat timeout")
                    return
                if now_us - last_periodic_us >= period_us:
                    last_periodic_us = now_us
                    await self._send_ping(set_after=True)
                elif now_us - self._last_sent_us >= idle_us:
                    await self._send_ping(set_after=False)
        except ConnectionClosed:
            return

    # ---------------------------------------------------------------- receiving

    async def _reader(self) -> None:
        try:
            async for raw in self._ws:
                try:
                    if isinstance(raw, bytes):
                        await self._on_binary(raw)
                    else:
                        await self._on_text(raw)
                except ProtocolError as error:
                    await self._send_error(error.code, error.message)
                except ConnectionClosed:
                    raise
                except Exception:  # noqa: BLE001 - a bug must not kill the link silently
                    logger.exception("unexpected error while handling a message")
        except ConnectionClosed:
            pass
        finally:
            self.close_code = getattr(self._ws, "close_code", None)
            self._closed.set()
            error = HandshakeError(f"connection closed before hello (code {self.close_code})")
            if self._hello_future is not None and not self._hello_future.done():
                self._hello_future.set_exception(error)
            for future in self._pending.values():
                if not future.done():
                    future.set_exception(ConnectionError("connection closed"))
            async with self._inbox_cond:
                self._inbox_cond.notify_all()

    async def _on_text(self, raw: str) -> None:
        message = decode_text(raw)
        if message.type not in app_types():
            raise ProtocolError(Err.UNKNOWN_TYPE, f"{message.type} is not sent by the app")
        kind = message.type
        if kind == "hello":
            if self._hello_future is not None and not self._hello_future.done():
                self._hello_future.set_result(message)
                if self._on_hello is not None:
                    self._on_hello(message)
            else:
                raise ProtocolError(Err.UNKNOWN_TYPE, "hello received twice")
            return
        if self.hello is None:
            logger.debug("%s before hello ignored", kind)
            return
        if kind == "clock.pong":
            await self._on_pong(message)
            return
        if kind in ("ack", "log.dump"):
            future = self._pending.get(message.re or 0)
            if future is not None and not future.done():
                future.set_result(message)
            return
        if kind == "error":
            future = self._pending.get(message.re or 0)
            if future is not None and not future.done():
                future.set_result(message)
        elif kind == "heartbeat":
            self.last_heartbeat = message
            self._last_heartbeat_us = self.clock.now_us()
        elif kind == "mic.closed":
            self._mic_sessions.discard(message.body["session"])
        await self._publish(message)

    async def _publish(self, message: Message) -> None:
        self._inbox.append(message)
        if self._on_message is not None:
            self._on_message(message)
        async with self._inbox_cond:
            self._inbox_cond.notify_all()

    async def _on_binary(self, data: bytes) -> None:
        frame = decode_binary(data)
        if frame.kind is BinaryKind.TTS_PCM:
            self.discarded_frames += 1
            raise ProtocolError(Err.BINARY_OUTSIDE_WINDOW, "TTS frames travel from the bridge to the app")
        if frame.kind is BinaryKind.MIC_PCM and frame.stream not in self._mic_sessions:
            self.discarded_frames += 1
            return
        if frame.kind is BinaryKind.JPEG and not self._snapshots_enabled:
            self.discarded_frames += 1
            return
        try:
            validate_payload(frame)
        except ProtocolError:
            self.discarded_frames += 1
            raise
        if self._retain_frames:
            self._frames.put_nowait(frame)
        if self._on_frame is not None:
            self._on_frame(frame)

    async def wait_for(
        self,
        type_: str,
        *,
        timeout: float = 2.0,
        predicate: Callable[[Message], bool] | None = None,
    ) -> Message:
        """Remove and return the oldest received message of ``type_`` (matching ``predicate``)."""

        async def scan() -> Message:
            async with self._inbox_cond:
                while True:
                    for message in list(self._inbox):
                        if message.type == type_ and (predicate is None or predicate(message)):
                            self._inbox.remove(message)
                            return message
                    if self._closed.is_set():
                        raise ConnectionError("connection closed")
                    await self._inbox_cond.wait()

        return await asyncio.wait_for(scan(), timeout)

    async def next_frame(self, timeout: float = 2.0) -> BinaryFrame:
        """The next microphone or JPEG frame."""
        return await asyncio.wait_for(self._frames.get(), timeout)

    # ----------------------------------------------------------------- commands

    def _now_ms(self) -> int:
        return self.clock.now_ms()

    async def set_expression(
        self, name: str, *, at: int | None = None, transition_ms: int | None = None
    ) -> None:
        check_timed_command(at, self._now_ms())
        await self._send("expression.set", _drop_none({"name": name, "at": at, "transition_ms": transition_ms}))

    async def set_gaze(
        self,
        yaw_deg: float,
        pitch_deg: float,
        *,
        converge_m: float | None = None,
        at: int | None = None,
        transition_ms: int | None = None,
    ) -> None:
        check_timed_command(at, self._now_ms())
        body = {
            "yaw_deg": yaw_deg,
            "pitch_deg": pitch_deg,
            "converge_m": converge_m,
            "at": at,
            "transition_ms": transition_ms,
        }
        await self._send("gaze.set", _drop_none(body))

    async def blink(self, *, at: int | None = None, duration_ms: int | None = None) -> None:
        check_timed_command(at, self._now_ms())
        await self._send("blink", _drop_none({"at": at, "duration_ms": duration_ms}))

    async def mouth_track(
        self, utterance: int, start_at: int, levels: list[float], *, step_ms: int | None = None
    ) -> None:
        check_timed_command(start_at, self._now_ms())
        body = {"utterance": utterance, "start_at": start_at, "step_ms": step_ms, "levels": levels}
        await self._send("mouth.track", _drop_none(body))

    async def sound_play(self, sound_id: str, *, gain: float | None = None, at: int | None = None) -> None:
        check_timed_command(at, self._now_ms())
        await self._send("sound.play", _drop_none({"id": sound_id, "gain": gain, "at": at}))

    async def mic_open(self, session: int, max_ms: int | None = None) -> Message:
        """Open the microphone. Returns the ``ack`` (check ``body["ok"]``) or an ``error``."""
        self._mic_sessions.add(session)  # frames may follow the ack immediately
        reply = await self.request(
            "mic.open", {"session": session, "max_ms": max_ms or self.config.mic_max_ms}
        )
        if reply.type != "ack" or not reply.body["ok"]:
            self._mic_sessions.discard(session)
        return reply

    async def mic_close(self, session: int) -> Message:
        return await self.request("mic.close", {"session": session})

    async def tts_begin(self, utterance: int, sample_rate: int = 22050) -> None:
        await self._send(
            "tts.begin",
            {"utterance": utterance, "sample_rate": sample_rate, "channels": 1, "format": "s16le"},
        )
        self._tts_utterance = utterance
        self._tts_sample_rate = sample_rate
        self._tts_seq = 0

    async def tts_audio(self, pcm: bytes, *, t_us: int | None = None) -> None:
        """Send one frame of PCM (s16le mono, 20 to 200 ms) of the active utterance."""
        if self._tts_utterance is None:
            raise RuntimeError("tts_audio outside tts_begin and tts_end")
        frame = BinaryFrame(
            BinaryKind.TTS_PCM,
            self._tts_utterance,
            self._tts_seq,
            self.clock.now_us() if t_us is None else t_us,
            pcm,
        )
        validate_payload(frame, self._tts_sample_rate)
        await self._ws.send(encode_binary(frame))
        self._tts_seq += 1
        self._last_sent_us = self.clock.now_us()

    async def tts_end(self) -> None:
        if self._tts_utterance is None:
            raise RuntimeError("tts_end without tts_begin")
        utterance, self._tts_utterance = self._tts_utterance, None
        await self._send("tts.end", {"utterance": utterance})

    async def tts_cancel(self, utterance: int) -> Message:
        if self._tts_utterance == utterance:
            self._tts_utterance = None
        return await self.request("tts.cancel", {"utterance": utterance})

    async def video_config(
        self,
        mode: str,
        *,
        snapshot_fps: float | None = None,
        jpeg_quality: float | None = None,
        whip_url: str | None = None,
        faces: bool | None = None,
        timeout: float = 30.0,
    ) -> Message:
        """Configure the video. ``mode="off"`` with ``faces=True`` turns the camera on for face
        detection only (no image leaves the phone); ``mode="off"`` alone turns it off.

        The first activation on a phone can show the system permission prompt, and the ``ack``
        comes after the person answers, so ``timeout`` is long. A refusal is an ``ack`` with
        ``ok`` false and code 3002 (permission denied), 3001 (camera unavailable) or 3005 (no such
        capability).
        """
        body = {
            "mode": mode,
            "snapshot_fps": snapshot_fps,
            "jpeg_quality": jpeg_quality,
            "whip_url": whip_url,
            "faces": faces,
        }
        self._snapshots_enabled = mode == "snapshot"
        reply = await self.request("video.config", _drop_none(body), timeout=timeout)
        if reply.type != "ack" or not reply.body["ok"]:
            self._snapshots_enabled = False
        return reply

    async def safe_state(self, reason: str) -> Message:
        return await self.request("safe_state", {"reason": reason})

    async def log_request(self, *, max_lines: int | None = None, min_level: str | None = None) -> Message:
        """Ask the app for its ring buffer. Returns the ``log.dump``."""
        return await self.request("log.request", _drop_none({"max_lines": max_lines, "min_level": min_level}))


def _drop_none(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


async def run_forever(
    url_source: Callable[[], Awaitable[str]],
    on_connected: Callable[[HeadClient], Awaitable[None]],
    *,
    config: BridgeConfig | None = None,
    stop: asyncio.Event | None = None,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> None:
    """Keep one phone connected: connect, run ``on_connected``, reconnect with backoff.

    ``url_source`` returns the URL to use each time (for example through ``discover``), so a phone
    that changed address is found again. Returns when ``stop`` is set.
    """
    stop = stop or asyncio.Event()
    delays = backoff_delays()
    while not stop.is_set():
        client: HeadClient | None = None
        try:
            client = HeadClient(await url_source(), config)
            await client.connect()
            delays = backoff_delays()
            await on_connected(client)
            closed = asyncio.ensure_future(client.wait_closed())
            stopped = asyncio.ensure_future(stop.wait())
            await asyncio.wait({closed, stopped}, return_when=asyncio.FIRST_COMPLETED)
            closed.cancel()
            stopped.cancel()
        except (HandshakeError, OSError, ConnectionError, asyncio.TimeoutError, WebSocketException) as error:
            logger.warning("link failed: %s", error)
        finally:
            if client is not None:
                await client.close()
        if stop.is_set():
            break
        await sleep(next(delays))
