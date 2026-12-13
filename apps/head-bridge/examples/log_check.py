"""Bench check of the log ring buffer, the heartbeat and the safe state of the head app.

    python examples/log_check.py --url ws://PHONE_IP:PORT/head   # port: setup panel of the app
    python examples/log_check.py --role eyes                      # discover through Bonjour

It makes the phone log a few lines, asks for them with `log.request` (default, `min_level`
and `max_lines`), makes it log a warning to see the live `log` message, and prints the
heartbeat. Nothing here sends audio, images or identifiers. Run it once per phone.

It uses `HeadClient._send` to send an `error` message, which the public API has no method for.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from head_bridge import BridgeConfig, HeadClient
from head_bridge.discovery import discover


def show(title: str, dump_body: dict) -> None:
    lines = dump_body["lines"]
    print(f"{title}: {len(lines)} line(s), dropped={dump_body['dropped']}")
    for line in lines[-8:]:
        print(f"    t={line['t']} {line['level']:<5} {line['subsystem']:<8} {line['message']}")


async def run(url: str) -> int:
    client = HeadClient(url, BridgeConfig())
    hello = await client.connect()
    now = client.clock.now_ms
    print(f"connected: role={client.role} model={hello.body['model']}")

    # Lines the app writes by itself: a late command (debug), a refused command (info) and a
    # safe state (info).
    await client.set_expression("happy", at=now() - 2000)
    await client.mic_open(1)
    await client.safe_state("log check")
    await asyncio.sleep(0.3)

    show("default request (info and above, up to 200)", (await client.log_request()).body)
    show("min_level=debug, max_lines=5", (await client.log_request(min_level="debug", max_lines=5)).body)

    # An `error` from the bridge is logged by the app as a warning and sent back live as `log`.
    await client._send("error", {"code": 1004, "message": "bench: synthetic error"})
    live = await client.wait_for("log", timeout=3)
    print(f"live log: {live.body}")

    heartbeat = await client.wait_for("heartbeat", timeout=3)
    print(f"heartbeat: {heartbeat.body}")
    print("expected: fps 0, mic_open false, video off, thermal and battery filled in, clock_synced true")

    await client.close()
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
