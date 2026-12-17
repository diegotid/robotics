#!/usr/bin/env python3
"""Round-trip latency and loss probe for the Pi <-> Mac ROS 2 link (rmw_zenoh).

Two roles, one file:

  echo  (on the Pi)   subscribes to /probe/ping and republishes every message on /probe/pong,
                      adding its own receive counter and gap counter.
  ping  (on the Mac)  publishes numbered messages at a fixed rate on /probe/ping, times the
                      echoes with its own monotonic clock, and writes a CSV and a JSON summary.

The message type is std_msgs/Int64MultiArray so that nothing has to be built:
  data = [seq, t_send_mono_ns, pi_rx_count, pi_gaps, pi_gap_ns, 0, 0, ...]   (zeros pad to --payload-bytes)

pi_gap_ns is the time between the last two pings as the Pi's own clock saw them: it tells a stall
on the way up (or in the sender) from a stall on the way back. Copy this file to the Pi again
whenever it changes; an older echo node still works, it just leaves that field at zero.

Run `python3 latency_probe.py --help`. Statistics live in probe_stats.py (no ROS needed).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe_stats import PiTracker, Sample, evaluate, format_report, summarize  # noqa: E402

PING_TOPIC = "/probe/ping"
PONG_TOPIC = "/probe/pong"
HEADER_FIELDS = 5  # seq, t_send_ns, pi_rx_count, pi_gaps, pi_gap_ns
MIN_FIELDS = 4  # accepted on receive, so an older echo or ping node does not fail silently


def _qos(reliability: str, depth: int):
    from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=depth,
        reliability=ReliabilityPolicy.RELIABLE if reliability == "reliable" else ReliabilityPolicy.BEST_EFFORT,
        durability=DurabilityPolicy.VOLATILE,
    )


def _padding(payload_bytes: int) -> list[int]:
    return [0] * max(0, (payload_bytes - 8 * HEADER_FIELDS) // 8)


def run_echo(args: argparse.Namespace) -> int:
    import rclpy
    from std_msgs.msg import Int64MultiArray

    rclpy.init()
    node = rclpy.create_node("probe_echo")
    qos = _qos(args.reliability, args.depth)
    tracker = PiTracker()
    pub = node.create_publisher(Int64MultiArray, PONG_TOPIC, qos)

    def on_ping(msg: Int64MultiArray) -> None:
        data = list(msg.data)
        if len(data) < MIN_FIELDS:
            return
        data += [0] * (HEADER_FIELDS - len(data))
        data[2], data[3] = tracker.on_ping(int(data[0]), time.monotonic_ns())
        data[4] = tracker.last_gap_ns
        out = Int64MultiArray()
        out.data = data
        pub.publish(out)

    node.create_subscription(Int64MultiArray, PING_TOPIC, on_ping, qos)
    node.get_logger().info(f"echo ready: {PING_TOPIC} -> {PONG_TOPIC} ({args.reliability})")
    last_report = time.monotonic()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.2)
            if time.monotonic() - last_report >= 10:
                last_report = time.monotonic()
                node.get_logger().info(
                    f"rx {tracker.rx_count}  gaps {tracker.gaps}  reordered {tracker.reordered}  "
                    f"duplicates {tracker.duplicates}"
                )
    except KeyboardInterrupt:
        pass
    finally:
        # Shut the context down explicitly: rmw_zenoh can panic on exit otherwise.
        node.destroy_node()
        rclpy.try_shutdown()
    return 0


def run_ping(args: argparse.Namespace) -> int:
    import rclpy
    from std_msgs.msg import Int64MultiArray

    rclpy.init()
    node = rclpy.create_node("probe_ping")
    qos = _qos(args.reliability, args.depth)
    pub = node.create_publisher(Int64MultiArray, PING_TOPIC, qos)
    pad = _padding(args.payload_bytes)
    samples: dict[int, Sample] = {}
    state = {"seq": 0, "echoes": 0, "duplicates": 0}
    period = 1.0 / args.rate
    t_start = time.monotonic()
    t_warm_end = t_start + args.warmup
    t_send_end = t_warm_end + args.duration

    def send() -> None:
        now = time.monotonic()
        if now >= t_send_end:
            return
        seq = state["seq"]
        state["seq"] += 1
        msg = Int64MultiArray()
        t_ns = time.monotonic_ns()
        msg.data = [seq, t_ns, 0, 0, 0] + pad
        samples[seq] = Sample(seq=seq, t_send_ns=t_ns, warmup=now < t_warm_end)
        pub.publish(msg)

    def on_pong(msg: Int64MultiArray) -> None:
        t_ns = time.monotonic_ns()
        data = msg.data
        if len(data) < MIN_FIELDS:
            return
        s = samples.get(int(data[0]))
        if s is None or int(data[1]) != s.t_send_ns:
            return
        if s.t_recv_ns is not None:
            state["duplicates"] += 1
            return
        s.t_recv_ns = t_ns
        s.pi_rx_count, s.pi_gaps = int(data[2]), int(data[3])
        s.pi_gap_ns = int(data[4]) if len(data) > MIN_FIELDS else 0
        state["echoes"] += 1

    node.create_subscription(Int64MultiArray, PONG_TOPIC, on_pong, qos)
    node.create_timer(period, send)
    node.get_logger().info(
        f"ping: {args.rate:g} Hz, warm-up {args.warmup:g} s, measure {args.duration:g} s, "
        f"{args.reliability}, ~{8 * (HEADER_FIELDS + len(pad))} B payload"
    )
    t_end = t_send_end + args.drain
    last_report = time.monotonic()
    try:
        while rclpy.ok() and time.monotonic() < t_end:
            rclpy.spin_once(node, timeout_sec=0.01)
            if time.monotonic() - last_report >= 10:
                last_report = time.monotonic()
                node.get_logger().info(f"sent {state['seq']}  echoes {state['echoes']}")
    except KeyboardInterrupt:
        node.get_logger().warn("interrupted: reporting what was collected")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

    ordered = [samples[k] for k in sorted(samples)]
    if not any(not s.warmup for s in ordered):
        print("no measured samples; increase --duration", file=sys.stderr)
        return 2
    if not any(s.t_recv_ns is not None for s in ordered):
        print("no echoes at all: is the echo node running on the Pi and the router reachable?", file=sys.stderr)

    summary = summarize(ordered, args.rate)
    verdict = evaluate(summary)
    meta = {
        "reliability": args.reliability,
        "payload_bytes": 8 * (HEADER_FIELDS + len(pad)),
        "warmup_s": args.warmup,
        "duration_s": args.duration,
        "label": args.label or "-",
    }
    print(format_report(summary, verdict, meta))

    os.makedirs(args.out, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.join(args.out, f"probe-{stamp}-{args.reliability}-{meta['payload_bytes']}B")
    with open(base + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seq", "phase", "t_send_ns", "t_recv_ns", "rtt_ms", "pi_rx_count", "pi_gaps", "pi_gap_ns"])
        for s in ordered:
            rtt = "" if s.rtt_ms is None else f"{s.rtt_ms:.3f}"
            w.writerow([s.seq, "warmup" if s.warmup else "measure", s.t_send_ns,
                        "" if s.t_recv_ns is None else s.t_recv_ns, rtt, s.pi_rx_count, s.pi_gaps, s.pi_gap_ns])
    with open(base + ".json", "w") as f:
        json.dump({"meta": meta, "summary": summary,
                   "verdict": {k: (list(v) if isinstance(v, tuple) else v) for k, v in verdict.items()}},
                  f, indent=2)
    print(f"wrote {base}.csv and {base}.json")
    return 0 if verdict["pass"] else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="role", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--reliability", choices=["reliable", "best_effort"], default="reliable",
                        help="QoS reliability on both topics (default: reliable, like Nav2's /cmd_vel)")
        sp.add_argument("--depth", type=int, default=10, help="QoS history depth (default 10)")

    e = sub.add_parser("echo", help="run on the Pi")
    common(e)
    e.set_defaults(fn=run_echo)

    g = sub.add_parser("ping", help="run on the Mac")
    common(g)
    g.add_argument("--rate", type=float, default=20.0, help="pings per second (default 20)")
    g.add_argument("--duration", type=float, default=300.0, help="measured seconds after warm-up (default 300)")
    g.add_argument("--warmup", type=float, default=5.0, help="seconds sent but excluded from the statistics")
    g.add_argument("--drain", type=float, default=3.0, help="seconds to wait for late echoes at the end")
    g.add_argument("--payload-bytes", type=int, default=32,
                   help="approximate message payload; 32 = header only, ~1500 mimics a small /scan")
    g.add_argument("--out", default=os.environ.get("PROBE_OUT", "results"),
                   help="directory for the CSV and JSON files (default: $PROBE_OUT, else ./results)")
    g.add_argument("--label", default="", help="free text stored in the JSON (for example 'desk, 2 m from router')")
    g.set_defaults(fn=run_ping)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
