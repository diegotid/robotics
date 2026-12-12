"""Command line: ``python -m head_bridge discover | connect | simulate``."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from .client import BridgeConfig, HandshakeError, HeadClient
from .discovery import discover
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
