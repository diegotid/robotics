#!/usr/bin/env python3
"""Small helpers for the Gazebo checks, standard library only.

  gz_tools.py rtf --world spike --window 20 [--repeat 3]
      Real-time factor from two samples of /world/<name>/stats, taken `window` seconds apart. Two
      figures: from the simulator's own sim/real clocks, and from this process's wall clock; plus the
      container's CPU use (cgroup) over the same interval, in cores.
  gz_tools.py scan [--expect-front 3.0 --expect-left 2.0 --tol 0.05]  < gz LaserScan text on stdin
      Check a `gz topic -e -t /lidar -n 1` dump against the known walls of the spike world.
  gz_tools.py count --seconds 10 --topic /lidar
      Count messages on a gz topic for N seconds (rate check).
"""

import argparse
import json
import math
import re
import subprocess
import sys
import time


def cpu_usec() -> int:
    for path, scale in (("/sys/fs/cgroup/cpu.stat", None), ("/sys/fs/cgroup/cpuacct/cpuacct.usage", 1000)):
        try:
            with open(path) as f:
                txt = f.read()
        except OSError:
            continue
        if scale is None:
            m = re.search(r"^usage_usec\s+(\d+)", txt, re.M)
            if m:
                return int(m.group(1))
        else:
            return int(txt.strip()) // scale
    return 0


def stats_sample(world: str, timeout: float = 20.0):
    out = subprocess.run(["gz", "topic", "-e", "-t", f"/world/{world}/stats", "-n", "1"],
                         capture_output=True, text=True, timeout=timeout).stdout
    t_wall = time.monotonic()

    def clock(name):
        # Protobuf text omits zero fields: "sim_time { nsec: 190000000 }" has no "sec" line.
        m = re.search(rf"{name}\s*\{{([^}}]*)\}}", out)
        if not m:
            return None
        s = re.search(r"\bsec:\s*(-?\d+)", m.group(1))
        n = re.search(r"\bnsec:\s*(-?\d+)", m.group(1))
        return (int(s.group(1)) if s else 0) + (int(n.group(1)) if n else 0) / 1e9

    sim, real = clock("sim_time"), clock("real_time")
    if sim is None or real is None:
        raise RuntimeError(f"cannot parse stats message: {out[:300]!r}")
    m = re.search(r"^real_time_factor:\s*(\S+)", out, re.M)
    return sim, real, t_wall, (float(m.group(1)) if m else None)


def cmd_rtf(a) -> int:
    runs = []
    for _ in range(a.repeat):
        s0, r0, w0, p0 = stats_sample(a.world)
        c0 = cpu_usec()
        time.sleep(a.window)
        s1, r1, w1, p1 = stats_sample(a.world)
        c1 = cpu_usec()
        runs.append({
            "rtf_sim_clocks": round((s1 - s0) / (r1 - r0), 3) if r1 > r0 else None,
            "rtf_reported_by_gz": None if p0 is None or p1 is None else round((p0 + p1) / 2, 3),
            "rtf_wall": round((s1 - s0) / (w1 - w0), 3),
            "container_cores_busy": round((c1 - c0) / 1e6 / (w1 - w0), 2) if c1 else None,
            "window_s": round(w1 - w0, 1),
        })
    print(json.dumps({"world": a.world, "runs": runs}))
    return 0


def cmd_scan(a) -> int:
    txt = sys.stdin.read()

    def num(name):
        m = re.search(rf"^{name}:\s*(\S+)", txt, re.M)
        return float(m.group(1)) if m else None

    rng = [float(x) for x in re.findall(r"^ranges:\s*(\S+)", txt, re.M)]
    amin, step = num("angle_min"), num("angle_step")
    if not rng or amin is None or not step:
        print(f"cannot parse LaserScan (ranges={len(rng)}, angle_min={amin}, angle_step={step}):\n{txt[:300]}")
        return 2

    def at(angle):
        i = round((angle - amin) / step)
        window = [r for r in rng[max(0, i - 1):i + 2] if math.isfinite(r)]
        return min(window) if window else float("inf")

    front, left = at(0.0), at(math.pi / 2)
    ok = abs(front - a.expect_front) <= a.tol and abs(left - a.expect_left) <= a.tol
    finite = sum(math.isfinite(r) for r in rng)
    print(f"samples {len(rng)}  finite {finite}  front {front:.3f} m (expect {a.expect_front})  "
          f"left {left:.3f} m (expect {a.expect_left})  tol {a.tol}")
    return 0 if ok else 1


def cmd_count(a) -> int:
    proc = subprocess.Popen(["gz", "topic", "-e", "-t", a.topic], stdout=subprocess.PIPE, text=True)
    t0, n = time.monotonic(), 0
    try:
        import select
        while time.monotonic() - t0 < a.seconds:
            r, _, _ = select.select([proc.stdout], [], [], 0.2)
            if r:
                line = proc.stdout.readline()
                if not line:
                    break
                if line.startswith("angle_min:") or line.startswith("width:"):
                    n += 1  # one per LaserScan / Image message
    finally:
        proc.terminate()
    dt = time.monotonic() - t0
    print(f"{n} messages in {dt:.1f} s = {n / dt:.2f} Hz on {a.topic}")
    return 0 if n else 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rtf")
    r.add_argument("--world", default="spike")
    r.add_argument("--window", type=float, default=20.0)
    r.add_argument("--repeat", type=int, default=3)
    r.set_defaults(fn=cmd_rtf)
    s = sub.add_parser("scan")
    s.add_argument("--expect-front", type=float, default=3.0)
    s.add_argument("--expect-left", type=float, default=2.0)
    s.add_argument("--tol", type=float, default=0.05)
    s.set_defaults(fn=cmd_scan)
    c = sub.add_parser("count")
    c.add_argument("--topic", default="/lidar")
    c.add_argument("--seconds", type=float, default=10.0)
    c.set_defaults(fn=cmd_count)
    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
