#!/usr/bin/env python3
"""Top-down animation of a recorded phase 1 run, as one self-contained HTML file.

  python3 apps/sim-env/phase1/scripts/viz_route.py apps/sim-env/phase1/results/route-clearance-1
  open apps/sim-env/phase1/results/route-clearance-1/route.html

Reads <run>/trace.json (physical pose "truth" and wheel odometry "odom", about 20 Hz, from the
`route`, `yaw` and `test` runs) and <run>/corridor.sdf (the walls, obstacle and threshold of that run).
Writes <run>/route.html: the robot moving through the world, the physical path (solid) and the
odometry path (dashed), play/pause, a time slider and speed control. Standard library only, no network.

It draws what was recorded. It is not a rendering from Gazebo: the footprint is a 250 mm circle with
two wheels, taken from the model README, and heights, pitch and the lidar are not shown.
"""

import argparse
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

BODY_RADIUS = 0.125      # m, 250 mm diameter body (phase1/README.md)
WHEEL_Y = 0.135          # m, wheel joint centres
WHEEL_LEN, WHEEL_W = 0.10, 0.02
GOAL = (2.12, 1.00, 0.20)  # x, y, radius (arrival criterion in phase1/README.md)


def read_boxes(sdf_path):
    """Static box models of the world as dicts: name, x, y, yaw, sx, sy, height. The floor is skipped."""
    out = []
    for model in ET.parse(sdf_path).getroot().iter("model"):
        name = model.get("name")
        if name in ("floor", "companion", "quillo"):
            continue
        pose = (model.findtext("pose") or "0 0 0 0 0 0").split()
        size = model.find(".//collision/geometry/box/size")
        if size is None or len(pose) < 6:
            continue
        x, y, z, _, _, yaw = map(float, pose[:6])
        sx, sy, sz = map(float, size.text.split())
        out.append({"name": name, "x": x, "y": y, "yaw": yaw, "sx": sx, "sy": sy, "z": z, "sz": sz})
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run_dir", help="a results/<run> folder with trace.json and corridor.sdf")
    p.add_argument("-o", "--out", help="output file (default <run_dir>/route.html)")
    p.add_argument("--title", help="page title (default: 'Route replay: <run folder name>')")
    p.add_argument("--loop", action="store_true",
                   help="start playing at once and restart after a short pause when the run ends")
    a = p.parse_args()

    trace_path = os.path.join(a.run_dir, "trace.json")
    sdf_path = os.path.join(a.run_dir, "corridor.sdf")
    for f in (trace_path, sdf_path):
        if not os.path.exists(f):
            print(f"missing {f}", file=sys.stderr)
            return 1
    trace = json.load(open(trace_path))
    samples = [[round(s["t"], 3), round(s["truth"][0], 4), round(s["truth"][1], 4), round(s["truth"][2], 4),
                round(s["odom"][0], 4), round(s["odom"][1], 4), round(s["odom"][2], 4),
                round(s.get("pitch", 0.0), 4)] for s in trace]
    data = {
        "name": os.path.basename(os.path.normpath(a.run_dir)),
        "title": a.title,
        "loop": a.loop,
        "boxes": read_boxes(sdf_path),
        "samples": samples,
        "goal": GOAL,
        "robot": {"r": BODY_RADIUS, "wy": WHEEL_Y, "wl": WHEEL_LEN, "ww": WHEEL_W},
    }
    html = TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    out = a.out or os.path.join(a.run_dir, "route.html")
    with open(out, "w") as f:
        f.write(html)
    t_end = samples[-1][0]
    print(f"{out}: {len(samples)} samples, {t_end:.1f} s, {len(data['boxes'])} world boxes")
    return 0


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Route replay</title>
<style>
:root{--bg:#fafaf8;--fg:#1d1d1b;--mut:#6b6b66;--wall:#8fa3bd;--obs:#d9663a;--thr:#c9a227;--path:#1c6b5a;--odo:#8a5ab5;--goal:#2a7f79;--body:#fff;--line:#1d1d1b;--panel:#fff;--bd:#d6d6d0}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecece8;--mut:#9a9a94;--wall:#5d7391;--obs:#e0794f;--thr:#c9a227;--path:#4cc3a6;--odo:#b48adb;--goal:#4cc3a6;--body:#2a2a28;--line:#ecece8;--panel:#1f1f1d;--bd:#3a3a37}}
*{box-sizing:border-box}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:980px;margin:0 auto}
h1{font-size:18px;margin:0 0 4px}
p.sub{margin:0 0 12px;color:var(--mut)}
.card{background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:10px}
svg{width:100%;height:auto;display:block}
.ctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:10px}
button,select{font:inherit;color:var(--fg);background:var(--panel);border:1px solid var(--bd);border-radius:8px;padding:6px 12px;cursor:pointer}
input[type=range]{flex:1;min-width:160px}
.read{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-top:10px}
.read div{background:var(--bg);border:1px solid var(--bd);border-radius:8px;padding:6px 10px}
.read b{display:block;font-size:12px;font-weight:600;color:var(--mut)}
.read span{font-variant-numeric:tabular-nums}
.legend{display:flex;flex-wrap:wrap;gap:14px;margin-top:8px;color:var(--mut);font-size:13px}
.legend i{display:inline-block;width:22px;height:0;border-top:3px solid;vertical-align:middle;margin-right:6px}
</style></head><body><main>
<h1 id="title">Route replay</h1>
<p class="sub">Top-down replay of a recorded run: physical pose (solid) and wheel odometry (dashed). Drawn from the trace, not rendered by Gazebo.</p>
<div class="card"><svg id="svg" role="img" aria-label="Top-down view of the corridor, play corner and the robot path"></svg>
<div class="ctl"><button id="play">Pause</button>
<input id="seek" type="range" min="0" max="0" value="0" aria-label="Time">
<label>Speed <select id="speed"><option>0.5</option><option selected>1</option><option>2</option><option>4</option></select>x</label></div>
<div class="read">
<div><b>Time</b><span id="rt"></span></div>
<div><b>Physical x, y (m)</b><span id="rp"></span></div>
<div><b>Physical heading (deg)</b><span id="rh"></span></div>
<div><b>Odometry minus physical (mm)</b><span id="rd"></span></div>
<div><b>Pitch (deg)</b><span id="rpi"></span></div>
<div><b>Distance to goal (m)</b><span id="rg"></span></div></div>
<div class="legend"><span><i style="border-color:var(--path)"></i>physical path</span>
<span><i style="border-color:var(--odo);border-top-style:dashed"></i>odometry path</span>
<span><i style="border-color:var(--goal)"></i>goal area</span>
<span><i style="border-color:var(--obs)"></i>obstacle</span>
<span><i style="border-color:var(--thr)"></i>threshold and ramps</span></div></div>
</main>
<script>
const D=__DATA__;
const T=D.title||('Route replay: '+D.name);
document.getElementById('title').textContent=T;document.title=T;
const S=D.samples,NS='http://www.w3.org/2000/svg',svg=document.getElementById('svg');
const X0=-1.25,X1=3.35,Y0=-0.85,Y1=2.85,K=200;
svg.setAttribute('viewBox',`0 0 ${(X1-X0)*K} ${(Y1-Y0)*K}`);
const px=x=>(x-X0)*K,py=y=>(Y1-y)*K;
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);return e}
const css=n=>`var(--${n})`;
// world
for(const b of D.boxes){
  const col=b.name==='obstacle'?'obs':b.name.startsWith('threshold')?'thr':'wall';
  const g=el('g',{transform:`translate(${px(b.x)} ${py(b.y)}) rotate(${-b.yaw*180/Math.PI})`});
  el('rect',{x:-b.sx*K/2,y:-b.sy*K/2,width:b.sx*K,height:b.sy*K,fill:css(col),'fill-opacity':b.name.startsWith('threshold_')?0.45:0.9,stroke:css(col)},g);
}
const label=(x,y,t)=>{const e=el('text',{x:px(x),y:py(y),fill:css('mut'),'font-size':13,'text-anchor':'middle'});e.textContent=t};
label(0.25,-0.45,'corridor');label(2.25,0.3,'play corner');label(0.8,0.78,'threshold');label(2.1,1.72,'obstacle');
el('circle',{cx:px(0),cy:py(0),r:4,fill:css('mut')});label(0,-0.12,'start');
el('circle',{cx:px(D.goal[0]),cy:py(D.goal[1]),r:D.goal[2]*K,fill:'none',stroke:css('goal'),'stroke-width':2,'stroke-dasharray':'4 4'});
label(D.goal[0],D.goal[1]+D.goal[2]+0.1,'goal');
const odo=el('polyline',{fill:'none',stroke:css('odo'),'stroke-width':2.5,'stroke-dasharray':'6 5'});
const path=el('polyline',{fill:'none',stroke:css('path'),'stroke-width':3});
// robot
const R=D.robot,rob=el('g',{});
for(const s of [1,-1])el('rect',{x:-R.wl*K/2,y:-(s*R.wy*K)-R.ww*K/2,width:R.wl*K,height:R.ww*K,fill:css('line')},rob);
el('circle',{cx:0,cy:0,r:R.r*K,fill:css('body'),stroke:css('line'),'stroke-width':2},rob);
el('line',{x1:0,y1:0,x2:R.r*K,y2:0,stroke:css('line'),'stroke-width':3},rob);
el('circle',{cx:0.09*K,cy:0,r:3,fill:css('obs')},rob);
// state
const seek=document.getElementById('seek'),play=document.getElementById('play'),speed=document.getElementById('speed');
seek.max=S.length-1;let i=0,playing=true,last=null,acc=0;
const f=(v,n)=>v.toFixed(n);
function draw(){
  const s=S[i];
  path.setAttribute('points',S.slice(0,i+1).map(r=>px(r[1])+','+py(r[2])).join(' '));
  odo.setAttribute('points',S.slice(0,i+1).map(r=>px(r[4])+','+py(r[5])).join(' '));
  rob.setAttribute('transform',`translate(${px(s[1])} ${py(s[2])}) rotate(${-s[3]*180/Math.PI})`);
  rt.textContent=f(s[0],2)+' s';rp.textContent=f(s[1],3)+', '+f(s[2],3);
  rh.textContent=f(s[3]*180/Math.PI,1);
  rd.textContent=f((s[4]-s[1])*1000,1)+', '+f((s[5]-s[2])*1000,1);
  rpi.textContent=f(s[7]*180/Math.PI,1);
  rg.textContent=f(Math.hypot(s[1]-D.goal[0],s[2]-D.goal[1]),3);
  seek.value=i;
}
const rt=document.getElementById('rt'),rp=document.getElementById('rp'),rh=document.getElementById('rh'),
rd=document.getElementById('rd'),rpi=document.getElementById('rpi'),rg=document.getElementById('rg');
function tick(ts){
  if(playing){
    if(last!==null){acc+=(ts-last)/1000*parseFloat(speed.value);
      while(i<S.length-1&&S[i+1][0]-S[0][0]<=S[i][0]-S[0][0]+acc){acc-=S[i+1][0]-S[i][0];i++}
      if(i>=S.length-1){playing=false;play.textContent='Replay';
        if(D.loop)setTimeout(()=>{i=0;acc=0;last=null;playing=true;play.textContent='Pause'},1800)}}
    last=ts;draw();
  }
  requestAnimationFrame(tick);
}
play.onclick=()=>{if(i>=S.length-1){i=0;acc=0}playing=!playing;last=null;play.textContent=playing?'Pause':'Play';draw()};
seek.oninput=()=>{i=parseInt(seek.value);acc=0;draw()};
draw();requestAnimationFrame(tick);
</script></body></html>
"""

if __name__ == "__main__":
    sys.exit(main())
