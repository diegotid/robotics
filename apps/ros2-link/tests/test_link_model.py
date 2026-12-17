"""Unit tests for the link model (no ROS needed)."""

import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "replay"))

from link_model import Constant, LinkModel, Trace  # noqa: E402


def make_trace(rtts_ms, rate=20.0, **kw):
    times = [i / rate for i in range(len(rtts_ms))]
    return Trace(times, rtts_ms, **kw)


def test_trace_delay_is_half_the_rtt_and_follows_time():
    tr = make_trace([10.0, 20.0, 40.0, 100.0])  # samples at 0, 0.05, 0.10, 0.15 s
    assert abs(tr.delay_at(0.0) - 0.005) < 1e-9
    assert abs(tr.delay_at(0.06) - 0.010) < 1e-9
    assert abs(tr.delay_at(0.149) - 0.020) < 1e-9
    assert abs(tr.delay_at(0.15) - 0.050) < 1e-9


def test_trace_loops_and_can_hold_last_value():
    tr = make_trace([10.0, 20.0, 40.0, 100.0])
    assert abs(tr.delay_at(0.20) - tr.delay_at(0.0)) < 1e-9  # one full loop (4 samples x 50 ms)
    assert abs(tr.delay_at(0.20 + 0.06) - tr.delay_at(0.06)) < 1e-9
    assert abs(tr.delay_at(0.15) - 0.050) < 1e-9  # the last sample is not skipped before wrapping
    held = make_trace([10.0, 20.0, 40.0, 100.0], loop=False)
    assert abs(held.delay_at(99.0) - 0.050) < 1e-9


def test_trace_start_and_window():
    tr = make_trace([10.0] * 20 + [200.0] * 20, start_s=1.0, window_s=1.0)  # the 200 ms half only
    assert abs(tr.delay_at(0.0) - 0.100) < 1e-9
    assert tr.duration_s <= 1.0 + 1e-9


def test_lost_samples_are_dropped():
    tr = make_trace([10.0, None, 10.0])
    assert tr.delay_at(0.05) is None
    m = LinkModel(tr)
    assert m.schedule(0.05) is None


def test_constant_plus_extra_delay():
    m = LinkModel(Constant(50.0), extra_delay_s=0.025)
    assert abs(m.schedule(1.0) - 1.075) < 1e-9


def test_fifo_never_reorders():
    # a slow sample followed by fast ones: the fast ones must wait behind it
    tr = make_trace([400.0, 10.0, 10.0, 10.0])
    m = LinkModel(tr)
    out = [m.schedule(i / 20.0) for i in range(4)]
    assert out == sorted(out)
    assert abs(out[0] - 0.2) < 1e-9 and abs(out[1] - out[0]) < 1e-9
    # without fifo they would overtake
    m2 = LinkModel(tr, fifo=False)
    o2 = [m2.schedule(i / 20.0) for i in range(4)]
    assert o2[1] < o2[0]


def test_outage_hold_and_drop():
    m = LinkModel(Constant(10.0), outage_period_s=60.0, outage_s=2.0, outage_first_s=10.0)
    assert abs(m.schedule(5.0) - 5.010) < 1e-9  # before the first outage (10 ms one-way)
    assert abs(m.schedule(10.5) - 12.0) < 1e-9  # held until the outage ends
    assert abs(m.schedule(12.5) - 12.510) < 1e-9  # after it
    assert abs(m.schedule(71.0) - 72.0) < 1e-9  # second outage, 60 s later
    d = LinkModel(Constant(10.0), outage_period_s=60.0, outage_s=2.0, outage_mode="drop")
    assert d.schedule(10.5) is None and d.schedule(13.0) is not None


def test_bad_arguments_fail_early():
    for kw in ({"outage_mode": "bogus"}, {"outage_period_s": 5.0, "outage_s": 5.0}):
        try:
            LinkModel(Constant(1.0), **kw)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {kw}")


def test_load_both_csv_formats():
    with tempfile.TemporaryDirectory() as d:
        probe = os.path.join(d, "probe.csv")
        with open(probe, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["seq", "phase", "t_send_ns", "t_recv_ns", "rtt_ms", "pi_rx_count", "pi_gaps", "pi_gap_ns"])
            w.writerow([0, "warmup", 0, 1, "9.0", 1, 0, 0])  # warm-up rows are ignored
            for i in range(1, 5):
                w.writerow([i, "measure", int(i * 5e7), int(i * 5e7 + 2e7), "20.0" if i != 3 else "", 1, 0, 0])
        tr = Trace.load(probe)
        assert abs(tr.delay_at(0.0) - 0.010) < 1e-9
        assert tr.delay_at(0.10) is None  # the sample without echo
        compact = os.path.join(d, "compact.csv")
        with open(compact, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t_s", "rtt_ms"])
            for i in range(4):
                w.writerow([i * 0.05, 30.0])
        assert abs(Trace.load(compact).delay_at(0.0) - 0.015) < 1e-9
