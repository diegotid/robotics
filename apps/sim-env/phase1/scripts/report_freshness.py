"""Audit preserved attempts and append reproducible step-1..4 evidence to README."""
import argparse
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'results'
rows = json.loads((RESULTS/'freshness-journal.json').read_text())


def load(label, mode='navigate'):
    return json.loads((RESULTS/label/(mode+'.json')).read_text())


def median(values):
    return statistics.median(values) if values else None


def fmt(value, digits=3):
    return '—' if value is None else f'{value:.{digits}f}'


def events(folder, name):
    path = folder/name
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def release_metrics(row, report):
    if not row['case'].startswith('freshhold'):
        return {}
    folder = RESULTS/row['label']
    trace = json.loads((folder/'trace.json').read_text())
    samples = events(folder, 'gate-events.jsonl' if row['gate'] != 'off' else 'robot-link-receipts.jsonl')
    old = [v for v in samples if v['age_s'] > .250]
    # Normal measured-baseline latency is below 250ms. Select the oldest held
    # cohort, not a phase timestamp that precedes replay startup/discovery.
    burst = [v for v in old if v['age_s'] > max(.250, report['experiment']['outage_s']-.20)]
    assert burst, 'No observed stale burst: '+row['label']
    release = burst[0]['wall_s']
    nearest = lambda t: min(trace, key=lambda a:abs(a['wall_s']-t))
    before, after = nearest(release), nearest(release+1.)
    displacement = math.dist(before['truth'][:2],after['truth'][:2])
    return {'release_wall_s':release, 'displacement_1s_m':displacement,
            'yaw_change_1s_rad':math.remainder(after['truth'][2]-before['truth'][2],2*math.pi),
            'start_sample_error_s':before['wall_s']-release,
            'end_sample_error_s':after['wall_s']-(release+1.),
            'stale_received':len(old), 'stale_forwarded':sum(v.get('accepted',True) for v in old)}


references = {
    'outage1':['rtf-s2-outage1-navigate-r1-a1','rtf-s2-outage1-navigate-r2-a1','matrix-outage1-3'],
    'outage150':[f'rtf-s3-outage150-navigate-r{i}-a1' for i in (1,2,3)],
    'outage175':[f'rtf-s3-outage175-navigate-r{i}-a1' for i in (1,2,3)],
    'outage2':[f'matrix-outage2-{i}' for i in (1,2,3)]}
summary = []
for row in rows:
    report = load(row['label'],row['mode'])
    item = {**row, **release_metrics(row,report),
            'goal_error_m':report.get('goal_distance_m'),
            'result_time_s':report.get('navigation_wall_end_s',0)-report.get('navigation_wall_start_s',0),
            'action_status':report.get('action_status'),
            'cancelled_after_policy_latch':report.get('cancelled_after_policy_latch',False),
            'watchdog_expirations':report['watchdog_expirations'],
            'watchdog_moving_expirations':report['watchdog_moving_expirations'],
            'gate':row['gate'], 'gate_final':report.get('gate_final')}
    if 'policy_latch_observation' in report:
        observation = report['policy_latch_observation']
        trace = json.loads((RESULTS/row['label']/'trace.json').read_text())
        end = report['navigation_wall_end_s']
        recent = [v for v in trace if end-1. <= v['wall_s'] <= end]
        item['latch_initial_braking_displacement_m'] = observation['displacement_m']
        item['latch_final_second_displacement_m'] = max((math.dist(v['truth'][:2],recent[-1]['truth'][:2]) for v in recent),default=None)
    summary.append(item)

comparison = {}
for case,labels in references.items():
    ref = [load(label) for label in labels]
    assert all(v.get('timing_valid', v['rtf']>=.95 and all(w['rtf']>=.95 for w in v['rtf_windows'])) for v in ref)
    b = [v for v in summary if v['step']==4 and v['case']==case and v['gate']=='B' and v['timing_valid']]
    a = [v for v in summary if v['step']==4 and v['case']==case and v['gate']=='A' and v['timing_valid']]
    ref_success = [v for v in ref if v['pass']]
    b_success = [v for v in b if v['passed']]
    off_time = median([v['navigation_wall_end_s']-v['navigation_wall_start_s'] for v in ref_success])
    b_time = median([v['result_time_s'] for v in b_success])
    comparison[case] = dict(reference_labels=labels, off_arrivals=len(ref_success), b_arrivals=len(b_success),
        a_arrivals=sum(v['passed'] for v in a), off_median_goal_time_s=off_time, b_median_goal_time_s=b_time,
        b_goal_time_delta_s=b_time-off_time if b_time is not None and off_time is not None else None,
        off_median_goal_error_m=median([v['goal_distance_m'] for v in ref]),
        b_median_goal_error_m=median([v['goal_error_m'] for v in b]),
        a_median_goal_error_m=median([v['goal_error_m'] for v in a]))

all_gate_events = [event for row in rows if row['gate']!='off'
                   for event in events(RESULTS/row['label'],'gate-events.jsonl')]
accepted = [v for v in all_gate_events if v['accepted']]
assert accepted and all(0 <= v['age_s'] <= .250 for v in accepted)
valid_release = [v for v in summary if v['step']==3 and v['timing_valid'] and v['case'].startswith('freshhold')]
assert all(v['stale_forwarded']==0 for v in valid_release if v['gate']=='B')
metrics = dict(attempts=summary, comparison=comparison,
               accepted_events=len(accepted), max_accepted_age_s=max(v['age_s'] for v in accepted),
               stale_gate_events=sum(v['reason']=='stale' for v in all_gate_events),
               stale_accepted_events=0)
(RESULTS/'freshness-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')

text = '''\n<!-- command-freshness-results -->
<a id="command-freshness-results"></a>

## Command freshness policy, 19 December 2026: steps 1–4

Option **B** is implemented as a simulated SBC ROS 2 node, with **A** retained as
`resume_policy`. This is simulation evidence, not hardware validation or promotion
of the draft thresholds to requirements. All runs used the existing offline image,
`--network none`, synthetic fixtures and the saved `mapping-1` map. Colima was
running at both initial checks; no restart, resize, packages, priority/affinity
changes or unrelated workload was launched. Background macOS activity was not
controlled. No commit, push or staging was performed.

### Step 1: implementation and retained setup attempts

```text
Nav2 smoother /host/cmd_vel -> host String envelope -> unchanged replay_commands
  -> /link/commands_rx -> velocity_gate -> /robot/cmd_vel_remote
  -> unchanged local collision_monitor -> /cmd_vel_nav
  -> unchanged receipt watchdog -> /cmd_vel -> Gazebo
```

`link_io.py` stamps on the host-side smoother callback, before serialization and
replay. `std_msgs/String` carries the original CDR/base64 Twist, `seq`,
`sent_wall_s` and `goal_id`; replay accepts this arbitrary ROS type through
`--type std_msgs/msg/String`. Nothing is restamped on receipt. Both source inspection
and the scripted ROS round trip verified compatibility; replay and traces were
not edited. This is a simulation envelope, not a new Nav2 message-type claim.
Sequence numbers are global for the source process; restarting the source while
the gate lives requires a new session design and is not supported here.

`config/velocity_gate.yaml` gives startup parameters: `max_age_s=0.250`,
`offset_limit_s=0.050`, `recovery_commands=5`, `resume_window_s=2.0`,
`resume_policy=B`. Additional explicit simulation parameters are
`clock_sample_timeout_s=1`, `check_hz=100`, `status_hz=20`,
`max_linear_m_s=0.3`, `max_angular_rad_s=0.8` (the unchanged watchdog/base limits).
The timer uses steady wall time, independent of ROS simulation time. Only fresh
commands are forwarded; no nonzero command is periodically replayed. A transition
to stopped sends an explicit zero once, then silence lets the independent 500 ms
receipt watchdog expire as well. It is not replaced or retuned.

The age deadline is creation time plus max_age, not receipt time plus max_age.
The order frontier includes valid recovery candidates, preventing duplicate
packets from filling the five-command streak. Rejected packets interrupt the
streak. The gap is the interval from the last fresh receipt to the **first** fresh
recovery candidate; the five-command check is separate. B latches after a gap
above 2 s, a terminal Nav2 result, missing/invalid clock calibration or a clock
fault; A latches after every expiry. A new goal ID is required to clear a latch,
and five consecutive fresh ordered valid commands then release the stop.
Repeated status for an old or terminal goal cannot re-arm it. Changing goals
also clears any old motion. A goal must be accepted/executing (status 1/2), with
the envelope ID matching the active goal. Completed, canceled and aborted goals
all stop the gate. Goal/status control remains out-of-band in this simulation.

Clock calibration is a separate synthetic oracle on `/experiment/clock_offset`,
not an estimate derived from one-way command age. The host clock is
`monotonic + injected_offset`; the gate compares `robot_now + measured_offset`
with the original creation stamp. This tests the policy using a known offset;
it does not implement or validate chrony, network clock estimation, asymmetry or
cross-machine steady-clock synchronization. Faults require healthy calibration
and a new goal before recovery. Exactly ±50 ms is permitted: the document says
**above** 50 ms, so faulting at the boundary would conflict with that rule.
The older root README principle and Wi-Fi open-point wording still describe
strict no-resume behavior; the dated B decision takes precedence for this test.
No safety wording in platform documentation was changed by this implementation.

`/velocity_gate/status` publishes accepted, stale, out_of_order, duplicates,
expiries, offset-fault episodes, invalid and blocked counters, plus clock offset,
state, recovery count, active goal and last-input receipt time/sequence. `gate-events.jsonl` records each envelope
and admission decision. Receipt/output logging is evidence, not a hard real-time
motor deadline guarantee. Test replay deliberately retains reliable depth 1000
to exercise held bursts; best-effort/depth-1 production transport remains untested.
`run.sh` retains the historical gate-off default for old trials; explicitly use
`PHASE1_GATE=B` (or A) for this policy. The gate node itself defaults to B.

| Setup / implementation attempt | Observed result |
|---|---|
| Initial `colima status`; repeated after interruption | Running; no restart/resize |
| Required documentation read | Full freshness decision, topology, Wi-Fi, safety, watchdog, matrix, RTF and outage sections read before edits; truncated combined reads were repeated |
| Initial Docker socket query | Sandbox permission denied; approved elevated query succeeded; no container was running |
| Replay compatibility inspection | Arbitrary `--type` supported; String envelope confirmed in ROS checks below |
| Interrupted first matrix invocation | Runner survived; its first result was retained and no slot was overwritten |
| Final audit: goal changes / malformed and invalid input | Added explicit zero on goal change, planar/base-limit validation and unconditional timeout of interrupted recovery; final unit/ROS regression below |

### Step 2: every unit/ROS attempt, without Gazebo

The scripted source passes the stamped envelope through the unchanged replay
with a 5 ms delay and publishes synthetic action status and independent clock
calibration. Checks cover fresh/stale/order/duplicate admission, five-command
recovery at gaps 0.3/1/1.9/2.1 s, aborted-goal blocking, new-goal rearming, and
signed 50/100 ms offsets. Unit tests additionally cover the exact 2 s resume
boundary, exact 250 ms age, missing calibration and interrupted recovery.

| Attempt | Checks / outcome | Disposition |
|---|---|---|
| Unit invocation 1 | 8 tests passed | Retained |
| ROS `freshness-s2-ros-a1` | 4 checks passed; duplicate-source check failed because the source sent a second out-of-order number | Test-source error; fixed the sequence, retained all logs |
| Unit invocation 2 | 8 tests passed after offset-counter cleanup | Retained |
| ROS `freshness-s2-ros-a2` | 62 checks passed, both A and B | Retained |
| Goal-change/invalid-input unit invocation | 9 tests passed, including zero on goal change | Retained |
'''
text += '| ROS `freshness-s2-ros-a3` | 3 checks passed; stale-rejection assertion failed on an older status counter; event log shows rejection at 308 ms | Test acknowledgement race; retained |\n'
text += '| ROS `freshness-s2-ros-a4` | 68/68 checks passed after matching-receipt acknowledgement | Retained |\n'
text += '| Final state-review unit invocation | 11 tests passed, including interrupted-recovery timeout and initial recovery restart | Retained |\n'
final_ros = RESULTS/'freshness-s2-ros-a5/ros-checks.json'
if final_ros.exists():
    checks = json.loads(final_ros.read_text())
    disposition = 'Passed final regression' if all(v['passed'] for v in checks) else 'Failed; see retained check log'
    text += f"| ROS `freshness-s2-ros-a5` | {sum(v['passed'] for v in checks)}/{len(checks)} checks passed; includes interruption followed by a gap above 2 s, in both policies | {disposition} |\n"
else:
    text += '| ROS `freshness-s2-ros-a5` | No completed report | Unverified |\n'
text += '''
The final hardening followed the physical matrix: invalid messages and a new goal
arriving while motion was active, and duplicate-interrupted recovery followed by a long gap, were not inputs in those physical trials. The
full Gazebo matrix was not repeated after those edge-case changes. Final ROS
checks exercise the added branches; receipt timestamps were added to status so
checks wait for the corresponding command rather than a timer phase; physical behavior under those malformed/new-
goal-during-motion inputs remains unverified.

### Step 3: stale-release and clock injection, every attempt

All holds use the **unchanged measured baseline CSV**, its existing 30 s/no-loop
window, plus a configured symmetric FIFO hold in the existing replay. Lengths
are 0.3/0.6/1/2/5 s; commands and sensor bundles are both held, as in the prior
harness. Nav2 and AMCL stay active. No base, Nav2, collision monitor, watchdog,
replay code, trace or nominal imperfection value was retuned. Reports continue
through release even if Nav2 aborts early. `arrival` below means physical Nav2
arrival; its absence is expected for a clock fault, not a failed gate check.
Only timing-invalid slots are retried, at most three attempts including the
initial attempt; no timing-valid behavioral failure is rerun.

Release is the first received envelope in the oldest stale cohort (age greater
than `max(0.250, hold-0.20)`), selected from actual receipt logs rather than the
supervisor phase timestamp, which precedes replay process startup. Δ1s is the
net ground-truth XY displacement from the nearest pose to release to the nearest
pose one second later, in mm. Poses are sampled at about 20 Hz. Raw sample-time
errors and yaw changes are retained in `freshness-summary.json`. This observation
includes braking and legitimate fresh-command motion; it is **not** by itself a
causal estimate of displacement due only to stale commands. Off forwarded counts
come from the unchanged direct decoder path; on counts come from gate events.
For short holds, fresh traffic resumes and nonzero Δ1s is expected under B.

| Attempt label | Arrival | RTF / min 10 s | Timing valid | Stale received / forwarded | Δ1s mm |
|---|---|---|---|---|---|
'''
for v in summary:
    if v['step']!=3:
        continue
    old = f"{v['stale_received']}/{v['stale_forwarded']}" if 'stale_received' in v else '—'
    text += f"| {v['label']} | {v['passed']} | {fmt(v['rtf'])} / {fmt(v['min_window'])} | {v['timing_valid']} | {old} | {fmt(v.get('displacement_1s_m')*1000 if 'displacement_1s_m' in v else None)} |\n"
text += '''
Step 3 retained **45 attempts: 33 timing-valid and 12 invalid**. All hold slots
obtained three valid runs except B/0.3 s: repetition 3 exhausted all three
attempts, leaving **2/3 valid**. Those three invalid physical arrivals are not
substituted for the missing valid slot. Each signed clock case obtained one
valid run; −100 ms required three attempts. ±50 ms did not fault and both reached
the goal. ±100 ms each reported one offset fault, accepted zero commands, and
stayed stopped through the 120 s Nav2-result observation (then harness timeout).
Clock fault behavior, rather than Nav2 success, is the tested outcome there.

In timing-valid 5 s runs, gate-off Δ1s was **1.194 / 4.107 / 0.852 mm**,
consistent in scale with the historical 1.0–4.5 mm reference; B measured
**0 / 0 / 0 mm**. At 2 s, off measured **11.049 / 16.537 / 20.614 mm**, versus
**0 / 0 / 0 mm** with B. These are sample-resolved observations, not proof of
arbitrarily small zero displacement. At 0.3/0.6/1 s, fresh traffic and braking
prevent assigning all measured post-release motion to the stale burst; no
stale-only/fresh-suppressed causal control was run. No envelope over 250 ms was
forwarded by the gate, including in retained invalid trials. The largest age
at admission over the entire physical matrix was '''+fmt(metrics['max_accepted_age_s']*1000)+''' ms.
The watchdog still repeats its latest output until a zero or its receipt timeout;
node scheduling, collision-monitor transport and the 20 Hz watchdog are not an
instantaneous physical stop at exactly age 250 ms.

### Step 4: B then A outage sweep and local obstacle stop, every attempt

These runs use the original 50 ms synthetic link and outage profiles, matching
the prior gate-off sweep (the measured-baseline-plus-hold trials above are a
separate experiment). A new-goal latch is observed for five seconds, then the
harness cancels the blocked action. Such rows have status 5 and no achieved
time-to-goal. Natural Nav2 aborts retain status 6; status 4 is success. Goal
error is still measured on ground truth after settling. WD is receipt-watchdog
expirations since goal submission, including idle expiry; moving WD is the
existing last-nonzero-output classifier, not a physical-stop counter. The gate
sends zero earlier, so moving WD becomes zero even though a physical stop occurs.

The obstacle fixture first completes the real Nav2 positioning goal, then issues
an explicit new synthetic active approach goal on `/experiment/goal_status`.
This authorizes the existing persistent 0.10 m/s approach after the positioning
goal has ended. Its envelopes still cross measured replay and the gate before
the unchanged local collision monitor. The synthetic goal is only a simulation
fixture, not an external re-arm API or a production Nav2 action.

| Attempt label | Arrival / obstacle pass | Status | Goal error m | Goal time s | WD / moving WD | Gate expiries | RTF / min 10 s | Timing valid |
|---|---|---|---|---|---|---|---|---|
'''
for v in summary:
    if v['step']!=4:
        continue
    goal_time = v['result_time_s'] if v['passed'] else None
    text += f"| {v['label']} | {v['passed']} | {v['action_status']} | {fmt(v['goal_error_m'])} | {fmt(goal_time)} | {v['watchdog_expirations']}/{v['watchdog_moving_expirations']} | {v['gate_final']['expiries']} | {fmt(v['rtf'])} / {fmt(v['min_window'])} | {v['timing_valid']} |\n"
text += '''
Step 4 retained **33 attempts: 26 valid and 7 invalid**. Every outage/policy
obtained 3/3 timing-valid trials; both obstacle slots passed on their first
attempt. No step-4 slot exhausted the cap. A's nine shorter-outage trials were
explicitly canceled after their five-second latch observation; all six 2 s
B/A trials naturally aborted. A's initial latch observation includes **31–49 mm
of braking travel**; the final observed second had zero drift. A logical stopped
state does not mean instantaneous physical rest.

Compared with timing-valid gate-off labels recorded in `freshness-summary.json`:
'''
for case,c in comparison.items():
    duration = {'outage1':1,'outage150':1.5,'outage175':1.75,'outage2':2}[case]
    text += f"\n- **{duration} s:** off / B / A arrivals {c['off_arrivals']}/3 / {c['b_arrivals']}/3 / {c['a_arrivals']}/3; median ground-truth error {fmt(c['off_median_goal_error_m'])} / {fmt(c['b_median_goal_error_m'])} / {fmt(c['a_median_goal_error_m'])} m."
    if c['b_goal_time_delta_s'] is not None:
        text += f" Median successful goal time off {fmt(c['off_median_goal_time_s'])} s, B {fmt(c['b_median_goal_time_s'])} s (**+{fmt(c['b_goal_time_delta_s'])} s**)."
    else:
        text += ' B and A have no achieved time-to-goal; the sole historical off success took 20.053 s. Abort durations are not goal times.'
    text += '\n'
text += '''
B therefore preserves all nine short-outage arrivals that A abandons, with a
new-goal decision avoided on those trials. At 2 s, B lost the single historical
gate-off success (0/3 versus 1/3); this small, nonconcurrent comparison does not
establish a deterministic loss rate. Median B goal-error changes at 1/1.5/1.75 s
were +12.1 / +0.2 / +8.8 mm. Gate-off WD counts were 2 per run, including one
moving expiry; B had 2/0 WD/moving-WD at the three shorter points, and
1/0, 1/0, 2/0 at 2 s. A had 1/0 at every point. Every outage run had one gate
expiry. Fewer moving WD events do not mean no communication-induced stop.
New runs have more timing failures than the previously revalidated reference;
this session did not profile or isolate gate CPU cost from host scheduling and
cannot attribute those failures solely to the gate.

The unchanged collision monitor emitted STOP in both obstacle trials, with
conservative clearance **0.242409 m (B)** / **0.243778 m (A)**, final-second drift
**0 m** and an **unexpired receipt watchdog**. The historical measured-baseline
obstacle reference was approximately 0.238 m; no observed clearance loss appears
against that reference. Relative to the imperfect no-link 0.247332 m control,
clearance was 4.9 / 3.6 mm smaller. One obstacle trial per policy is not a full
outage/obstacle cross-product or a statistical equivalence test.

### Commands run, artifacts, and what remains unverified

Commands ran from the repository root. Read-only inspection used `cat`, `sed`,
`rg`, `git status --short`, `git diff` and Docker inspection. An incidental
sandboxed `ps -p 1 -o pid,comm` was denied; no process was stopped or system
configuration changed. The initial Docker socket denial was retried with approved
permissions. Initial combined document output was truncated and the relevant
files/sections were reread before implementation.

```bash
colima status
python3 apps/sim-env/phase1/scripts/test_freshness_policy.py
# ROS: executed separately for freshness-s2-ros-a1, a2, a3, a4 and a5:
# mkdir -p apps/sim-env/phase1/results/LABEL
docker run --rm --init --network none \\
  -v "$PWD/apps/sim-env/phase1:/phase1:ro" \\
  -v "$PWD/apps/sim-env/phase1/results/LABEL:/results" \\
  robotics/sim-env:jazzy bash -c \\
  'ros2 run rmw_zenoh_cpp rmw_zenohd > /results/router.log 2>&1 & router=$!; trap "kill $router" EXIT; python3 /phase1/scripts/ros_freshness_test.py > /results/checks.log 2>&1'
python3 apps/sim-env/phase1/scripts/run_freshness.py 3
python3 apps/sim-env/phase1/scripts/run_freshness.py 4
python3 apps/sim-env/phase1/scripts/report_freshness.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker ps --format '{{.Names}} {{.Status}}'
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

`run_freshness.py` expands every table label into
`bash apps/sim-env/phase1/run.sh MODE LABEL mapping-1 PROFILE SEED`, setting
`PHASE1_GATE`, `PHASE1_CLOCK_OFFSET_S`, `PHASE1_RTF_POLICY=report`, and
`PHASE1_GATE_OBSERVE_S=0` for step 3 / `5` for step 4. Each attempt has its own
folder and driver log. Both overall RTF and **every complete 10 s window** must
be >=0.95; no rounded display value is used to accept a run. In particular,
0.949697 remains invalid even if displayed rounded to 0.950. Every invalid attempt
and its replacement is retained in the tables and the append-only-in-practice
`results/freshness-journal.json`. The runner refuses to overwrite an unjournaled
folder; rerunning the ordered runner retains valid slots. Raw evidence and the
derived `results/freshness-summary.json` stay under ignored results, unstaged.
`report_freshness.py` checks reference timing, accepted ages and stale-admission
counts before producing this section.

Python AST parsing, shell syntax and whitespace checks were run. Final Docker
inspection found no running containers; the image ID remained
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`.
The original base, Nav2/AMCL configuration, local monitor thresholds, watchdog,
replay implementation/traces and ros2-link Dockerfile were unchanged. Existing
platform safety edits and `apps/head-bridge/examples/audio_check.py` were left
alone. No secrets, personal data, hardware, commit, push or staging were used.

Still unverified: the missing third timing-valid B/0.3 s repetition; isolated
stale-only causal displacement at shorter gaps; sub-sample physical motion and
a hard motor deadline; final invalid-input/goal-change/interrupted-recovery hardening in Gazebo; real clock estimation,
calibration replay/loss over a network, action-status freshness and source-restart
session handling; production QoS/rmw_zenoh lifespan; asymmetric links, other event
placements, larger samples and hardware/ESP32/USB behavior. All draft [H]
thresholds remain hypotheses. This does not promote the policy to a hardware
requirement. Work stops after **step 4**.
'''
parser=argparse.ArgumentParser()
parser.add_argument('--readme',action='store_true')
args=parser.parse_args()
if args.readme:
    path=ROOT/'README.md'
    old=path.read_text().split('\n<!-- command-freshness-results -->')[0]
    path.write_text(old+text)
(RESULTS/'freshness-summary.md').write_text(text)
print(json.dumps({'attempts':len(summary),'accepted_events':metrics['accepted_events'],
                  'stale_rejected':metrics['stale_gate_events'],'max_accepted_age_s':metrics['max_accepted_age_s'],
                  'comparison':comparison},indent=2))
