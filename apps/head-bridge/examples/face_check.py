"""Bench check of the face commands: expression, gaze, blink, a timed command, mouth.track,
safe_state and link loss, one step every 2 s. Watch the phone while it runs.

    python examples/face_check.py --url ws://PHONE_IP:PORT/head   # port: setup panel of the app
    python examples/face_check.py --role mouth                     # discover through Bonjour
    python examples/face_check.py --url ws://localhost:PORT/head   # against `python -m head_bridge simulate`

Run it once per phone: the eyes phone ignores the mouth track and the mouth phone ignores gaze
and blink, as the protocol says.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import sys

from head_bridge import BridgeConfig, HeadClient
from head_bridge.discovery import discover


async def step(text: str, seconds: float = 2.0) -> None:
    print(f"- {text}")
    await asyncio.sleep(seconds)


async def run(url: str) -> int:
    client = HeadClient(url, BridgeConfig())
    hello = await client.connect()
    estimate = client.clock_estimate
    print(f"connected: role={client.role} model={hello.body['model']} app={hello.body['app_version']}")
    print(f"           profile_expires={hello.body['profile_expires']} capabilities={hello.body['capabilities']}")
    if estimate is not None:
        print(f"clock: rtt={estimate.rtt_ms:.1f} ms, error<={estimate.error_ms:.1f} ms")

    now = client.clock.now_ms

    await client.set_expression("happy", transition_ms=300)
    await step("expression happy (now)")

    await client.set_gaze(30, 10, transition_ms=300)
    await step("gaze right and up (eyes only)")
    await client.set_gaze(-30, 0, converge_m=0.4, transition_ms=300)
    await step("gaze left, converged on 0.4 m (eyes only)")
    await client.set_gaze(0, 0, transition_ms=300)

    await client.blink(duration_ms=200)
    await step("blink (eyes only)", 1.0)

    await client.set_expression("surprise", at=now() + 1000, transition_ms=200)
    await step("expression surprise scheduled 1 s ahead: nothing for 1 s, then it changes", 3.0)

    await client.set_expression("sad", at=now() - 2000)
    await step("expression sad stamped 2 s in the past: dropped, the face stays surprised", 2.0)

    levels = [0.5 + 0.5 * math.sin(i * 0.7) * math.sin(i * 0.19 + 1) for i in range(75)]
    await client.mouth_track(1, now() + 300, levels, step_ms=40)
    await step("mouth.track, 3 s, starting 300 ms ahead (mouth only)", 4.0)

    await client.set_expression("angry", transition_ms=300)
    await step("expression angry, then safe_state")
    reply = await client.safe_state("bench check")
    print(f"  safe_state answered ok={reply.body['ok']}")
    await step("safe state: expression neutral", 3.0)

    await client.set_expression("happy", transition_ms=300)
    await step("a command ends the safe state: happy")

    heartbeat = await client.wait_for("heartbeat", timeout=3)
    print(f"heartbeat: {heartbeat.body}")

    await client.close()
    print("- connection closed by the bridge: the phone shows sleepy (link lost)")
    return 0


async def main(args: argparse.Namespace) -> int:
    url = args.url
    if url is None:
        heads = await discover(role=args.role, timeout=3.0, stop_after=1)
        if not heads:
            print("no head found (is the app open, on the same network, with mDNS allowed?)")
            return 1
        url = heads[0].url
    return await run(url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="ws://host:port/head; omit to discover")
    parser.add_argument("--role", choices=["eyes", "mouth"], help="role to look for when discovering")
    sys.exit(asyncio.run(main(parser.parse_args())))
