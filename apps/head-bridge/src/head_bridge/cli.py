"""Command line: ``python -m head_bridge discover | connect | faces | simulate``."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from .client import BridgeConfig, HandshakeError, HeadClient
from .discovery import discover
from .display import describe_refusal, format_faces
from .protocol import Message
from .simulator import PhoneSimulator, SimConfig


async def _discover(args: argparse.Namespace) -> int:
    heads = await discover(role=args.role, timeout=args.timeout)
    if not heads:
        print("no head found (is the app open, on the same network, with mDNS allowed?)")
        return 1
    for head in heads:
        print(f"{head.name}\trole={head.role}\tproto={','.join(map(str, head.proto))}\tapp={head.app}\t{head.url}")
    return 0


async def _connect(args: argparse.Namespace) -> int:
    url = args.url
    if url is None:
        heads = await discover(role=args.role, timeout=args.timeout, stop_after=1)
        if not heads:
            print("no head found")
            return 1
        url = heads[0].url
    client = HeadClient(url, BridgeConfig())
    try:
        hello = await client.connect()
    except HandshakeError as error:
        print(f"handshake failed: {error}")
        return 1
    estimate = client.clock_estimate
    print(f"connected: role={client.role} model={hello.body['model']} app={hello.body['app_version']}")
    if estimate is not None:
        print(f"clock: offset={estimate.offset_us} us rtt={estimate.rtt_ms:.2f} ms error<={estimate.error_ms:.2f} ms")
    try:
        if args.expression:
            await client.set_expression(args.expression)
        deadline = asyncio.get_running_loop().time() + args.seconds
        while asyncio.get_running_loop().time() < deadline and not client.is_closed:
            await asyncio.sleep(0.2)
            if client.last_heartbeat is not None:
                body = client.last_heartbeat.body
                print(f"heartbeat: battery={body['battery_level']} thermal={body['thermal']} fps={body['fps']}")
                client.last_heartbeat = None
    finally:
        await client.close()
    return 0


async def _faces(args: argparse.Namespace) -> int:
    """Turn the camera on for face detection only and print every ``faces`` message."""
    url = args.url
    if url is None:
        heads = await discover(role="eyes", timeout=args.discovery_timeout, stop_after=1)
        if not heads:
            print("no eyes head found")
            return 1
        url = heads[0].url
    client = HeadClient(url, BridgeConfig(), on_message=_print_faces)
    try:
        hello = await client.connect()
    except HandshakeError as error:
        print(f"handshake failed: {error}")
        return 1
    capabilities = hello.body.get("capabilities", [])
    print(f"connected: role={client.role} capabilities={','.join(capabilities)}")
    status = 0
    try:
        print(f"asking for the camera (waiting up to {args.timeout:.0f} s for the permission prompt)...")
        ack = await client.video_config("off", faces=True, timeout=args.timeout)
        if ack.type != "ack" or not ack.body.get("ok"):
            print(describe_refusal(ack) if ack.type == "ack" else f"error: {ack.body}")
            return 1
        print("camera on; no image leaves the phone")
        deadline = asyncio.get_running_loop().time() + args.seconds
        last_fps_print = 0.0
        while asyncio.get_running_loop().time() < deadline and not client.is_closed:
            await asyncio.sleep(0.2)
            now = asyncio.get_running_loop().time()
            beat = client.last_heartbeat
            if beat is not None and now - last_fps_print >= 2.0:
                print(f"heartbeat: fps={beat.body['fps']} video={beat.body['video']}")
                last_fps_print = now
    except TimeoutError:
        print("no answer to video.config (is the permission prompt still open on the phone?)")
        status = 1
    finally:
        if not client.is_closed:
            try:
                await client.video_config("off", faces=False, timeout=5.0)
                print("camera off")
            except (TimeoutError, OSError):
                pass
        await client.close()
    return status


def _print_faces(message: Message) -> None:
    if message.type == "faces":
        print(format_faces(message), flush=True)
    elif message.type == "error":
        print(f"error from the phone: {message.body}", flush=True)


async def _simulate(args: argparse.Namespace) -> int:
    async with PhoneSimulator(SimConfig(role=args.role, port=args.port)) as phone:
        print(f"simulated {args.role} phone listening at {phone.url}  (Ctrl-C to stop)")
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="head_bridge", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    find = sub.add_parser("discover", help="list the head phones advertised as _robohead._tcp")
    find.add_argument("--role", choices=["eyes", "mouth"])
    find.add_argument("--timeout", type=float, default=3.0)
    find.set_defaults(run=_discover)

    link = sub.add_parser("connect", help="connect, sync the clock and print the heartbeat")
    link.add_argument("--url", help="ws://host:port/head; omit to discover")
    link.add_argument("--role", choices=["eyes", "mouth"])
    link.add_argument("--timeout", type=float, default=3.0, help="discovery time in seconds")
    link.add_argument("--seconds", type=float, default=10.0, help="how long to stay connected")
    link.add_argument("--expression", help="expression to set after connecting")
    link.set_defaults(run=_connect)

    faces = sub.add_parser("faces", help="turn the eyes camera on for face detection and print the faces")
    faces.add_argument("--url", help="ws://host:port/head; omit to discover")
    faces.add_argument("--seconds", type=float, default=15.0, help="how long to listen")
    faces.add_argument("--timeout", type=float, default=30.0, help="wait for the camera permission prompt")
    faces.add_argument("--discovery-timeout", type=float, default=3.0)
    faces.set_defaults(run=_faces)

    sim = sub.add_parser("simulate", help="run a fake phone for testing without an iPhone")
    sim.add_argument("--role", choices=["eyes", "mouth"], default="eyes")
    sim.add_argument("--port", type=int, default=0, help="0 picks a free port")
    sim.set_defaults(run=_simulate)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    try:
        return asyncio.run(args.run(args))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
