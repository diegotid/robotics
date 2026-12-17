"""Pure-Python core of the link probe: sequence tracking and statistics.

No ROS imports here, so everything in this module is unit-tested without a ROS install
(see ../tests/test_probe_stats.py). The ROS wrapper is in latency_probe.py.

Method. The Mac sends numbered pings at a fixed rate, the Pi echoes each one, and the
Mac measures the round trip with its own monotonic clock. No clock synchronisation
between the two machines is needed, and chrony offset cannot distort the result.
One-way latency is reported only as RTT/2, an estimate that assumes a symmetric path.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# Proposed pass criteria for /cmd_vel at 20 Hz over Wi-Fi. They are assumptions taken from
# docs/platform/compute-topology.md (navigation "tolerates tens of ms", ESP32 watchdog
# ~500 ms), not measured requirements. Change them there first, then here.
DEFAULT_CRITERIA = {
    "rtt_p95_ms": 100.0,  # one-way ~50 ms at the 95th percentile
    "rtt_p99_ms": 250.0,  # one-way ~125 ms, a quarter of the 500 ms watchdog
    "loss_pct": 1.0,  # round trips without an echo
    "max_burst": 5,  # consecutive lost pings: 5 x 50 ms = 250 ms of silence
    # Longest time with no echo arriving. Under `reliable` a stall shows up as late echoes plus
    # queue overflow, so this is the figure that maps to the ESP32 watchdog (~500 ms).
    "max_stall_ms": 250.0,
}


@dataclass
class PiTracker:
    """Sequence bookkeeping done by the echo node on the Pi.

    `gaps` counts pings that never arrived (seen as holes in the sequence). A ping that
    arrives late and out of order is removed from `gaps` again and counted in `reordered`.
    """

    rx_count: int = 0
    gaps: int = 0
    reordered: int = 0
    duplicates: int = 0
    last_gap_ns: int = 0  # time since the previous ping arrived, on the Pi's own monotonic clock
    _highest: int = -1
    _last_arrival: int | None = None
    _missing: set = field(default_factory=set)

    def on_ping(self, seq: int, now_ns: int | None = None) -> tuple[int, int]:
        """Register a received ping; return (rx_count, gaps) to put in the echo.

        If `now_ns` (Pi monotonic clock) is given, `last_gap_ns` is set to the time since the
        previous ping arrived. A large value means the Pi itself saw a hole in the arrivals
        (uplink or sender stall); a small value with a late echo points to the way back.
        """
        if now_ns is not None:
            self.last_gap_ns = 0 if self._last_arrival is None else now_ns - self._last_arrival
            self._last_arrival = now_ns
        if seq > self._highest:
            if self._highest >= 0 and seq > self._highest + 1:
                hole = range(self._highest + 1, seq)
                self._missing.update(hole)
                self.gaps += len(hole)
            self._highest = seq
            self.rx_count += 1
        elif seq in self._missing:
            self._missing.discard(seq)
            self.gaps -= 1
            self.reordered += 1
            self.rx_count += 1
        else:
            self.duplicates += 1
        return self.rx_count, self.gaps


@dataclass
class Sample:
    seq: int
    t_send_ns: int  # Mac monotonic clock
    t_recv_ns: int | None = None  # Mac monotonic clock; None = no echo
    pi_rx_count: int = 0
    pi_gaps: int = 0
    pi_gap_ns: int = 0  # Pi-side time since the previous ping arrived (0 = unknown or first)
    warmup: bool = False

    @property
    def rtt_ms(self) -> float | None:
        if self.t_recv_ns is None:
            return None
        return (self.t_recv_ns - self.t_send_ns) / 1e6


def percentile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolation percentile (q in 0..100) of an already sorted list."""
    if not sorted_values:
        return math.nan
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (len(sorted_values) - 1) * q / 100.0
    lo = math.floor(pos)
    hi = math.ceil(pos)
    frac = pos - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def _longest_run(flags: list[bool]) -> int:
    best = run = 0
    for lost in flags:
        run = run + 1 if lost else 0
        best = max(best, run)
    return best


def summarize(samples: list[Sample], rate_hz: float, late_ms: float = 100.0, stale_ms: float = 250.0) -> dict:
    """Statistics over the non-warm-up samples."""
    measured = sorted((s for s in samples if not s.warmup), key=lambda s: s.seq)
    sent = len(measured)
    if sent == 0:
        raise ValueError("no measured samples (duration shorter than warm-up?)")

    rtts = sorted(r for s in measured if (r := s.rtt_ms) is not None)
    received = len(rtts)
    lost = sent - received
    lost_flags = [s.t_recv_ns is None for s in measured]

    # Uplink loss (Mac -> Pi) comes from the Pi's own gap counter in the last echo received
    # minus its value in the last echo received before the measured window. Pings lost on
    # the way up never produce an echo; the rest of the missing echoes were lost on the way down.
    # Both are estimates: a lost tail of pings leaves no echo to carry the final counter.
    all_sorted = sorted(samples, key=lambda s: s.seq)
    base_gaps = 0
    for s in all_sorted:
        if s.warmup and s.t_recv_ns is not None:
            base_gaps = s.pi_gaps
    last_gaps = base_gaps
    for s in measured:
        if s.t_recv_ns is not None:
            last_gaps = s.pi_gaps
    uplink_lost = max(0, min(lost, last_gaps - base_gaps))
    downlink_lost = lost - uplink_lost
    if received == 0:
        # Without a single echo the Pi's counters never came back: the split is unknown, not zero.
        uplink_lost = downlink_lost = None

    send_dt = [
        (b.t_send_ns - a.t_send_ns) / 1e6
        for a, b in zip(measured, measured[1:])
        if b.seq == a.seq + 1
    ]
    send_dt.sort()

    arrivals = sorted(s.t_recv_ns for s in measured if s.t_recv_ns is not None)
    stalls = [(b - a) / 1e6 for a, b in zip(arrivals, arrivals[1:])]
    max_stall_ms = max(stalls) if stalls else math.nan
    pi_gaps_ms = [s.pi_gap_ns / 1e6 for s in measured if s.t_recv_ns is not None and s.pi_gap_ns > 0]
    pi_arrival_gap_max_ms = max(pi_gaps_ms) if pi_gaps_ms else math.nan

    def pct(n: int) -> float:
        return 100.0 * n / sent

    mean = sum(rtts) / received if received else math.nan
    var = sum((r - mean) ** 2 for r in rtts) / received if received else math.nan
    out = {
        "rate_hz": rate_hz,
        "sent": sent,
        "received": received,
        "lost": lost,
        "loss_pct": pct(lost),
        "uplink_lost_est": uplink_lost,
        "downlink_lost_est": downlink_lost,
        "max_burst": _longest_run(lost_flags),
        "max_stall_ms": max_stall_ms,
        "pi_arrival_gap_max_ms": pi_arrival_gap_max_ms,
        "rtt_ms": {
            "min": rtts[0] if rtts else math.nan,
            "p50": percentile(rtts, 50),
            "p95": percentile(rtts, 95),
            "p99": percentile(rtts, 99),
            "max": rtts[-1] if rtts else math.nan,
            "mean": mean,
            "stdev": math.sqrt(var) if received else math.nan,
        },
        "one_way_est_ms": {
            "p50": percentile(rtts, 50) / 2 if rtts else math.nan,
            "p95": percentile(rtts, 95) / 2 if rtts else math.nan,
        },
        "late": {"threshold_ms": late_ms, "count": sum(1 for r in rtts if r > late_ms)},
        "stale": {"threshold_ms": stale_ms, "count": sum(1 for r in rtts if r > stale_ms)},
        # Validity of the run: a sender that cannot hold the rate invalidates the numbers.
        "send_interval_ms": {
            "target": 1000.0 / rate_hz,
            "p50": percentile(send_dt, 50),
            "p99": percentile(send_dt, 99),
            "max": send_dt[-1] if send_dt else math.nan,
        },
    }
    return out


def evaluate(summary: dict, criteria: dict | None = None) -> dict:
    """Compare a summary with the pass criteria. Returns {check: (value, limit, ok)} and 'pass'."""
    c = dict(DEFAULT_CRITERIA)
    if criteria:
        c.update(criteria)
    checks = {
        "rtt_p95_ms": (summary["rtt_ms"]["p95"], c["rtt_p95_ms"]),
        "rtt_p99_ms": (summary["rtt_ms"]["p99"], c["rtt_p99_ms"]),
        "loss_pct": (summary["loss_pct"], c["loss_pct"]),
        "max_burst": (summary["max_burst"], c["max_burst"]),
        "max_stall_ms": (summary["max_stall_ms"], c["max_stall_ms"]),
    }
    result = {}
    for name, (value, limit) in checks.items():
        # NaN (no echoes at all) must fail, so compare in the positive form.
        result[name] = (value, limit, bool(value <= limit))
    result["pass"] = all(ok for (_, _, ok) in list(result.values()))
    return result


def format_report(summary: dict, verdict: dict, meta: dict | None = None) -> str:
    r = summary["rtt_ms"]
    lines = []
    if meta:
        lines.append("  ".join(f"{k}={v}" for k, v in meta.items()))
    lines += [
        f"sent {summary['sent']}  received {summary['received']}  lost {summary['lost']} "
        f"({summary['loss_pct']:.2f} %)  longest burst {summary['max_burst']}",
        "loss estimate  uplink "
        + ("n/a" if summary["uplink_lost_est"] is None else str(summary["uplink_lost_est"]))
        + "  downlink "
        + ("n/a" if summary["downlink_lost_est"] is None else str(summary["downlink_lost_est"])),
        f"RTT ms  min {r['min']:.1f}  p50 {r['p50']:.1f}  p95 {r['p95']:.1f}  p99 {r['p99']:.1f}  "
        f"max {r['max']:.1f}  stdev {r['stdev']:.1f}",
        f"one-way estimate (RTT/2) ms  p50 {summary['one_way_est_ms']['p50']:.1f}  "
        f"p95 {summary['one_way_est_ms']['p95']:.1f}",
        f"RTT > {summary['late']['threshold_ms']:.0f} ms: {summary['late']['count']}   "
        f"RTT > {summary['stale']['threshold_ms']:.0f} ms: {summary['stale']['count']}   "
        f"longest time without an echo: {summary['max_stall_ms']:.0f} ms",
        "longest gap between pings as the Pi saw it: "
        + ("n/a (older echo node)" if math.isnan(summary["pi_arrival_gap_max_ms"])
           else f"{summary['pi_arrival_gap_max_ms']:.0f} ms")
        + "  (about 50 ms = the way up is regular, so a stall is on the way back)",
        f"sender interval ms  target {summary['send_interval_ms']['target']:.1f}  "
        f"p50 {summary['send_interval_ms']['p50']:.1f}  p99 {summary['send_interval_ms']['p99']:.1f}  "
        f"max {summary['send_interval_ms']['max']:.1f}",
        "criteria (proposed, not measured requirements):",
    ]
    for name in ("rtt_p95_ms", "rtt_p99_ms", "loss_pct", "max_burst", "max_stall_ms"):
        value, limit, ok = verdict[name]
        lines.append(f"  {'PASS' if ok else 'FAIL'}  {name}: {value:.2f} (limit {limit})")
    lines.append(f"verdict: {'PASS' if verdict['pass'] else 'FAIL'}")
    return "\n".join(lines)
