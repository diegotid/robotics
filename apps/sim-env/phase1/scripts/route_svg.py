#!/usr/bin/env python3
"""Animated SVG of a recorded run, for places that cannot run scripts (a README on GitHub).

  python3 apps/sim-env/phase1/scripts/route_svg.py apps/sim-env/phase1/results/nav-2 \\
      -o docs/log/media/2026-12-20-nav2-route.svg --title "Nav2 route to the play corner"

Reads <run>/trace.json and <run>/corridor.sdf like viz_route.py and writes one SVG that plays by itself
and repeats: the robot (SMIL animation, no scripts) drives along the physical path, which is drawn as it
goes. It needs no network and no JavaScript, so it also runs when embedded with an <img> tag.
Differences from the HTML replay: no slider, no live readouts and no odometry path.
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from viz_route import BODY_RADIUS, GOAL, WHEEL_LEN, WHEEL_W, WHEEL_Y, read_boxes  # noqa: E402

import json  # noqa: E402

X0, X1, Y0, Y1, K = -1.25, 3.35, -0.85, 2.85, 200  # same framing as the HTML replay
HOLD_S = 1.8  # pause at the end before the loop restarts


def px(x):
    return (x - X0) * K


def py(y):
    return (Y1 - y) * K


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run_dir")
    p.add_argument("-o", "--out", help="output file (default <run_dir>/route.svg)")
    p.add_argument("--title", default="Route replay")
    p.add_argument("--step", type=int, default=5, help="keep one sample in this many (default 5, about 4 Hz)")
    a = p.parse_args()

    trace = json.load(open(os.path.join(a.run_dir, "trace.json")))
    boxes = read_boxes(os.path.join(a.run_dir, "corridor.sdf"))
    s = [(r["t"], r["truth"][0], r["truth"][1], r["truth"][2]) for r in trace]
    idx = list(range(0, len(s), max(1, a.step)))
    if idx[-1] != len(s) - 1:
        idx.append(len(s) - 1)
    s = [s[i] for i in idx]
    t0 = s[0][0]
    run_s = s[-1][0] - t0
    dur = run_s + HOLD_S

    def key(t):
        return (t - t0) / dur

    key_times = [key(r[0]) for r in s] + [1.0]
    pos = [f"{px(r[1]):.1f} {py(r[2]):.1f}" for r in s]
    pos.append(pos[-1])
    rot = [f"{-math.degrees(r[3]):.2f}" for r in s]
    rot.append(rot[-1])
    kt = ";".join(f"{k:.4f}" for k in key_times)

    # Arc length of the path so the trail is revealed in step with the robot.
    cum = [0.0]
    for q, r in zip(s, s[1:]):
        cum.append(cum[-1] + math.hypot(r[1] - q[1], r[2] - q[2]))
    total = cum[-1] or 1.0
    dash = [f"{1 - c / total:.4f}" for c in cum]
    dash.append(dash[-1])
    path = "M" + " L".join(f"{px(r[1]):.1f} {py(r[2]):.1f}" for r in s)

    w, h = (X1 - X0) * K, (Y1 - Y0) * K
    out = []
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" '
               f'role="img" aria-labelledby="t d">')
    out.append(f"<title id=\"t\">{a.title}</title>")
    out.append('<desc id="d">Top-down replay of a simulated run: the robot drives from the corridor, over the '
               'threshold, to the goal in the play corner past an obstacle; its physical path is drawn as it moves. '
               'Drawn from the recorded poses, not rendered by Gazebo.</desc>')
    out.append("""<style>
:root{--bg:#fafaf8;--fg:#1d1d1b;--mut:#6b6b66;--wall:#8fa3bd;--obs:#d9663a;--thr:#c9a227;--path:#1c6b5a;--goal:#2a7f79;--body:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecece8;--mut:#9a9a94;--wall:#5d7391;--obs:#e0794f;--thr:#c9a227;--path:#4cc3a6;--goal:#4cc3a6;--body:#2a2a28}}
text{font:13px system-ui,-apple-system,Segoe UI,sans-serif;fill:var(--mut);text-anchor:middle}
.cap{font-size:15px;fill:var(--fg);text-anchor:start}
</style>""")
    out.append(f'<rect width="{w:.0f}" height="{h:.0f}" fill="var(--bg)"/>')
    for b in boxes:
        col = "obs" if b["name"] == "obstacle" else "thr" if b["name"].startswith("threshold") else "wall"
        op = 0.45 if b["name"].startswith("threshold_") else 0.9
        out.append(f'<g transform="translate({px(b["x"]):.1f} {py(b["y"]):.1f}) rotate({-math.degrees(b["yaw"]):.2f})">'
                   f'<rect x="{-b["sx"] * K / 2:.1f}" y="{-b["sy"] * K / 2:.1f}" width="{b["sx"] * K:.1f}" '
                   f'height="{b["sy"] * K:.1f}" fill="var(--{col})" fill-opacity="{op}" stroke="var(--{col})"/></g>')
    for x, y, t in ((0.25, -0.45, "corridor"), (2.25, 0.3, "play corner"), (0.8, 0.78, "threshold"),
                    (2.1, 1.72, "obstacle"), (0, -0.12, "start"), (GOAL[0], GOAL[1] + GOAL[2] + 0.1, "goal")):
        out.append(f'<text x="{px(x):.1f}" y="{py(y):.1f}">{t}</text>')
    out.append(f'<circle cx="{px(GOAL[0]):.1f}" cy="{py(GOAL[1]):.1f}" r="{GOAL[2] * K:.1f}" fill="none" '
               f'stroke="var(--goal)" stroke-width="2" stroke-dasharray="4 4"/>')
    out.append(f'<circle cx="{px(0):.1f}" cy="{py(0):.1f}" r="4" fill="var(--mut)"/>')
    # Trail, revealed along its length at the robot's pace.
    out.append(f'<path d="{path}" fill="none" stroke="var(--path)" stroke-width="3" pathLength="1" '
               f'stroke-dasharray="1 1" stroke-dashoffset="1">'
               f'<animate attributeName="stroke-dashoffset" values="{";".join(dash)}" keyTimes="{kt}" '
               f'dur="{dur:.2f}s" repeatCount="indefinite" calcMode="linear"/></path>')
    # Robot: outer group translates, inner group rotates.
    r = BODY_RADIUS * K
    out.append(f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(pos)}" '
               f'keyTimes="{kt}" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="linear"/>'
               f'<g><animateTransform attributeName="transform" type="rotate" values="{";".join(rot)}" '
               f'keyTimes="{kt}" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="linear"/>')
    for sgn in (1, -1):
        out.append(f'<rect x="{-WHEEL_LEN * K / 2:.1f}" y="{-(sgn * WHEEL_Y * K) - WHEEL_W * K / 2:.1f}" '
                   f'width="{WHEEL_LEN * K:.1f}" height="{WHEEL_W * K:.1f}" fill="var(--fg)"/>')
    out.append(f'<circle r="{r:.1f}" fill="var(--body)" stroke="var(--fg)" stroke-width="2"/>'
               f'<line x2="{r:.1f}" stroke="var(--fg)" stroke-width="3"/>'
               f'<circle cx="{0.09 * K:.1f}" r="3" fill="var(--obs)"/></g></g>')
    out.append(f'<text class="cap" x="16" y="26">{a.title}</text>')
    out.append(f'<text class="cap" x="16" y="{h - 14:.0f}" style="font-size:12px;fill:var(--mut)">'
               f'{run_s:.0f} s of simulated time, repeating. Physical path from ground truth.</text>')
    out.append("</svg>")
    path_out = a.out or os.path.join(a.run_dir, "route.svg")
    with open(path_out, "w") as f:
        f.write("\n".join(out) + "\n")
    print(f"{path_out}: {len(s)} keyframes, {run_s:.1f} s run + {HOLD_S:g} s hold, {os.path.getsize(path_out) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
