"""Discovery helpers that need no network. Live mDNS is checked by hand against the real app."""

from __future__ import annotations

from head_bridge.client import BACKOFF_SECONDS, backoff_delays
from head_bridge.discovery import DiscoveredHead, build_url, parse_txt


def test_txt_record_is_parsed() -> None:
    txt = parse_txt({b"role": b"eyes", b"proto": b"1, 2", b"app": b"0.1.0"})
    assert (txt.role, txt.proto, txt.app) == ("eyes", (1, 2), "0.1.0")


def test_txt_record_with_missing_or_bad_values() -> None:
    txt = parse_txt({b"proto": b"x,1,", b"role": None})
    assert (txt.role, txt.proto, txt.app) == (None, (1,), None)
    assert parse_txt({}).proto == ()


def test_url_uses_the_head_path_and_brackets_ipv6() -> None:
    assert build_url("phone.local", 4242) == "ws://phone.local:4242/head"
    assert build_url("fe80::1", 4242) == "ws://[fe80::1]:4242/head"
    head = DiscoveredHead("eyes", "eyes", (1,), "0.1.0", "phone.local", 4242)
    assert head.url == "ws://phone.local:4242/head"


def test_backoff_follows_the_specification_and_repeats_the_last_delay() -> None:
    delays = backoff_delays()
    first = [next(delays) for _ in range(7)]
    assert first == [0.5, 1.0, 2.0, 5.0, 5.0, 5.0, 5.0]
    assert BACKOFF_SECONDS == (0.5, 1.0, 2.0, 5.0)
