"""Common clock: NTP-style offset and round trip, and the bridge's monotonic clock.

Convention (head-protocol.md, section 4.2): common clock = phone clock + ``offset_us``. The
common clock is the bridge's monotonic clock.
"""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ClockEstimate:
    offset_us: int
    rtt_us: int

    @property
    def rtt_ms(self) -> float:
        return self.rtt_us / 1000

    @property
    def error_ms(self) -> float:
        """Worst-case error: half the round trip (both legs would have to differ fully)."""
        return self.rtt_ms / 2

    def clock_set_body(self) -> dict[str, float | int]:
        return {"offset_us": self.offset_us, "rtt_ms": self.rtt_ms, "error_ms": self.error_ms}


def estimate(t0_us: int, t1_us: int, t2_us: int, t3_us: int) -> ClockEstimate | None:
    """Offset and round trip of one ping and pong, or None if the timestamps are inconsistent.

    ``t0`` and ``t3`` are bridge clock readings (ping sent, pong received); ``t1`` and ``t2`` are
    phone clock readings (ping received, pong sent).

        rtt    = (t3 - t0) - (t2 - t1)
        offset = ((t0 - t1) + (t3 - t2)) / 2      (rounded down, like the Swift implementation)
    """
    if min(t0_us, t1_us, t2_us, t3_us) < 0 or t2_us < t1_us or t3_us < t0_us:
        return None
    rtt_us = (t3_us - t0_us) - (t2_us - t1_us)
    if rtt_us < 0:
        return None
    return ClockEstimate(offset_us=((t0_us - t1_us) + (t3_us - t2_us)) >> 1, rtt_us=rtt_us)


class ClockEstimator:
    """Keeps the last ``window`` valid samples and reports the one with the lowest round trip."""

    def __init__(self, window: int = 8) -> None:
        self.window = max(1, window)
        self._samples: list[ClockEstimate] = []

    @property
    def sample_count(self) -> int:
        return len(self._samples)

    @property
    def best(self) -> ClockEstimate | None:
        if not self._samples:
            return None
        return min(self._samples, key=lambda sample: sample.rtt_us)

    def add(self, t0_us: int, t1_us: int, t2_us: int, t3_us: int) -> bool:
        sample = estimate(t0_us, t1_us, t2_us, t3_us)
        if sample is None:
            return False
        self._samples.append(sample)
        del self._samples[: -self.window]
        return True


class MonotonicClock:
    """The bridge's common clock."""

    def now_us(self) -> int:
        return time.monotonic_ns() // 1000

    def now_ms(self) -> int:
        return self.now_us() // 1000
