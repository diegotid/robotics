#!/usr/bin/env python3
"""Rev A screening calculations (not a simulation or a release test).
Run with optional updated --masses CSV / measured support coordinates.
The CSV contains estimated xyz centroids, grams and evidence; no measured values are invented.
"""
import argparse, csv, math
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--masses', type=Path, default=Path(__file__).with_name('masses.csv'))
p.add_argument('--axle', type=float, default=25)
p.add_argument('--caster', type=float, default=-65)
p.add_argument('--track', type=float, default=150)
p.add_argument('--wheel', type=float, default=65)
a = p.parse_args()
rows = list(csv.DictReader(a.masses.open()))
M = sum(float(r['mass_g']) for r in rows)
assert M > 0 and a.axle > a.caster and a.track > 0 and a.wheel > 0
x, y, h = [sum(float(r['mass_g'])*float(r[k]) for r in rows)/M for k in ('x_mm','y_mm','z_mm')]
print(f'M = {M/1000:.3f} kg; CG ({x:.2f}, {y:.2f}, {h:.2f}) mm')
for ax, ca, tr in [(a.axle,a.caster,a.track), (15,-55,135), (35,-75,165)]:
    length, half = ax-ca,tr/2
    front = ax-x
    edges = [(half*(x-ca) - sign*length*y)/math.hypot(length,half) for sign in (-1,1)]
    caster = front/length
    left = (1-caster)/2 + y/tr
    right = (1-caster)/2 - y/tr
    d = min(front,*edges)
    print(f'Geometry axle {ax}, caster {ca}, track {tr}: margins {front:.1f}, {edges[0]:.1f}, {edges[1]:.1f} mm; min tip {math.degrees(math.atan2(d,h)):.1f} deg; reactions L/R/caster {left*M*0.00981:.2f}/{right*M*0.00981:.2f}/{caster*M*0.00981:.2f} N; high contact force at 229 mm = {M*0.00981*d/229:.2f} N; horizontal CG inside={d>0}')
    if (ax,ca,tr)==(a.axle,a.caster,a.track):
        print(f'  max front decel theoretical {9.81*front/h:.2f} m/s²; downward force at button x77 = {M*0.00981*front/(77-ax):.2f} N' if ax<77 else '  button not ahead of axle')
for v in (.05,.20,.25,.30):
    rpm = 60*v/(math.pi*a.wheel/1000)
    print(f'{v:.2f} m/s: {rpm:.2f} rpm; {rpm/60*20:.2f} ticks/s if 20 per wheel rev')
for crr in (.03,.08):
    F = crr*M/1000*9.81
    T = F*a.wheel/1000/4
    print(f'Crr {crr}: rolling drag {F:.3f} N, torque per wheel {T:.4f} Nm = {T/.0980665:.3f} kgf cm; incl a=.3 m/s² {(T+M/1000*.3*a.wheel/1000/4)/.0980665:.3f} kgf cm')
for hcam,pitch in ((129,30),(197,15),(197,10),(197,5)):
    for vfov in (40,44,50,60):
        beta=vfov/2
        df = hcam/math.tan(math.radians(beta-pitch)) if beta>pitch else None
        face = (1600-hcam)/math.tan(math.radians(beta+pitch))
        print(f'h={hcam}, pitch={pitch}, vFOV={vfov}: floor={df/1000:.2f} m' if df is not None else f'h={hcam}, pitch={pitch}, vFOV={vfov}: NO FLOOR',f'; face centre 1.6 m beyond {face/1000:.2f} m')
