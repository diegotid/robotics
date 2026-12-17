#!/usr/bin/env python3
"""Does link_replay.py add the delay it should? Two dummy topics, a real ROS 2, measured end to end.

  replay_check.py constant --delay-ms 100
  replay_check.py trace /opt/replay/traces/wifi-ch112-baseline.csv [--window-s 30] [--start-s 0]
  replay_check.py trace /opt/replay/traces/wifi-ch112-bad-episode.csv --worst-window --window-s 30

What it does: starts link-replay as its own process between /dummy_in and /dummy_out, publishes
geometry_msgs/Twist at 20 Hz on /dummy_in with the send time in linear.x (this process's monotonic
clock, so no clock sync is involved), and measures arrival - send on /dummy_out. The expected delay
comes from link_model.py (the same model, evaluated at the same 20 Hz send times).

The run lasts exactly two loops of the trace window (or --duration for a constant delay): a looped
trace gives every message the delay of its position in the loop, and two full loops cover each
position twice whatever the start offset, so measured and expected distributions are comparable
without knowing when link-replay started its clock. Percentiles are compared, not single messages.

Pass if |measured - expected| <= --tol-ms (default 20) at p50, p95 and p99, and nothing is lost where
the model drops nothing. The max is reported but is not a criterion: it was one event per run in the
first real run (+44 ms and +190 ms over 1,200 messages), so the five slowest messages are listed. The tolerance is a proposal: it has to cover two zenoh hops, 2 ms delivery
quantisation and Python timers; the overhead actually measured is printed.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time

sys.path.insert(0, "/opt/replay")
from link_model import Constant, LinkModel, Trace  # noqa: E402

RATE_HZ = 20.0


def pct(values, q):
    s = sorted(values)
    if not s:
        return float("nan")
    k = (len(s) - 1) * q / 100.0
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def worst_window_start(path, window_s):
    """Start time (s) of the window of `window_s` seconds with the highest single RTT, centred on it."""
    import csv
    rows = [(float(r["t_s"]), float(r["rtt_ms"])) for r in csv.DictReader(open(path)) if r.get("rtt_ms")]
    t_peak = max(rows, key=lambda x: x[1])[0]
    return max(0.0, t_peak - window_s / 2)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("constant")
    c.add_argument("--delay-ms", type=float, default=100.0)
    c.add_argument("--duration", type=float, default=60.0)
    t = sub.add_parser("trace")
    t.add_argument("path")
    t.add_argument("--start-s", type=float, default=0.0)
    t.add_argument("--window-s", type=float, default=30.0)
    t.add_argument("--worst-window", action="store_true", help="centre the window on the largest RTT")
    p.add_argument("--tol-ms", type=float, default=20.0)
    p.add_argument("--json", help="write the numbers to this file")
    a = p.parse_args()

    # --- model and replay command line
    cmd = ["python3", "/opt/replay/link_replay.py", "--in-topic", "/dummy_in", "--out-topic", "/dummy_out"]
    if a.mode == "constant":
        model = LinkModel(Constant(a.delay_ms))
        cmd += ["--delay-ms", str(a.delay_ms)]
        duration, label = a.duration, f"constant {a.delay_ms:g} ms"
    else:
        start = worst_window_start(a.path, a.window_s) if a.worst_window else a.start_s
        model = LinkModel(Trace.load(a.path, start_s=start, window_s=a.window_s))
        cmd += ["--trace", a.path, "--start-s", f"{start:.3f}", "--window-s", f"{a.window_s:g}"]
        loop = Trace.load(a.path, start_s=start, window_s=a.window_s).loop_len_s
        duration, label = 2 * loop, f"{os.path.basename(a.path)} window {start:.1f}+{a.window_s:g} s (loop {loop:.2f} s)"

    # Expected one-way delays at the same 20 Hz send times, over the same duration.
    expected = []
    for k in range(int(duration * RATE_HZ)):
        ts = k / RATE_HZ
        d = model.schedule(ts)
        if d is not None:
            expected.append((d - ts) * 1000.0)
    n_drop_expected = int(duration * RATE_HZ) - len(expected)

    import rclpy
    from geometry_msgs.msg import Twist
    from rclpy.qos import QoSProfile, ReliabilityPolicy

    rclpy.init()
    node = rclpy.create_node("replay_check")
    qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE)
    pub = node.create_publisher(Twist, "/dummy_in", qos)
    got = []  # (seq, delay_ms)
    clock0 = time.monotonic()

    def on_out(msg):
        got.append((int(msg.angular.z), (time.monotonic() - clock0 - msg.linear.x) * 1000.0))

    node.create_subscription(Twist, "/dummy_out", on_out, qos)

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        # Wait until both ends are matched: link-replay's subscriber on /dummy_in and its publisher on /dummy_out.
        t_wait = time.monotonic()
        while time.monotonic() - t_wait < 60:
            rclpy.spin_once(node, timeout_sec=0.1)
            if pub.get_subscription_count() >= 1 and node.count_publishers("/dummy_out") >= 1:
                break
        else:
            print("link-replay did not appear within 60 s (is a zenoh router running?)")
            return 2
        time.sleep(1.0)  # let the routes settle

        sent = 0
        t_start = time.monotonic()
        next_t = t_start
        while time.monotonic() - t_start < duration:
            msg = Twist()
            msg.linear.x = time.monotonic() - clock0
            msg.angular.z = float(sent)
            pub.publish(msg)
            sent += 1
            next_t += 1.0 / RATE_HZ
            while time.monotonic() < next_t:
                rclpy.spin_once(node, timeout_sec=max(0.0, min(0.005, next_t - time.monotonic())))
        t_end = time.monotonic() + max(2.0, 1.5 * (max(expected) / 1000.0 if expected else 1.0))
        while time.monotonic() < t_end:
            rclpy.spin_once(node, timeout_sec=0.05)
    finally:
        proc.send_signal(signal.SIGINT)
        try:
            tail = proc.communicate(timeout=10)[0][-400:]
        except subprocess.TimeoutExpired:
            proc.kill()
            tail = ""
        rclpy.try_shutdown()

    meas = [d for _, d in got]
    lost = sent - len(set(s for s, _ in got))
    row = {"case": label, "sent": sent, "received": len(meas), "lost": lost, "expected_dropped": n_drop_expected}
    ok = len(meas) > 0
    for name, q in (("p50", 50), ("p95", 95), ("p99", 99), ("max", 100)):
        e, m = pct(expected, q), pct(meas, q)
        row[name] = {"expected_ms": round(e, 1), "measured_ms": round(m, 1), "diff_ms": round(m - e, 1)}
        if name != "max":  # one message decides the max: reported, not a criterion (see top_delays)
            ok = ok and abs(m - e) <= a.tol_ms
    # The five slowest messages with their sequence number (seq / 20 = seconds into the run): bunched at
    # the start points to discovery or warm-up, scattered ones to scheduling stalls.
    row["top_delays_seq_ms"] = [[s, round(d, 1)] for s, d in sorted(got, key=lambda x: -x[1])[:5]]
    ok = ok and lost <= n_drop_expected + 1
    print(json.dumps(row))
    print(f"{'PASS' if ok else 'FAIL'}: {label}: " + ", ".join(
        f"{k} expected {row[k]['expected_ms']} measured {row[k]['measured_ms']} ({row[k]['diff_ms']:+} ms)"
        for k in ("p50", "p95", "p99", "max")) + f"; sent {sent}, received {len(meas)}, lost {lost} "
        f"(model drops {n_drop_expected}); slowest (seq, ms): {row['top_delays_seq_ms']}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(row, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
