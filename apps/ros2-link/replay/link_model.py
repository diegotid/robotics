"""Pure-Python model of a Wi-Fi link for simulation: delay, drops and outages. No ROS imports.

Used by link_replay.py to sit between two ROS 2 topics and behave like the real link between the
host and the robot, using either a trace recorded with the probe or synthetic settings. Unit-tested
in ../tests/test_link_model.py.

Conventions: times are seconds on a monotonic clock that starts at 0 when the replay starts.
The one-way delay of a trace sample is `oneway_fraction` x RTT (default 0.5: it assumes the way up
and the way back are equally slow, which the probe's Pi-side gap showed is not always true).
"""

from __future__ import annotations

import bisect
import csv


class Trace:
    """Sequence of (time, delay) samples taken from a probe CSV or a compact trace file.

    delay_at(t) returns the one-way delay in seconds, or None if that round trip had no echo (the
    message is treated as dropped). The trace repeats if `loop` is true.
    """

    def __init__(self, times_s: list[float], rtts_ms: list[float | None], start_s: float = 0.0,
                 window_s: float | None = None, loop: bool = True, oneway_fraction: float = 0.5):
        if not times_s or len(times_s) != len(rtts_ms):
            raise ValueError("empty or inconsistent trace")
        t0 = times_s[0]
        pairs = [(t - t0, r) for t, r in zip(times_s, rtts_ms)]
        end = pairs[-1][0]
        lo = start_s
        hi = end if window_s is None else min(end, start_s + window_s)
        pairs = [(t - lo, r) for t, r in pairs if lo <= t <= hi]
        if len(pairs) < 2:
            raise ValueError("trace window has fewer than two samples")
        self._t = [t for t, _ in pairs]
        self._r = [r for _, r in pairs]
        self.duration_s = self._t[-1]
        # Each sample lasts one sampling step, so when the trace repeats the last sample is not skipped.
        self._step = self.duration_s / (len(self._t) - 1)
        self.loop_len_s = self.duration_s + self._step
        self.loop = loop
        self.frac = oneway_fraction

    @classmethod
    def load(cls, path: str, **kw) -> "Trace":
        """Read a probe CSV (phase/t_send_ns/rtt_ms) or a compact one (t_s/rtt_ms)."""
        times, rtts = [], []
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                if "t_send_ns" in row:
                    if row.get("phase") != "measure":
                        continue
                    t = int(row["t_send_ns"]) / 1e9
                else:
                    t = float(row["t_s"])
                times.append(t)
                rtts.append(float(row["rtt_ms"]) if row["rtt_ms"] else None)
        return cls(times, rtts, **kw)

    def delay_at(self, t: float) -> float | None:
        if self.loop:
            t = t % self.loop_len_s
        elif t > self.duration_s:
            t = self.duration_s
        i = max(0, min(len(self._t) - 1, bisect.bisect_right(self._t, t) - 1))
        r = self._r[i]
        return None if r is None else self.frac * r / 1000.0


class Constant:
    def __init__(self, delay_ms: float = 0.0):
        self.delay_s = delay_ms / 1000.0

    def delay_at(self, t: float) -> float | None:
        return self.delay_s


class LinkModel:
    """Turns a send time into a delivery time (or a drop).

    base         a Trace or a Constant
    extra_delay_s  added to every message (for example to add a fixed 50 ms on top of a trace)
    outage_*     from `outage_first_s` on, every `outage_period_s` the link is dead for `outage_s`;
                 messages sent meanwhile are held until it ends ("hold", what a TCP queue does) or
                 dropped ("drop")
    fifo         never deliver out of order (default; a single TCP stream cannot reorder)
    """

    def __init__(self, base, extra_delay_s: float = 0.0, outage_period_s: float = 0.0,
                 outage_s: float = 0.0, outage_first_s: float = 10.0, outage_mode: str = "hold",
                 fifo: bool = True):
        if outage_mode not in ("hold", "drop"):
            raise ValueError("outage_mode must be 'hold' or 'drop'")
        if outage_period_s and outage_s >= outage_period_s:
            raise ValueError("outage must be shorter than its period")
        self.base = base
        self.extra = extra_delay_s
        self.period = outage_period_s
        self.outage = outage_s
        self.first = outage_first_s
        self.mode = outage_mode
        self.fifo = fifo
        self._last = 0.0

    def _outage_end(self, t: float) -> float | None:
        """End time of the outage that contains t, or None."""
        if not self.period or not self.outage or t < self.first:
            return None
        k = int((t - self.first) // self.period)
        start = self.first + k * self.period
        return start + self.outage if t < start + self.outage else None

    def schedule(self, t_send: float) -> float | None:
        """Delivery time for a message sent at t_send, or None if it is dropped."""
        d = self.base.delay_at(t_send)
        if d is None:
            return None
        deliver = t_send + d + self.extra
        end = self._outage_end(t_send)
        if end is not None:
            if self.mode == "drop":
                return None
            deliver = max(deliver, end)
        if self.fifo:
            deliver = max(deliver, self._last)
            self._last = deliver
        return deliver
