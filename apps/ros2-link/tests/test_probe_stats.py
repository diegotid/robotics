"""Unit tests for probe_stats (no ROS needed). Run: python3 -m pytest apps/ros2-link/tests"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "probe"))

from probe_stats import PiTracker, Sample, evaluate, percentile, summarize  # noqa: E402

MS = 1_000_000


def run(rtts_ms, rate=20.0, warmup=0, pi_gaps=None):
    """Build samples. rtts_ms[i] is the RTT of ping i, or None for a lost round trip."""
    period = int(1e9 / rate)
    out = []
    for i, r in enumerate(rtts_ms):
        t = i * period
        s = Sample(seq=i, t_send_ns=t, warmup=i < warmup)
        if r is not None:
            s.t_recv_ns = t + int(r * MS)
            if pi_gaps is not None:
                s.pi_gaps = pi_gaps[i]
        out.append(s)
    return out


def test_percentile_interpolates():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([5], 99) == 5
    assert math.isnan(percentile([], 50))
    assert percentile(list(range(101)), 95) == 95


def test_pi_tracker_counts_holes_and_reordering():
    t = PiTracker()
    assert t.on_ping(0) == (1, 0)
    assert t.on_ping(1) == (2, 0)
    assert t.on_ping(4) == (3, 2)  # 2 and 3 missing
    assert t.on_ping(2) == (4, 1)  # 2 arrives late: gap removed
    assert t.reordered == 1
    assert t.on_ping(2) == (4, 1)  # duplicate
    assert t.duplicates == 1
    assert t.on_ping(1) == (4, 1)  # old duplicate, not a hole
    assert t.duplicates == 2


def test_pi_tracker_arrival_gap():
    t = PiTracker()
    t.on_ping(0, 1_000_000_000)
    assert t.last_gap_ns == 0  # first ping: nothing to compare with
    t.on_ping(1, 1_050_000_000)
    assert t.last_gap_ns == 50_000_000
    t.on_ping(2, 1_800_000_000)  # Pi saw a 750 ms hole
    assert t.last_gap_ns == 750_000_000


def test_pi_gap_summary_and_stall_direction():
    import analyze

    # echoes arrive regularly except for a 600 ms stall; the Pi saw a 600 ms hole in the pings
    rtts = [10.0] * 30 + [None] * 11 + [10.0] * 30
    samples = run(rtts)
    for s in samples:
        if s.t_recv_ns is not None:
            s.pi_gap_ns = 50 * MS
    first_after = next(s for s in samples if s.seq == 41)
    first_after.pi_gap_ns = 600 * MS
    summary = summarize(samples, 20.0)
    assert abs(summary["pi_arrival_gap_max_ms"] - 600.0) < 1e-6
    st = analyze.stalls(samples, 250.0)
    assert len(st) == 1 and abs(st[0][2] - 600.0) < 1e-6

    # same stall, but the Pi saw regular pings: the hold-up was on the way back
    for s in samples:
        if s.t_recv_ns is not None:
            s.pi_gap_ns = 50 * MS
    st = analyze.stalls(samples, 250.0)
    assert abs(st[0][2] - 50.0) < 1e-6

    # files from the first probe version carry no Pi gap
    for s in samples:
        s.pi_gap_ns = 0
    assert math.isnan(summarize(samples, 20.0)["pi_arrival_gap_max_ms"])
    assert analyze.stalls(samples, 250.0)[0][2] is None


def test_clean_link():
    s = summarize(run([10.0] * 200), 20.0)
    assert s["sent"] == 200 and s["lost"] == 0 and s["loss_pct"] == 0
    assert s["rtt_ms"]["p50"] == 10.0 and s["rtt_ms"]["stdev"] == 0
    assert s["max_burst"] == 0
    assert s["send_interval_ms"]["p50"] == 50.0
    assert evaluate(s)["pass"]


def test_warmup_is_excluded():
    # first 20 pings are warm-up and terrible; they must not count
    rtts = [None] * 20 + [8.0] * 100
    s = summarize(run(rtts, warmup=20), 20.0)
    assert s["sent"] == 100 and s["lost"] == 0


def test_loss_burst_and_late_counts():
    rtts = [10.0] * 50 + [None] * 7 + [10.0] * 40 + [None] + [120.0, 300.0] + [10.0] * 10
    s = summarize(run(rtts), 20.0)
    assert s["lost"] == 8
    assert s["max_burst"] == 7
    assert s["late"]["count"] == 2  # 120 and 300 are above 100 ms
    assert s["stale"]["count"] == 1  # only 300 is above 250 ms
    v = evaluate(s)
    assert not v["pass"]
    assert not v["max_burst"][2] and not v["loss_pct"][2]


def test_max_stall_is_longest_gap_between_echoes():
    # 7 lost pings in a row at 20 Hz: the echoes before and after are 8 periods = 400 ms apart
    rtts = [10.0] * 50 + [None] * 7 + [10.0] * 40
    s = summarize(run(rtts), 20.0)
    assert abs(s["max_stall_ms"] - 400.0) < 1.0
    assert not evaluate(s)["max_stall_ms"][2]
    assert summarize(run([10.0] * 100), 20.0)["max_stall_ms"] < 60


def test_uplink_downlink_split():
    # 100 pings; pings 40..44 never reach the Pi (Pi counts 5 gaps), ping 70 echo is lost on the way back
    rtts = [10.0] * 100
    gaps = [0] * 100
    for i in range(40, 45):
        rtts[i] = None
    rtts[70] = None
    for i in range(45, 100):
        gaps[i] = 5
    s = summarize(run(rtts, pi_gaps=gaps), 20.0)
    assert s["lost"] == 6
    assert s["uplink_lost_est"] == 5
    assert s["downlink_lost_est"] == 1


def test_no_echoes_fails_instead_of_crashing():
    s = summarize(run([None] * 50), 20.0)
    assert s["received"] == 0 and s["loss_pct"] == 100.0
    assert math.isnan(s["rtt_ms"]["p95"])
    assert not evaluate(s)["pass"]  # NaN must not pass
    assert s["uplink_lost_est"] is None and s["downlink_lost_est"] is None
    from probe_stats import format_report
    assert "n/a" in format_report(s, evaluate(s))


def test_only_warmup_raises():
    try:
        summarize(run([5.0] * 10, warmup=10), 20.0)
    except ValueError:
        return
    raise AssertionError("expected ValueError")
