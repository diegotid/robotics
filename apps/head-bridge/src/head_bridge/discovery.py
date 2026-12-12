"""Bonjour discovery of the head phones (``_robohead._tcp``).

TXT keys (head-protocol.md, section 1): ``role`` (``eyes`` or ``mouth``), ``proto`` (supported
major versions, comma-separated) and ``app`` (app version). The port is whatever the app
advertises; nothing is fixed in code.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass

SERVICE_TYPE = "_robohead._tcp.local."
WEBSOCKET_PATH = "/head"


@dataclass(frozen=True)
class Txt:
    role: str | None
    proto: tuple[int, ...]
    app: str | None


@dataclass(frozen=True)
class DiscoveredHead:
    name: str
    role: str | None
    proto: tuple[int, ...]
    app: str | None
    host: str
    port: int

    @property
    def url(self) -> str:
        return build_url(self.host, self.port)


def build_url(host: str, port: int, path: str = WEBSOCKET_PATH) -> str:
    """``ws://host:port/head``. IPv6 literals get brackets."""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return f"ws://{host}:{port}{path}"


def _text(value: bytes | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def parse_txt(properties: Mapping[bytes | str, bytes | str | None]) -> Txt:
    """Read the TXT record. Missing or malformed values become None or are skipped."""
    values = {_text(key): _text(value) for key, value in properties.items()}
    proto: list[int] = []
    for part in (values.get("proto") or "").split(","):
        part = part.strip()
        if part.isdigit():
            proto.append(int(part))
    return Txt(role=values.get("role"), proto=tuple(proto), app=values.get("app"))


async def discover(
    role: str | None = None,
    timeout: float = 3.0,
    stop_after: int | None = None,
) -> list[DiscoveredHead]:
    """Browse the local network for up to ``timeout`` seconds.

    Returns the phones found, optionally filtered by ``role``. Stops early when ``stop_after``
    phones were found. Needs the ``zeroconf`` package and a network that allows mDNS.
    """
    # Imported here so that the rest of the package works without zeroconf installed.
    from zeroconf import IPVersion, ServiceStateChange
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

    found: dict[str, DiscoveredHead] = {}
    tasks: set[asyncio.Task[None]] = set()

    async def resolve(zeroconf: object, name: str) -> None:
        info = AsyncServiceInfo(SERVICE_TYPE, name)
        if not await info.async_request(zeroconf, 2000):  # type: ignore[arg-type]
            return
        txt = parse_txt(info.properties)
        if role is not None and txt.role != role:
            return
        addresses = info.parsed_addresses(IPVersion.V4Only) or info.parsed_addresses()
        if addresses and info.port:
            found[name] = DiscoveredHead(
                name=name.removesuffix("." + SERVICE_TYPE),
                role=txt.role,
                proto=txt.proto,
                app=txt.app,
                host=addresses[0],
                port=info.port,
            )

    def on_change(
        zeroconf: object, service_type: str, name: str, state_change: ServiceStateChange
    ) -> None:
        if state_change in (ServiceStateChange.Added, ServiceStateChange.Updated):
            task = asyncio.ensure_future(resolve(zeroconf, name))
            tasks.add(task)
            task.add_done_callback(tasks.discard)

    aiozc = AsyncZeroconf()
    browser = AsyncServiceBrowser(aiozc.zeroconf, SERVICE_TYPE, handlers=[on_change])
    try:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while loop.time() < deadline:
            if stop_after is not None and len(found) >= stop_after:
                break
            await asyncio.sleep(0.05)
        if tasks:
            await asyncio.gather(*list(tasks), return_exceptions=True)
    finally:
        await browser.async_cancel()
        await aiozc.async_close()
    return sorted(found.values(), key=lambda head: head.name)
