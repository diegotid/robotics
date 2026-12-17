#!/usr/bin/env python3
"""Make a ROS 2 topic behave as if it crossed the real Wi-Fi link, for simulation.

Subscribes to --in-topic, republishes on --out-topic after the delay (and drops or outages) given by
a link model: a trace recorded with the probe (--trace) or synthetic settings. One instance handles
one direction; run two to delay both the commands (host to robot) and the sensors (robot to host).

Typical use in the phase 1 simulation (Nav2 publishes /cmd_vel_nav, the simulated base listens
on /cmd_vel):

  python3 link_replay.py --in-topic /cmd_vel_nav --out-topic /cmd_vel \\
      --trace traces/wifi-ch112-bad-episode.csv
  python3 link_replay.py --in-topic /scan_sim --out-topic /scan --type sensor_msgs/msg/LaserScan \\
      --trace traces/wifi-ch112-bad-episode.csv --best-effort
  python3 link_replay.py --in-topic /cmd_vel_nav --out-topic /cmd_vel --delay-ms 100 \\
      --outage-period-s 60 --outage-s 2

Assumes the simulation runs in real time (the delays are wall-clock). Each message gets the delay of
the trace at the moment it is sent. See link_model.py for the model and its limits.
"""

from __future__ import annotations

import argparse
import heapq
import itertools
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_model import Constant, LinkModel, Trace  # noqa: E402


def build_model(args: argparse.Namespace) -> LinkModel:
    if args.trace:
        base = Trace.load(args.trace, start_s=args.start_s, window_s=args.window_s,
                          loop=not args.no_loop, oneway_fraction=args.oneway_fraction)
    else:
        base = Constant(args.delay_ms)
    return LinkModel(base, extra_delay_s=args.extra_delay_ms / 1000.0,
                     outage_period_s=args.outage_period_s, outage_s=args.outage_s,
                     outage_first_s=args.outage_first_s, outage_mode=args.outage_mode)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in-topic", required=True)
    p.add_argument("--out-topic", required=True)
    p.add_argument("--type", default="geometry_msgs/msg/Twist", help="message type (default Twist)")
    p.add_argument("--name", default="link_replay", help="node name (use different names for two instances)")
    p.add_argument("--best-effort", action="store_true", help="best_effort QoS (default reliable, depth 10)")
    p.add_argument("--depth", type=int, default=10)
    p.add_argument("--trace", help="probe CSV or compact trace (t_s,rtt_ms); omit for a constant delay")
    p.add_argument("--start-s", type=float, default=0.0, help="start inside the trace, in seconds")
    p.add_argument("--window-s", type=float, default=None, help="use only this many seconds from --start-s")
    p.add_argument("--no-loop", action="store_true", help="hold the last sample instead of repeating the trace")
    p.add_argument("--oneway-fraction", type=float, default=0.5, help="one-way delay = this x RTT (default 0.5)")
    p.add_argument("--delay-ms", type=float, default=0.0, help="constant one-way delay when no trace is given")
    p.add_argument("--extra-delay-ms", type=float, default=0.0, help="added on top of a trace or constant")
    p.add_argument("--outage-period-s", type=float, default=0.0, help="dead link every this many seconds (0 = never)")
    p.add_argument("--outage-s", type=float, default=0.0, help="length of each outage")
    p.add_argument("--outage-first-s", type=float, default=10.0, help="time of the first outage")
    p.add_argument("--outage-mode", choices=["hold", "drop"], default="hold",
                   help="messages sent during an outage: held until it ends (TCP-like) or dropped")
    args = p.parse_args(argv)
    model = build_model(args)  # fail early on bad arguments, before touching ROS

    import rclpy
    from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message

    rclpy.init()
    node = rclpy.create_node(args.name)
    msg_cls = get_message(args.type)
    qos = QoSProfile(
        history=HistoryPolicy.KEEP_LAST, depth=args.depth, durability=DurabilityPolicy.VOLATILE,
        reliability=ReliabilityPolicy.BEST_EFFORT if args.best_effort else ReliabilityPolicy.RELIABLE)
    pub = node.create_publisher(msg_cls, args.out_topic, qos)

    t0 = time.monotonic()
    queue: list = []
    seq = itertools.count()
    stats = {"in": 0, "out": 0, "dropped": 0, "max_queue": 0, "max_delay_s": 0.0}

    def now() -> float:
        return time.monotonic() - t0

    def on_msg(msg) -> None:
        t = now()
        stats["in"] += 1
        deliver = model.schedule(t)
        if deliver is None:
            stats["dropped"] += 1
            return
        stats["max_delay_s"] = max(stats["max_delay_s"], deliver - t)
        heapq.heappush(queue, (deliver, next(seq), msg))
        stats["max_queue"] = max(stats["max_queue"], len(queue))

    def flush() -> None:
        t = now()
        while queue and queue[0][0] <= t:
            _, _, msg = heapq.heappop(queue)
            pub.publish(msg)
            stats["out"] += 1

    node.create_subscription(msg_cls, args.in_topic, on_msg, qos)
    node.create_timer(0.002, flush)  # delivery times are quantised to 2 ms
    node.get_logger().info(
        f"{args.in_topic} -> {args.out_topic} ({args.type}), "
        f"{'trace ' + os.path.basename(args.trace) if args.trace else f'{args.delay_ms:g} ms constant'}"
        f"{f', outage {args.outage_s:g} s every {args.outage_period_s:g} s ({args.outage_mode})' if args.outage_period_s else ''}")
    last = time.monotonic()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.05)
            if time.monotonic() - last >= 10:
                last = time.monotonic()
                node.get_logger().info(
                    f"in {stats['in']}  out {stats['out']}  dropped {stats['dropped']}  "
                    f"queued {len(queue)}  max delay {stats['max_delay_s'] * 1000:.0f} ms")
    except KeyboardInterrupt:
        pass
    finally:
        print(f"link_replay: {stats}", file=sys.stderr)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
