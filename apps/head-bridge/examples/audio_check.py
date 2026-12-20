"""Bench check of the audio of the eyes phone (piece 6). Quiet by design.

    python examples/audio_check.py --url ws://PHONE:PORT/head mic        # talk quietly for 5 s
    python examples/audio_check.py --url ws://PHONE:PORT/head tone       # a soft tone through the voice path
    python examples/audio_check.py --url ws://PHONE:PORT/head cancel     # start a tone and cancel it
    python examples/audio_check.py --url ws://PHONE:PORT/head sound      # the local sounds, one by one
    python examples/audio_check.py --url ws://PHONE:PORT/head refuse     # 2001 and 2002 answers
    python examples/audio_check.py --url ws://PHONE:PORT/head safe       # safe_state with the microphone open
    python examples/audio_check.py --url ws://PHONE:PORT/head pause      # a 300 ms hole in a soft tone: underruns 1
    python examples/audio_check.py --url ws://PHONE:PORT/head safe_voice # safe_state while a soft tone plays

Nothing is written to disk unless you ask: the microphone check prints counts and levels only.
To listen to what the phone sends, add `--save /tmp/mic.wav` to the `mic` check (the file holds
your voice: play it and delete it). The phone itself never stores audio.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import struct
import time
import wave

from head_bridge import BridgeConfig, HeadClient


async def open_mic(client: HeadClient, session: int, max_ms: int):
    """mic.open that waits up to 30 s: the first one shows the permission prompt on the phone."""
    client._mic_sessions.add(session)  # frames may follow the ack at once
    reply = await client.request("mic.open", {"session": session, "max_ms": max_ms}, timeout=30)
    if reply.type != "ack" or not reply.body["ok"]:
        client._mic_sessions.discard(session)
    return reply


def rms(payload: bytes) -> float:
    samples = struct.unpack(f"<{len(payload) // 2}h", payload)
    return math.sqrt(sum(s * s for s in samples) / len(samples)) / 32768


async def mic(client: HeadClient, seconds: float, save: str | None = None) -> None:
    reply = await open_mic(client, 1, int(seconds * 1000))
    print("mic.open ->", reply.type, reply.body)
    if reply.type != "ack" or not reply.body["ok"]:
        return
    frames, levels, gaps, steps = 0, [], 0, set()
    last = None
    pcm = bytearray()
    try:
        while True:
            frame = await client.next_frame(timeout=seconds + 2)
            if last is not None:
                gaps += frame.seq != last.seq + 1
                steps.add(frame.t_us - last.t_us)
            last = frame
            frames += 1
            levels.append(rms(frame.payload))
            if save:
                pcm += frame.payload
            if frames % 25 == 0:
                print(f"  {frames:4d} frames, level {levels[-1]:.4f} {'#' * int(levels[-1] * 200):<40}")
    except asyncio.TimeoutError:
        pass
    closed = await client.wait_for("mic.closed", timeout=2)
    print("mic.closed ->", closed.body)
    if save and pcm:
        with wave.open(save, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(16000)
            out.writeframes(bytes(pcm))
        print(f"saved {len(pcm) / 32000:.1f} s of 16 kHz speech to {save}: it is your voice, delete it when you have listened")
    print(f"frames {frames} (expected about {int(seconds * 50)}), seq gaps {gaps}, t_us steps {sorted(steps)[:5]}")
    if not levels:
        print("no frames: run the `logs` check to see why")
        return
    print(f"level min {min(levels):.4f} max {max(levels):.4f} (talking should raise the max well above the min)")
    print("heartbeat mic_open now:", client.last_heartbeat.body["mic_open"] if client.last_heartbeat else "?")


def tone_frames(rate: int, seconds: float, volume: float) -> list[bytes]:
    count = int(rate * 0.02)
    out, n = [], 0
    for _ in range(int(seconds / 0.02)):
        samples = [int(volume * 32767 * math.sin(2 * math.pi * 440 * (n + i) / rate)) for i in range(count)]
        out.append(struct.pack(f"<{count}h", *samples))
        n += count
    return out


async def tone(client: HeadClient, rate: int, seconds: float, cancel: bool) -> None:
    await client.tts_begin(7, rate)
    start = time.monotonic()
    for index, frame in enumerate(tone_frames(rate, seconds, 0.05)):
        await client.tts_audio(frame)
        # Real-time pace against the clock, not a fixed sleep: a sleep of 20 ms after every frame
        # overshoots by a millisecond or two and the delay adds up (about 9 % slower), which the
        # phone then reports as underruns.
        await asyncio.sleep(max(0.0, start + (index + 1) * 0.02 - time.monotonic()))
        if cancel and index == 25:
            print("tts.cancel ->", (await client.tts_cancel(7)).body)
            break
    else:
        await client.tts_end()
    for _ in range(2):
        try:
            print("tts.playout ->", (await client.wait_for("tts.playout", timeout=3)).body)
        except asyncio.TimeoutError:
            break


async def pace(start: float, index: int) -> None:
    """Wait until frame `index` is due, counting 20 ms per frame from `start`."""
    await asyncio.sleep(max(0.0, start + (index + 1) * 0.02 - time.monotonic()))


async def playouts(client: HeadClient) -> None:
    for _ in range(2):
        try:
            print("tts.playout ->", (await client.wait_for("tts.playout", timeout=3)).body)
        except asyncio.TimeoutError:
            break


async def pause(client: HeadClient, rate: int, hole_ms: int) -> None:
    """A soft tone with a hole in the middle (300 ms by default): the player runs dry once."""
    frames = tone_frames(rate, 2.0, 0.05)
    await client.tts_begin(7, rate)
    start = time.monotonic()
    for index in range(50):
        await client.tts_audio(frames[index])
        await pace(start, index)
    print(f"pausing the stream for {hole_ms} ms")
    await asyncio.sleep(hole_ms / 1000)
    start = time.monotonic()
    for index in range(50, 100):
        await client.tts_audio(frames[index])
        await pace(start, index - 50)
    await client.tts_end()
    await playouts(client)
    print("(expect underruns 1, cancelled False)")


async def safe_voice(client: HeadClient, rate: int) -> None:
    """A soft tone and a safe_state after half a second: the utterance must be cancelled."""
    frames = tone_frames(rate, 5.0, 0.05)
    await client.tts_begin(7, rate)
    start = time.monotonic()
    for index in range(25):
        await client.tts_audio(frames[index])
        await pace(start, index)
    print("safe_state ->", (await client.safe_state("audio_check")).body)
    await playouts(client)
    print("(expect a second tts.playout with cancelled True, and silence at once)")


async def sound(client: HeadClient) -> None:
    for name in ("tick", "blip", "confirm", "sorry", "chime"):
        print("sound.play", name)
        await client.sound_play(name, gain=0.3)
        await asyncio.sleep(1.2)
    await client.sound_play("nope")
    print("unknown id ->", (await client.wait_for("error", timeout=2)).body)


async def logs(client: HeadClient) -> None:
    dump = await client.log_request(max_lines=60, min_level="debug")
    for line in dump.body["lines"]:
        if line["subsystem"] in ("audio", "session", "safe", "refused"):
            print(f"t={line['t']} {line['level']:<5} {line['subsystem']:<8} {line['message']}")


async def safe(client: HeadClient) -> None:
    """Open the microphone, send safe_state, and check that it closes and no frame follows."""
    reply = await open_mic(client, 1, 15000)
    print("mic.open ->", reply.type, reply.body)
    if reply.type != "ack" or not reply.body["ok"]:
        return
    arrivals: list[float] = []

    async def collect() -> None:
        while True:
            await client.next_frame(timeout=30)
            arrivals.append(time.monotonic())

    reader = asyncio.create_task(collect())
    while len(arrivals) < 25:
        await asyncio.sleep(0.05)
    print("frames before safe_state:", len(arrivals))
    print("safe_state ->", (await client.safe_state("audio_check")).body)
    closed = await client.wait_for("mic.closed", timeout=2)
    closed_at = time.monotonic()
    print("mic.closed ->", closed.body, "(expect reason safe_state)")
    await asyncio.sleep(1.5)
    reader.cancel()
    late = sum(1 for t in arrivals if t > closed_at + 0.05)
    print(f"frames more than 50 ms after mic.closed: {late} (expect 0)")
    await asyncio.sleep(0.3)
    print("heartbeat mic_open now:", client.last_heartbeat.body["mic_open"] if client.last_heartbeat else "?")


async def refuse(client: HeadClient) -> None:
    print("first  ", (await open_mic(client, 1, 5000)).body)
    print("second ", (await open_mic(client, 2, 5000)).body, "(expect code 2001)")
    print("wrong  ", (await client.mic_close(99)).body, "(expect code 2002)")
    print("close  ", (await client.mic_close(1)).body)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("check", choices=["mic", "tone", "cancel", "sound", "refuse", "logs", "safe", "pause", "safe_voice"])
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--rate", type=int, default=16000, choices=[16000, 22050, 24000, 48000])
    parser.add_argument("--hole-ms", type=int, default=300, help="pause check only: length of the hole in the stream")
    parser.add_argument("--save", metavar="FILE.wav", help="mic check only: write the received speech to this WAV on this Mac")
    args = parser.parse_args()
    client = HeadClient(args.url, BridgeConfig())
    await client.connect()
    try:
        if args.check == "mic":
            await mic(client, args.seconds, args.save)
        elif args.check in ("tone", "cancel"):
            await tone(client, args.rate, args.seconds, cancel=args.check == "cancel")
        elif args.check == "logs":
            await logs(client)
        elif args.check == "safe":
            await safe(client)
        elif args.check == "pause":
            await pause(client, args.rate, args.hole_ms)
        elif args.check == "safe_voice":
            await safe_voice(client, args.rate)
        elif args.check == "sound":
            await sound(client)
        else:
            await refuse(client)
    finally:
        await client.close()


asyncio.run(main())
