"""Append closure evidence, preserving every attempt and all historical sections."""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
rows=json.loads((RESULTS/'closure-journal.json').read_text())
cpu=json.loads((RESULTS/'closure-cpu-summary.json').read_text())
report=lambda r:json.loads((RESULTS/r['label']/(r['mode']+'.json')).read_text())
fmt=lambda v:'—' if v is None else f'{v:.3f}'
valid=[r for r in rows if r['case']=='online-staged' and r['timing_valid'] and r['passed']]
assert len(valid)==3
text='''
<!-- phase1-closure-results -->
<a id="phase1-closure-results"></a>

## Final-gate regression and simultaneous Nav2/SLAM, 20 December 2026

These two closing checks use the **unchanged final gate code**, option B, and
unchanged base, corridor, watchdog, collision thresholds and Nav2/AMCL/SLAM
parameter files. Colima was running when checked first. It remained at **4
vCPUs / 8,308,363,264 bytes**, without restart, resize or priority/affinity changes.
Every runtime container used `--network none`; no packages, hardware or internet
were used. No unrelated workload was launched by this task. Background Mac work
was not controlled or sampled, so host scheduling causes of RTF failures are not
established. Only test harness, launch selection and CPU instrumentation changed.

### Step 1: final gate on ground truth, every attempt

`gateclean` is a new wiring-only profile: no imperfections and zero configured
replay delay, with the existing host/robot bundle path retained to exercise the
gate. It does not modify the nominal base, world or thresholds. The flat-ground
harness uses the existing 20 s zero hold, 2 s forward/reverse/turn and stop
segments. Commands go through host stamping, unchanged replay, the final B gate,
the unchanged local collision monitor and the final receipt watchdog. The
operator fixtures issue explicit synthetic active goal IDs, like the existing
obstacle approach; this does not add a production re-arm API. Nav2/AMCL are active
but idle during these manual fixtures so the original managed collision monitor
remains active. Exclusive publishers for all three safety-chain topics are
checked before motion. No operator command publishes directly to `/cmd_vel`.

The navigation regression uses the original (2.12, 1.0, pi/2) goal and saved map,
with AMCL. The 1 and 1.75 s outage profiles retain the existing imperfections,
50 ms each-way delay and FIFO hold. The obstacle trial uses the unchanged
measured-baseline profile and persistent 0.10 m/s approach. Goal acceptance alone
is not success: action success and ground-truth distance <0.20 m / heading error
<0.15 rad are required. No ground truth is fed back to planning or localisation.

| Attempt | Physical checks | Goal error m | RTF / min complete 10 s | Timing valid | Outcome |
|---|---|---|---|---|---|
'''
for r in rows:
    if r['step']!=1:continue
    d=report(r)
    detail=f"{sum(c['pass'] for c in d['checks'])}/{len(d['checks'])} checks" if 'checks' in d else ('arrival + obstacle STOP' if r['mode']=='obstacle' else 'corner arrival')
    text+=f"| {r['label']} | {detail} | {fmt(d.get('goal_distance_m'))} | {fmt(r['rtf'])} / {fmt(r['min_window'])} | {r['timing_valid']} | {'pass' if r['passed'] else d.get('error')} |\n"
text+='''
All **14 trials passed on their first attempts**, with no timing-invalid attempt.
The route and each outage length had 3/3 physical arrivals. Route goal errors
were **0.111–0.118 m**, 1 s outage errors **0.108–0.125 m**, and 1.75 s errors
**0.119–0.124 m**. The lowest complete window was 0.958268 (flat-ground trial).
The new-goal fixture had fewer than ten measured seconds: its minimum window is
shown as unavailable, not invented or classified as a window pass. Its overall
RTF was 0.988315; every complete 10 s window in the other trials met 0.95.

Flat-ground travel was **+0.350450 / −0.352699 m**, the turn was **0.963175 rad**,
and the final zero hold had **0 m measured drift**. The obstacle trial emitted
local collision-monitor STOP with **0.246393 m conservative clearance**,
**0 m final-second drift** and an **unexpired watchdog**.

In the new-goal-during-motion fixture, the gate sent zero about **0.952 ms** after
the test published the new goal (receipt-observer timing, not a hard deadline).
Ground truth recorded **13.650 mm braking travel**, then **0 m drift** during
the one-second settled hold. Four fresh commands kept the gate stopped; the fifth
released it and a further second of requests moved the robot **91.706 mm**.
This tests the real base dynamics downstream of the final gate, not only state
variables. The new goal is a synthetic operator fixture; replacement of an
executing NavigateToPose action was not exercised.

Interrupted recovery began after a real expiry, admitted two fresh recovery
candidates, then received a duplicate through replay. It reset the streak to
zero. After **2.1 s without commands**, continued same-goal commands stayed
latched with **0 m settled hold drift** and no increase in admitted commands.
An explicit new goal plus five fresh commands rearmed it; resumed physical travel
was **88.783 mm** over the following request interval. An additional simulation
fixture verified nonplanar, nonfinite, over-limit and malformed-envelope inputs:
all stopped and latched the gate, with **0 m settled hold drift** for each, and
valid commands rearmed only after an explicit new goal. These observations close
the previously unit/ROS-only final-hardening paths for these tested inputs.

### Step 2: Nav2 and online SLAM together, every attempt

The installed `nav2_bringup/launch/bringup_launch.py` selects SLAM bringup instead
of `localization_launch.py` when SLAM is enabled. Its `slam_launch.py` uses SLAM
Toolbox for `/map` and localisation; the stock file chooses the synchronous
launcher. This experiment retains the repository's already documented
**`slam_toolbox online_async_launch.py`**, with the **unchanged** `config/slam.yaml`
(`mode: mapping`, `map_frame: map`, `odom_frame: odom`, `base_footprint`, `/scan`,
simulation time). It follows the same map/TF ownership contract with the existing
async mapper, rather than retuning it or switching algorithm settings.

`PHASE1_ONLINE_SLAM=1` omits AMCL and the saved-map server from the existing
noncomposed navigation launch and lifecycle list. **SLAM replaces AMCL as the
sole source of `map -> odom`**, and publishes the live `/map` consumed by Nav2's
unchanged static costmap layer. Robot odometry still supplies
`odom -> base_footprint`; link decoding supplies host sensor/robot TF topics.
The tests require an active SLAM lifecycle, a received map, map->odom, only
`slam_toolbox` publishing `/map`, and no AMCL or map-server node. Startup, map
updates, goal IDs and clocks are not supplied by ground truth. The generic runner
still mounts the saved-map folder, but this mode launches no consumer of it.
The B gate and local collision monitor/watchdog stay in the command chain.

**Approach 1, retained failure:** submitting the occluded corner goal immediately
to the fresh online map failed planning. All three attempts activated SLAM/Nav2,
but the map stayed at **983 known cells** and the robot did not traverse the
corridor. Recovery rotation is not a successful combined route benchmark. One
attempt was timing-valid, two were invalid. The sequential runner had already
started a replacement while the problem was diagnosed. It was interrupted to
prevent further repeats; the in-flight Docker trial was allowed to finish, its
exit 1 observed with `docker wait`, and its complete report was added to the
journal. Nothing was discarded or overwritten. These three trials belong to
one unsuccessful map-coverage setup, not three different tuning approaches.

**Approach 2, successful:** Nav2 first navigates to a fixed visible-corridor goal
**(1.6, 0, 0)**, waits for a new online map update, then navigates to the original
corner goal **(2.12, 1.0, pi/2)**. The staging position is a fixed synthetic test
input, not ground-truth steering. It lets SLAM observe the occluded corner during
autonomous travel. No manual mapping pass, saved occupancy-map injection, prior
pose graph, AMCL, base change or planner retuning was used. This is a staged
online-mapping route, not a successful direct-to-unseen-corner experiment.
Successful maps grew from 983 to over 3,100 known cells while both stacks were
active. The staging and final arrivals are independently checked on ground truth.
Two setup approaches were used; no third approach was needed.

CPU is sampled from each Linux PID/start-time's user+system ticks every second.
One core means one CPU second per wall second. For each leg, only complete
sampling intervals entirely inside its NavigateToPose submission/result window
count. CPU means are weighted by actual interval duration; the wait for map
publication between legs, readiness, startup and final settling are excluded.
Group peaks sum processes in the **same observed interval**, then take the maximum;
combined peaks are not the sum of separate component maxima. All of these figures
come from the concurrent runs, not addition of the historical separate results.
RTF still covers the full measured trial and all its complete 10 s windows,
including the inter-leg map wait. Peaks are about-one-second samples, not
instantaneous worst-case demand. Invalid trials retain CPU evidence but are
excluded from the successful timing-valid ranges below.

| Attempt | Route arrival | Goal error m | Nav2 mean / peak cores | SLAM mean / peak cores | Combined mean / peak cores | Samples / seconds | RTF / min 10 s | Timing valid |
|---|---|---|---|---|---|---|---|---|
'''
for r in rows:
    if r['step']!=2:continue
    d=report(r);c=cpu[r['label']]
    pair=lambda key:f"{fmt(c['groups'][key]['mean_cores'])} / {fmt(c['groups'][key]['peak_1s_cores'])}" if c else '—'
    text+=f"| {r['label']} | {r['passed']} | {fmt(d.get('goal_distance_m'))} | {pair('nav2')} | {pair('slam')} | {pair('nav2_plus_slam')} | {c['samples']} / {c['seconds_sampled']:.3f} | {fmt(r['rtf'])} / {fmt(r['min_window'])} | {r['timing_valid']} |\n"
text+='''
Step 2 retained **9 attempts: 4 timing-valid and 5 invalid**. One timing-valid
attempt is a planning failure from approach 1. The successful staged setup has
**3/3 timing-valid arrivals**, using **6 attempts** (three additional invalid
physical arrivals). Repetition 2 needed two timing attempts; repetition 3 needed
three. No slot exceeded three attempts. Valid staged goal errors were
**0.105042 / 0.104318 / 0.096708 m**. The staged benchmark required about 21–22 s
of active goal intervals; its CPU sample windows cover **19.120 / 19.128 /
20.170 s**. It is not the same goal schedule as the historical one-goal AMCL run.

**Per-process CPU for the three timing-valid successful runs**, in order
`close-s2-online-staged-r1-a1`, `r2-a2`, `r3-a3`. Each value is mean / sampled peak
cores; Nav2 includes its local collision-monitor process to preserve the
historical group definition. Detailed **per-PID and per-group CPU for every
navigation attempt**, including failures/invalid timing and all auxiliary
processes, is saved as `results/LABEL/closure-cpu.json` and `closure-cpu.md`.

| Process | Group | Run 1 mean / peak | Run 2 mean / peak | Run 3 mean / peak |
|---|---|---|---|---|
'''
names=sorted({Path(p['exe']).name for r in valid for p in cpu[r['label']]['processes'] if p['group'] in ('nav2','slam')})
for name in names:
    ps=[next(p for p in cpu[r['label']]['processes'] if Path(p['exe']).name==name) for r in valid]
    text+=f"| {name} | {ps[0]['group']} | "+' | '.join(f"{p['mean_cores']:.3f} / {p['peak_1s_cores']:.3f}" for p in ps)+' |\n'
text+='''
Group accounting for the same three valid runs (all rows use the same sampled
intervals; nested totals overlap and must not be added again):

| Group | Run 1 mean / peak cores | Run 2 mean / peak cores | Run 3 mean / peak cores |
|---|---|---|---|
'''
for group in cpu[valid[0]['label']]['groups']:
    text+='| '+group+' | '+' | '.join(f"{cpu[r['label']]['groups'][group]['mean_cores']:.3f} / {cpu[r['label']]['groups'][group]['peak_1s_cores']:.3f}" for r in valid)+' |\n'
text+='''
The monitor's sampled zero supervisor CPU is below tick resolution, not proof
that it has no overhead. `link_io` includes host and robot wrapper processes;
`other` includes the router, state publisher and launch/shell processes. CPU
metadata includes PID and start ticks so different processes are not conflated.

### Comparison and what variant T needs

The recorded separate figures were Nav2 with AMCL about **0.8 cores**, and
SLAM-only manual mapping **0.07693 mean / 0.09991 peak cores**. This session's
three AMCL regression routes measured **0.786–0.809 mean Nav2 cores**, with peaks
**0.835–0.864**. The simultaneous setup measured **0.667–0.736 mean Nav2 cores**
(without AMCL/map server), **0.065–0.070 mean SLAM cores**, and an actual concurrent
**0.732–0.807 mean / up to 0.913 sampled peak combined cores**. It would be
incorrect to claim 0.88 cores by adding the historical figures: AMCL has been
replaced, the map grows online, the route has a staging goal and the sampling
windows differ. Nor do these small samples demonstrate a performance improvement
from SLAM. AMCL and online SLAM simultaneously publishing map->odom was not tested.

`host_navigation` excludes the robot-side collision monitor from Nav2 and adds
concurrent SLAM. Its measured subtotal was **0.669–0.735 mean cores**, with a
largest sampled peak of **0.843 cores**. It excludes transport wrappers, OS work,
voice, LLM, memory/perception and future head work, so it is **not the entire
production host budget**. For variant T, the host must sustain at least this
navigation workload with additional burst and scheduling margin; a budget near
one modern core for these functions is only an order-of-magnitude planning
baseline, not a validated one-core allocation. Keep parallel capacity and
separately measure the conversational/perception workloads before sizing a host.
These Mac/VM core seconds cannot be converted into Pi/Jetson core counts.

For this complete Gazebo/test bench, all measured processes together consumed
**3.082–3.203 mean cores**, peaking at **3.284 cores** in a complete CPU sample,
on the **4-vCPU, 8.31 GB VM**. Gazebo alone used 0.452–0.468 mean cores and the
synthetic test driver 0.829–0.859, so the full simulation demand must not be
assigned to the physical variant-T host. Minimum available guest memory was
**6,483,552 KiB**, with **0 KiB swap used** in valid navigation samples. There
was nominal aggregate CPU headroom, but three of six staged attempts still
failed the RTF rule; this does not prove a guaranteed latency margin, explain
host scheduling or validate subsecond deadlines. No resize comparison was run.

The data support keeping T as the current design candidate for this short 2D
scope, conditional on real-link and full host-workload measurements. They do not
justify selecting M or E from these CPU numbers alone, establish performance on
an SBC, or measure any benefit of CUDA. No hardware decision or purchase is made.

### Commands, retained artifacts and remaining limits

Commands ran from the repository root:

```bash
colima status
# Offline installed launch-file inspection, using docker run --rm --network none:
# nav2_bringup/launch/{bringup_launch,slam_launch}.py
# slam_toolbox/launch/online_async_launch.py
python3 apps/sim-env/phase1/scripts/run_closure.py 1
python3 apps/sim-env/phase1/scripts/run_closure.py 2
# The initial step-2 runner was interrupted after repeated incomplete-map failures:
pgrep -fl 'run_closure.py 2'
kill -INT 4138
docker wait 7b18fc1e0ecf
# After adding only the fixed staging-goal test input:
python3 apps/sim-env/phase1/scripts/run_closure.py 2 --rep 1
python3 apps/sim-env/phase1/scripts/run_closure.py 2
python3 apps/sim-env/phase1/scripts/summarize_closure.py
python3 apps/sim-env/phase1/scripts/report_closure.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker info --format 'VM CPUs={{.NCPU}} memory_bytes={{.MemTotal}}'
docker ps --format '{{.Names}} {{.Status}}'
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

The runner expands each row to `bash apps/sim-env/phase1/run.sh MODE LABEL
mapping-1 PROFILE SEED`, with `PHASE1_GATE=B`, `PHASE1_RTF_POLICY=report`, the
operator fixture selected by `PHASE1_GATE_CASE`, and `PHASE1_ONLINE_SLAM=0/1`
for the two steps. The first step-2 invocation was the unmodified direct-goal
harness; its existing reports are retained as a distinct failed setup. The later
invocations select `online-staged`; valid slots are kept and only invalid timing
slots retried. The interrupted runner's final worker finished normally with exit
1 and its report was recovered into the journal; no partial trial was marked as
success. Raw unrounded values, every attempt and setup identity are under ignored
`results/closure-journal.json`. Overall RTF and every **complete 10 s wall-time
window** must each be >=0.95; displayed rounding never changes that decision.
No observed complete-window violation was silently accepted. No valid behavioral
failure was rerun with the same setup to select a better outcome.

Raw logs, clock/ground-truth samples, CPU process/thread records, map sizes,
lifecycle activation polls and admission decisions are in the individual result
folders. `summarize_closure.py` produces `closure-cpu-summary.json` and per-run
CPU tables; the report generator preserves earlier historical README sections.
All results remain unstaged. Protected hashes confirm the base, world, watchdog,
final gate/policy and parameter files, replay/traces, ros2-link Dockerfile and
platform safety documents were unchanged. `docs/README.md` was unchanged by this
task. The unrelated audio example changed outside this task during the session;
it was neither edited, restored nor staged here. Python AST, shell syntax,
whitespace and report consistency checks were run. The existing image remained
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`,
and final Docker inspection found no running containers. No commit/push occurred.

Still unverified: a successful direct route to an unseen corner from an empty
SLAM map; a long-window RTF measurement for the short new-goal fixture; longer or
larger maps, loop-closure bursts and map accuracy; a real NavigateToPose goal
replacement during motion; simultaneous mapping under outages; voice/LLM/
perception concurrency; isolated causes of timing failures; hardware deadlines,
real clocks/QoS/asymmetric links and translation to Pi/Jetson CPU. The earlier
missing third valid B/0.3 s release slot and short-hold stale-only causal
attribution were not rerun or closed by this task. These tests are evidence for
the two requested simulation closing checks, not a hardware safety proof or an
automatic block-A purchase approval. Work stops after **step 2**.
'''
parser=argparse.ArgumentParser();parser.add_argument('--readme',action='store_true');args=parser.parse_args()
if args.readme:
    path=ROOT/'README.md'
    old=path.read_text().split('\n<!-- phase1-closure-results -->')[0]
    path.write_text(old+text)
(RESULTS/'closure-report.md').write_text(text)
print('Reported',len(rows),'attempts and',len(valid),'successful timing-valid simultaneous runs')
