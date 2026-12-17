#!/usr/bin/env python3
"""Recompute the summary and verdict of one or more probe CSV files (no ROS needed).

    python3 analyze.py results/probe-*.csv [--rate 20]

Use it to apply a newer metric to runs recorded earlier, or to compare several runs side by side.
Also lists the stalls (gaps without any echo longer than --stall-ms) with their time in the run.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe_stats import Sample, evaluate, format_report, summarize  # noqa: E402


def load(path: str) -> list[Sample]:
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out.append(Sample(
                seq=int(r["seq"]),
                t_send_ns=int(r["t_send_ns"]),
                t_recv_ns=int(r["t_recv_ns"]) if r["t_recv_ns"] else None,
                pi_rx_count=int(r["pi_rx_count"] or 0),
                pi_gaps=int(r["pi_gaps"] or 0),
                pi_gap_ns=int(r.get("pi_gap_ns") or 0),  # absent in files from the first probe version
                warmup=r["phase"] == "warmup",
            ))
    return out


def stalls(samples: list[Sample], min_ms: float) -> list[tuple[float, float, float | None]]:
    """(seconds from start, gap in ms, Pi-side arrival gap in ms or None) for each gap between echoes over min_ms.

    The Pi-side gap is the largest time between pings that the Pi measured on its own clock among
    the echoes that arrive when the stall ends. Close to the stall length: the Pi did not receive
    pings either (way up or sender). Close to 50 ms: the pings arrived and the echoes were held up
    (way back).
    """
    m = [s for s in samples if not s.warmup and s.t_recv_ns is not None]
    m.sort(key=lambda s: s.t_recv_ns)
    if not m:
        return []
    t0 = m[0].t_recv_ns
    out = []
    for i, (a, b) in enumerate(zip(m, m[1:]), start=1):
        gap = (b.t_recv_ns - a.t_recv_ns) / 1e6
        if gap <= min_ms:
            continue
        window = [s.pi_gap_ns for s in m[i:] if s.t_recv_ns - b.t_recv_ns <= 200_000_000]
        pi_gap = max(window) / 1e6 if window and max(window) > 0 else None
        out.append(((b.t_recv_ns - t0) / 1e9, gap, pi_gap))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv", nargs="+")
    p.add_argument("--rate", type=float, default=20.0)
    p.add_argument("--stall-ms", type=float, default=250.0)
    args = p.parse_args()
    for path in args.csv:
        samples = load(path)
        s = summarize(samples, args.rate)
        print(f"== {os.path.basename(path)}")
        print(format_report(s, evaluate(s)))
        for t, gap, pi_gap in stalls(samples, args.stall_ms):
            where = "Pi gap n/a" if pi_gap is None else f"Pi saw up to {pi_gap:.0f} ms between pings"
            print(f"  stall: {gap:.0f} ms without an echo, ending at t = {t:.1f} s ({where})")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
