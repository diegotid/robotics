# Quillo Turtle Duo V1 — Distributed inference experiments

**Experimental design originated 25 December 2026 · Status reviewed 30 December 2026, evidence through 29 December.** This is the current plan; executed E1/E2 evidence is linked below, not a claim that the full sequence has run. This plan supplies the research and network/resource gates in the [execution roadmap](../platform/turtle-duo-roadmap.md); physical acceptance is covered by the [safety matrix](../platform/turtle-duo-safety.md). Read [architecture](turtle-duo-distributed-architecture.md) and
[contracts](turtle-duo-ros2-contracts.md). All new targets are hypotheses (H);
measured prior results are evidence (M) of their original configuration.
Qualification gates are not substitutes for the Rev A physical/electrical
validation and caregiver approval. Experiments initially parked, motors
physically disconnected/OFF, no additional hardware or paid cloud.

## TL;DR

The experiment plan tests computing resources, communication, audiovisual interaction, inference placement, safety and navigation progressively. Visual mapping and Nav2 navigation are deferred beyond the first robot version; targets still need measurement.

## 1. Questions and experiment method

The learning objective is to answer with reproducible data: which capabilities
benefit from on-device processing vs local edge vs remote; when do latency,
privacy, bandwidth, power, quality and availability change the answer; can
the architecture adapt placement without changing interfaces or safety;
what resource limits make the Pi unsuitable for optional inference? This
is a small distributed systems laboratory, not a demonstration of unrestricted
autonomy or a performance claim about production industrial systems.

Compare one factor at a time: same task/corpus/model weights and
preprocessing where portable; distinguish placement comparison (same model),
quality trade-off (different model/precision), and network comparison
(same worker, emulated path). Record unsupported combinations. Keep
confidence thresholds and label sets fixed before comparing. Randomize
trial order with fixed seed, balanced repetitions, cold vs warm separately,
record actual input bytes and actual model runtime/compute units. Do not
discard failed/timeouts; report denominators, confidence intervals (e.g.
bootstrap per trial, Wilson intervals for proportions), and sample size.
For p99 show sample count and uncertainty; at n=30 do not claim a robust p99.
A/B results include paired per-input/seed difference. A placement is
eligible only if output quality and privacy policy pass, not simply fastest.

### Workloads and data

| ID | Portable workload | Corpus / quality measure |
|---|---|---|
| W0 | synthetic request/echo/no-op provider, payload 32 B, 1 KiB, 64 KiB, optional bounded JPEG | fixed seed, expected output hash, exact return, load/expiry/cancellation |
| W1 | tiny image classification/detection (choose one versioned model/export supported by each target, e.g. small MobileNet variant; not selected yet) | licensed/public or synthetic test targets with labels, no household images; top-1/macro F1 or detection precision/recall at agreed IoU; same resolution/crop/normalization and model digest |
| W2 | anonymous face/gaze observations | rendered/synthetic faces or explicitly consenting adult local-only fixtures; box error/track continuity, stimulus-to-visible gaze; no identity labels; ISP vs software detector separate quality comparison |
| W3 | Spanish STT | reproducible synthetic speech and predeclared phrases, same 16 kHz PCM and noise conditions; word/character error rate, intent accuracy, time to final transcript; separate consenting adult local measurement, never commit recordings |
| W4 | Spanish TTS/cue | fixed non-personal phrases and preloaded sound IDs, identical intended text; first-sound latency, completion, underruns, acoustic timing, intelligibility via consenting adult rating (not clinical evaluation) |
| W5 | dialogue/intent | fixed synthetic benign prompts and adversarial prompts attempting motor access, invalid tools, or leakage; exact allowlisted intent, refusal/correctness, first cue/total time, schema-valid fraction |
| W6 | sensor→reactive proposal | synthetic four-sonar/encoder traces, invalid/stale/no-echo and blocked/turn sweep scenarios; bounded goal/control decisions, stop and assistance correctness; classical vs learned shadow |
| W7 | multicamera evidence fusion | synthetic timestamped two-view detections + known transforms with missing/asymmetric views; test targets in parked bench, reprojection/bearing error, track age, conflicts/misses; no assumed stereo |
| W8 | integrated mixed AV/ROS | fixed sequence of button/visual interactions plus synthetic camera/speech tasks; response timing/missed events/availability, resource/headroom and stop isolation |
| W9 | visual odometry, visual SLAM and Nav2 (post-V1) | synthetic/local-only camera/encoder sequences, surveyed non-person test area and known goal poses; localization error/drift, map correctness, relocalization, pose age, planning success and gated navigation outcomes |

Public results contain case IDs, model/version/license, seeds, numeric
labels or aggregated metrics, no actual microphone audio, frames, transcripts,
private prompts, names/addresses, SSIDs, IPs, user identifiers or real floor
plans. Synthetic audio/text can be reproduced locally, capture only with
explicit consent and minimal retention. No persistent face recognition.
Use public synthetic fixtures for external provider experiments by default.
Verify licenses before publishing model/data. Research-only remote workers
must be explicitly allowed and have no charges; if unavailable, mock them.

## 2. Staged experimental sequence

Each stage has a stop/go decision; earlier no-purchase desktop/parked stages
do not wait for final commercial closure. Reuse existing tools before
writing new ones. [E1 recorded evidence](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) accepts A for the isolated reference profile and supported synthetic forward subset. [E2 bench](turtle-duo-e2-results.md), [synthetic service/trace results](turtle-duo-e2-flow-results.md) and [typed Pi/edge integration with v10 diagnostics](turtle-duo-e2-authority-integration.md) have executed within their disconnected scopes. B remains OPEN / NO-GO; C/D and assembled-robot qualification remain OPEN. The remaining experiments and actual-platform acceptance are pending. The [explicitly approved A–D gate allocation](../platform/turtle-duo-roadmap.md#acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026) governs closure and dependencies.

| Stage | Setup and comparison | Deliverable / gate |
|---|---|---|
| E0 Inventory and baseline | Confirm OS, runtime packages, actual disk/RAM/thermal, phone profiles, power condition, available tools. Review existing tests/replay; pinned versions; motor rail OFF. | Manifest, sanitized version matrix; no hardware purchase. Stop if device health or authorization uncertain. |
| E1 Desktop contract lab | Linux VM mock Pi/MCU and existing head simulator, W0/W5/W6; new strict state machine, fake physical arm, malformed/queued packets and clock faults. | A: reference semantic/functional closure checklist, targeted negative and positive IPC/ROS evidence; no unauthorized numeric command or automatic resume. Full process matrix retained as B/C characterization and regression with original criteria. |
| E2 Real Pi ROS resource/link | Existing Pi+Mac only, ROS Base/router vs lean nodes vs synthetic load. W0, link probe/replay, both phones Wi-Fi later. Motor rail disconnected. | B: actual availability/resource/timer envelope, deployed identity/ACL/credential and recovery enforcement in isolated fixtures; no real network authority before accepted A and security gates. See Phase 3. |
| E3 Existing parked AV | Repeat H1 on current roles, single display/audio then synchronized dual display; W2–W4 and green-event simulation; local STT/TTS against baseline. | H1 physical metrics measured, no media retained; choose workable role/thermal ladder. No purchase on test failure. |
| E4 On-device vs edge visual | W1/W2 on upper/lower phone when capability enabled, same model export if feasible, Mac native, optional Pi tiny worker only after E2; parked/off. | Quality/latency/energy and supported hardware/runtime; keep phone metadata reflex if sufficient. |
| E5 Provider orchestration | W0/W1/W3/W5 routed static vs dynamic, native local workers, mock unavailable/overloaded/slow/corrupt provider. | Placement trace, bounded queues, deadline/cancel/fallback and data policy pass; no duplicate side effects. |
| E6 Remote path emulator | Same Mac worker exposed as isolated mock remote with synthetic WAN delay/loss/bandwidth; optional explicitly approved zero-cost remote worker only after policy tests. | Separate transfer/compute/queue effects, remote disconnected before/during request, no cloud dependence or paid spend. |
| E7 Multicamera | W7: actual app FOV and calibration, metadata both camera roles only if validated; single vs two, asynchronous vs time-aligned; parked bench. | Coverage/occlusion/clock uncertainty and quality; no safety claim. Keep single profile if lower cannot support. |
| E8 Contention and charge/AV | W8 baseline then metadata, optional snapshots, STT/LLM worker bursts, simultaneous phone AV and qualified charging **only** after electrical release, resource pressure injection motor OFF. | No missed control deadlines, voltage/thermal and resource margin, policy sheds optional work; charge outputs safe-off. |
| E9 Motion-independent fault lab | Electrically qualified hardware restrained with dummy load only; MCU/controller, physical OFF/ARM, NC, encoders, sonars and link faults; no real user. | C: actual ESP lease and independent watchdog/electrical disable within applicable 150 ms, including tolerance and uncertainty; D: measured physical stop/coast/force and no restart; all applicable Rev A gates passed before floor. |
| E10 Bounded reactive navigation | Staged adult-only controlled hard-floor dummy tests after E9; classical forward segment/stop/help, then validated turn if coverage permits; W6 shadow model. | Repeatable bounded primitive, measured clear-sector coverage, stop and assistance; no contact or user trial without separate approval. |
| E11 Scale and placement | Emulate 1/2/4 logical robots and workers on Mac, isolated synthetic data, compare per-robot budgets and fairness. | Load curves, deadline miss and isolation; not physical fleet proof. |
| E12 Synthesis/decision | Compare with E2–E11 results, Pareto frontier, configuration freeze, rollback. | Publish measured evidence and go/no-go per capability, update design via later task. |
| E13 Post-V1 visual SLAM and Nav2 | W9: existing iPhones + Mac; visual capture/calibration, single/dual camera visual odometry and mapping, Nav2 on synthetic/replay map then shadow; conditional separately approved dummy trials. | Measured localization/map/latency/plan feasibility and safety regression, explicit decision; reactive V1 remains independent. [Detailed protocol](#9-e13-post-v1-visual-slam-and-nav2). |

A is now accepted for its stated isolated scope. The complete historical Colima timing matrix is still not a prerequisite to separately authorized physically disconnected E2 preparation/measurements, isolated
security/recovery fixtures, E3/early E7 parked AV (subject to health and consent)
or synthetic E4/E5/E6/E11 work on Mac with no actuator authority. Accepted
motion foundations require A; Pi optional workers require E2 headroom;
no physical movement until relevant A/B/C/D gates and explicit approval.
A failed gate means parked-only or synthetic mode; not weakening limits.

## 3. E0–E2: link, runtime and Pi resource qualification

**Adopted prospective allocation:** [E2-FLOW-1](turtle-duo-e2-flow-review.md)
applies to new flow/profile decisions from 28 Dec 2026, 23:28:39 UTC. I
also authorized directed disconnected validation, recorded in [the flow results](turtle-duo-e2-flow-results.md).
Existing echo targets below remain characterization with original verdicts;
actual motion authorization/control and non-authority inference use their own
registered contracts. E1, original safety/authority limits, required repeats,
resource/security gates and historical FAILs are unchanged. Adoption qualifies
no task or mode and does not permit a full acceptance rerun or deadline extension.

E2 owns B qualification on the actual Pi/edge and disconnected ROS/serial
stub, including the production security integration checklist in
[Phase 3](../platform/turtle-duo-roadmap.md#phase-3--lean-pi-runtime-and-parked-accessible-av-e2-e3-early-e7).
Record control admission/enqueue/ACK/processing gaps, valid permit ages,
termination, backpressure, workload/credential-I/O and successful replacement
sessions separately from premise failures. Colima process results remain
regression evidence, not a qualified target-platform envelope; no inferred
scheduler guarantee or relaxed timer. Disconnected study may precede A
closure but cannot accept the reference motion foundation.

Earlier evidence:
- [Pi CPU-only power test](../log/2026-12-15-pi-case-power.md): idle 3.19 W,
  peak 5.8 W, case 45°C max and min 4.99 V, no flags; bare board 83°C,
  throttled. Configuration not integrated Turtle Duo.
- [ROS link tooling and evidence](../../apps/ros2-link/README.md):
  Jazzy/rmw_zenoh 0.2.13 real Pi and Mac/Colima, Pi router boot service
  tested, latency with repeated stalls. Trace examples include around 2 s
  without an echo and a Pi-side 943 ms reception gap. RTT/2 was used as
  a one-way approximation in replay, not directly measured one-way.
  ROS reliable delivery over TCP hid some stalls as delayed arrivals.
- [Prior freshness study](../platform/historical/command-freshness.md): old simulation
  used receipt watchdog and bounded resume B; reuse trace and negative
  test approach only. B and its old 500 ms watchdog are **not** accepted
  safety configuration; old sim floor results do not validate Turtle Duo.

Matrix (all hardware OFF). Freeze software/image digest and record radio
configuration privately; publish generic condition tags only.
1. OS idle; router only; ROS baseline active (gate, gateway stub, diagnostics,
   TF and range/encoder replay), then real peripheral load once qualified.
2. Mac native inference idle vs compute bursts; two iPhones display+metadata;
   add optional rate-limited snapshots and then voice streams. Operator
   observes real UI and app state. Compare direct WS traffic vs additional
   ROS samples; do not route media via Pi.
3. Probe 20 Hz 32–64 B and actual permit-sized payload; 1 KiB and 64 KiB
   noncritical loads. QoS BE depth 1 vs R depth 1/10; isolate control from
   optional traffic. 5 min warm/stable per cell, >=3 repeats, 1 h soak
   representative configurations, at least 2 h parked AV thermal runs
   after health and charge release where appropriate. Probe timestamps
   generator cadence and Pi-side gaps, compare plain peer/gateway RTT and
   application delay. No changing networking without approval; compare
   available actual radio settings normally first, no required Ethernet
   adapter or router change. Probe awake vs Mac suspend/reboot/VM restart.
4. Replay historical traces and synthetic asymmetric stalls (50, 100, 150,
   250, 500, 1000, 2000, 5000 ms), delay/drop/hold-release/reorder, duplicate
   and corrupt; continuous traffic plus sparse heartbeat. Measure admission,
   clock uncertainty, maximum gap between **valid** permits, not just
   message count. Reliable replayed data never renews authority.
5. Pi/host clock offset step/drift, stale mapping, high RTT, asymmetric
   path and wall time jumps; real safety uses monotonic only. Clock tests
   use injectable time mapping or simulation, not altering production
   clocks without permission. Confirm QoS missed-deadline/liveliness
   and lifespan behavior across exact RMW binary versions; if unsupported,
   app timers ensure expiry. QoS incompatible pairing fails closed.

### Pi resource budget (H allocation, not measured usage)

Estimate against actual MemTotal; table is an initial planning envelope,
not permission to reserve all RAM. Measure PSS (avoids shared page double
count), MemAvailable, kernel, buffers and cgroup peak. The old 256 MiB
router limit is protective, actual usage unknown.

| Component | Working envelope MiB |
|---|---:|
| OS/kernel/base services and page overhead | 500 |
| Zenoh router and socket overhead | 200 |
| ROS control/authority/gateway + libraries | 280 |
| TF, telemetry and local IPC | 100 |
| charge/maintenance/short logs | 100 |
| Total target excluding optional model | 1180 |
| Reserved available memory floor | 400 |
| Remaining nominal slack (2 GiB nominal, actual less) | 468 |

If actual headroom is below 400 MiB sustained, no optional Pi worker.
Baseline thresholds: no OOM or sustained swap-in/out, no storage I/O
pressure disrupting control, >=5 GiB free disk after runtime setup,
aggregate CPU <=70% sustained plus no saturated control core, no missed
control/MCU timers under stress, <=70°C and no undervoltage/throttle
flags/new reboot. Record peak and high-water, not averages alone; Linux
soft deadlines don't prove deterministic behavior. Optional Pi inference:
parked only initially, worker capped (start e.g. <=128 MiB extra and
one thread/task, only after measured margin) and kill under pressure,
never swap model weights or evict core nodes. Reduce/relocate optional
processes before increasing resources. If minimal runtime fails, keep
parked and redesign deployment; ROS mandatory. No hardware upgrade assumed.

Record ps/PSS, /proc/meminfo, cgroup memory.stat/current/peak/events,
CPU utilization each core, pressure stall metrics, process threads,
control callback latency, serial RX/TX queue counters, router logs,
disk free/journal growth, temperature/throttling and existing USB power
meter observations at safe accessible points. Use existing tools or
OS metrics; no current sensor purchase required. Measure phone battery
fraction over fixed duration (coarse proxy), thermal state, dropped frames,
app restarts and actual external meter watt-hours when safely available.
Mac native/load CPU/GPU and memory pressure, VM overhead and free disk,
avoid simultaneous large model downloads or VM swaps. Existing power
meter integration sampling/accuracy recorded; no claim exact joules from
instantaneous W alone.

Initial availability goals (non-safety): warmed link baseline RTT p95
<=100 ms, p99 <=250 ms, loss <=1% (historical comparison); actual active
permit gap <=150 ms and origin age upper <=250 ms. Old link tails may
make this deliberately fail. Report stop frequency, no relaxation of
watchdog to hide it; improve network or remain parked. No empirical
acceptance from 1 h alone. E2 measures whether the local reactive planner
can operate with a continuous live host permit; future fully offline
mobility is out of this V1 and would require safety/authority review.

## 4. E3/E4/E7: AV, camera and placement

[Prior H1 results](head-h1-results.md): bridge unit tests 365 pass/1 skip
and HeadAudio 118 pass, synthetic STT connectivity demonstrated but WER
0.467 in that control; physical H1 pending. Reported software TTS interval
excess ~440–510 ms on 5 s tone != acoustic onset latency. Do not treat
simulation/builds as hardware performance.

Parked AV test matrix, motor rail physically OFF:
- Real two phone installation/profile/permission and app startup, recheck
  role assignments. Existing eyes metadata + bridge-side gaze mapping is
  baseline; fully on-phone gaze and both-role JPEG/snapshot paths need new work.
  Check capture disabled at launch, timed mic sessions
  and close on timeout/safe_state/link loss; verify no transmitted/stored
  PCM outside the session (voice processing may still activate physical input
  during playback). Existing local sounds and
  gaze only; no proven offline green button game. E3 simulate button
  events and validate bridge mapping/dedup; actual green local stop later.
- Measure stimulus-to-visible gaze (>=50 per condition, target p95 <150 ms H),
  parked button→visible/audio feedback (>=30 cold and warm, target local cue
  <300 ms p95 H; measure actual end-to-end remote bridge separately),
  sound start/end against external acoustic reference; use existing H1
  methods or existing equipment if available, record uncertainty; no need
  to buy high-speed camera/microphone. Lip-sync target absolute onset
  discrepancy <=100 ms p95 H after calibration, otherwise neutral mouth.
  Separate clock error from actual display/audio presentation latency.
- Echo test: actual positive speech control and self-output with mic open
  in permitted supervised segmented windows, >=5 min cumulative and
  report gaps; evaluate missed/false transcription and controls. If only
  synthetic loopback, not acoustic test. 2 h powered stationary endurance
  after device/charging approval; no serious/critical state, app crash or
  unsafe heat. Reconnect goal first usable session <5 s after link restored
  (>=10 cuts), not including outage duration, no old utterance resumes.
- Accessibility review (parked only): caregiver confirms reachable
  control and prompt visibility, one press one result, repeat/debounce
  tolerance, no speech required, predictable choice timing and optional
  volume. Use synthetic press series including long hold/duplicates,
  delayed events and reconnect. Record operational success, not personal
  user performance/diagnostic info. Local fallback must indicate when
  unavailable; no motion in games.

**W1 matched workload placement matrix** (parked). For each supported row
>=100 labeled inputs × 3 runs, 20 warm-ups, >=10 cold starts separately.
For tail characterization add >=1000 lightweight W0 requests per condition;
separate quality from latency. Use same portable weights where feasible,
verify conversion output on reference fixtures; alternative models reported
as distinct quality/efficiency results. Candidate CPU/GPU configuration
depends device/model/iOS 15 compatibility; no assumed Neural Engine.

| Worker | Input and transport | Compare |
|---|---|---|
| Upper iPhone local | camera or fixture → supported local Core ML/ISP → metadata | latency without network, thermal, effect on eyes/audio, output quality |
| Lower iPhone local | fixture first, optional calibrated camera after profile change | same workload and display duty; qualify otherwise mark unsupported |
| Native Mac local | fixture/direct input then consented/synthetic JPEG from phone → CPU/available acceleration | native vs network end-to-end, accuracy and capacity |
| Pi optional local | small sanitized fixture via bounded request (not camera stream), CPU | baseline vs optional worker memory/CPU/latency, safety deadlines; abort at pressure |
| Mock remote | same native Mac model via synthetic WAN wrapper | isolates offload transport penalty, no claim cloud compute performance |
| Actual remote optional | identical public/synthetic fixture/version if explicitly authorized zero-cost provider exists | measured transfer, provider cold/warm queue, quality, availability/cost; if not, mark NOT RUN |

E7 multicamera: measure actual configured capture FOV, resolution, crop,
lens heights/pitch, intrinsics/extrinsics/optical axes, calibration reprojection
and coverage blind area using wall/floor targets, no people recordings.
Compare one upper view, one lower view, both independent evidence and
time-matched fusion. Include partial overlap, missing camera, delayed/out-of-order
frames and clock uncertainty, soft/low/oblique targets and turns represented
by static mock orientation; use calibration revision and actual camera
mode, native Camera only proxy. Record minimum visible distance and
coverage by target height/sweep, ambiguity/false negative, localization
bearing errors and stale track drop. 30 paired captures minimum per
condition initially. Do not infer metric range from uncalibrated boxes or
promise stereo. Keep 15°/30° nominal until engineering review of measured
changes. A second phone camera is a proposed capability extension, not a
requirement for safety or baseline games; FOV/health may make it unsuitable.
Use actual sonar coverage and Rev A qualified dummy tests for safety, not
camera performance.

## 5. E5/E6/E11: dynamic placement and edge/cloud learning

Compare policies:
- P0 static local rules/preloaded sound; W1 fixed native Mac if model needed.
- P1 fixed phone where supported, otherwise fixed Mac; no broker adaptation.
- P2 capability broker with static locality preference + deadline/health/
  resource filtering and one bounded fallback.
- P3 optional measured-tail/queue/energy-aware ranking with hysteresis
  (record weight/threshold revision). Same permissions and quality floor
  as P2; never changes authority.
- P4 research split pipeline: local crop/metadata or supported model feature
  extraction, then Mac classifier/fusion; compare bytes and quality to
  full-frame offload. Feature tensor may still be sensitive or larger than
  JPEG; no remote permission implied.

Use request workload rates 0.2, 1, 5 Hz and overload beyond measured
capacity only parked, fixed load pattern cold start, steady, burst, failure,
recovery. One interactive request/modality, bounded latest-frame queue.
Compare response time, missed deadline, quality, fallback/recovery counts,
bytes/task, estimate error, aborted/cancelled, queue memory, cold/warm and
energy. Fault each worker: slow, crash, overheat signal, stale health,
wrong schema/model, malformed result, duplicate late result, deny
permission during task, disconnect host during response. Verify placement
only eligible workers and no provider role has motion grant access.
No more than one retry when within original deadline; no duplicate sound,
game event or action on reconnect. Log all outcomes including unavailable.

Remote emulator (existing Mac, separate isolated service): use synthetic
network wrapper/test harness, not new hardware and not actual cloud.
Example scenarios with *configured*, not observed, additional RTT:
local baseline, +20/+80/+200/+500 ms, jitter 10–50 ms, loss 0/1/5%,
bandwidth cap 1/5/20 Mb/s and 1/5 s outage. Vary compute queue separately
using delay injection, do not claim emulator is cloud performance.
Exercise cancellation, network retry and TLS auth failure, unknown endpoint,
expired/rotated credential, revoked consent and provider unavailability.
All remote data synthetic/public fixture by default; ensure denied local
metadata/sensitive payloads never leave gateway. If a truly no-cost remote
endpoint cannot be confirmed/approved, E6 real remote cell remains NOT RUN;
no credit card, subscription, new hardware or paid service assumption.
Keep service cost per request zero configured, record actual monetary
cost if an explicitly authorized free provider is used and stop on
possible billing. Local provider and no-op baseline remain functional
without WAN. Model/tool outputs cannot invoke robot control.

Scale E11: simulate 1/2/4 robot IDs, per-robot 0.2–5 requests/s as bounded
profiles, mixed AV and synthetic vision, fixed worker capacity; compare
FIFO vs fair per-robot queues/latest-frame coalescing for non-safety tasks.
Measure aggregate throughput, per-robot p95/p99, starvation, misses,
queue/memory and fairness (e.g. Jain index on per-robot achieved service
rates under equal demand, report absolute load too). One worker overload
must not affect other robot status/authorization; verify namespace and
session isolation, wrong robot grant denied. This is a systems simulation,
not an assertion that one Mac supports a physical fleet.

## 6. E9/E10: safety and reactive navigation research

E9 discharges C on the actual ESP/independent safety hardware and the applicable
restrained D obligations; E10 extends D to the controlled floor envelope.
Before any energized traction test, relevant accepted A/B and E2 integration,
detailed electrical release, actual component qualification, dummy mount/
stability/guards, caregiver cutoff access and my explicit authorization
are required. The staged restrained qualification is not itself a release
for free floor motion. Start with drive disconnected, then restrained dummy, then
approved supervised controlled floor. Physical test uses no intended user
or person as obstacle, no uncontrolled motion or unattended trials. All
fault tests require a safety observer and physical OFF available. Do not
force electrical faults or conduct battery short/unsafe stall tests.
Use simulated fault injection where unsafe to induce physically; qualify
working safe circuits with competent assistance.

| Fault/scenario | Expected result and recorded evidence |
|---|---|
| startup/shutdown every ordering, Pi/MCU/host/VM reboot, held ARM | zero/no twitch; latch clear; physical OFF independent; no restart on restoration |
| motion permit timeout/queued burst/duplicate/future/wrong IDs or expired grant/clock | reject before gate, MCU deadline cutoff independently; trace sequence/age/deadline and measured stop |
| USB disconnect/serial corrupt, challenge replay, slow/blocked writer | valid lease expires <=150 ms candidate, external heartbeat independent; record actual disable/coast, not only ROS status |
| independent hardware watchdog (static-high/low), NC open/disconnect, driver fault, physical OFF | hardware inhibit without host, MCU or ROS dependence as designed; validate rail removal/backfeed and latched reset with engineering procedure |
| stale/no echo, invalid direction/coverage, soft/low/narrow dummy, blocked/invalid encoder | restrict or stop, no auto reverse/push; report measured zones/geometry, stop distance and reason |
| green press during motion with Wi-Fi lost | local stop; no event replay as play trigger; physical arm never set by green |
| provider busy/crash/late response/unauthorized intent during motion and parked | no movement attributable to inference; if required modality lost stop; games degrade, safe stop independent |
| power/thermal/resource overload, AV charge transition | shed optional loads, inhibit if control or rail faults; no shared power assumption; measure local deadlines/voltage |
| normal primitive completion and cancel | confirmed stop, closed grant, disarm; late message not re-enable; fresh physical ARM + grant for next |

At least 10 repetitions per relevant fault/speed/load/pack condition
initially (engineering may require more); no unintended motion accepted.
Measure fault onset→gate decision→MCU inhibit→driver-energy interruption
→physical stationary (actual measurement with safe existing equipment
and uncertainty). Record last valid heartbeat/permit, original challenge and
lease, clock-map detection separately, accepted command/ACK, and externally
observed disable; include replay and MCU-suspension late-cutoff cases from E1.
Qualify tolerance, detection, execution, propagation and measurement uncertainty
within the applicable 150 ms ceiling, not a scheduled timer plus unmeasured
work. Report worst and margin, not only average. Distinguish
coast under physical OFF from commanded braking. At 0.25 m/s measured
qualification target from Rev A <=150 mm stop in valid forward sensing
and cutoff coast target independently; if fails, reduce speed or expand
validated clear envelope, consult engineering. Initial cruise target
0.25 ±0.025 m/s only after crawl steps 0.05, 0.10, 0.15, 0.20 pass and
actual geometry/traction/caps qualified; max 0.30 m/s overshoot not
acceptable as operating mode. Sensor-relative initial stop >=250 mm
(adjust with front overhang, age and margin), slow band ~350 mm hypotheses.
Cycle worst full sonar revisit ~240 ms initial and no-echo unknown.
Never extend watchdogs to meet success rate. Validate rear/swept sector
before any turn; no automated reverse/contact recovery. If no valid
coverage remains, V1 stays parked/ask help.

Classical baseline scenarios: no-obstacle bounded forward segment; valid
clear sector then introduced static dummy at known distance (no people);
invalid sonar/missing data; stop/ask help; fully validated short turn
only if safe. Test with known goals and independent yardstick/timing;
record actual displacement, heading uncertainty, time, interventions,
contact (target zero in ordinary non-contact runs), bounded terminal
outcomes and success rate on eligible trials (initial demonstrate >=10
supervised clean runs, no collision, and report failed trials).
Contact validation is separate engineering dummy trial, not normal
navigation. No manual restart attributed as autonomous success.

Learned policy only after classical baseline: adapt existing sim/replay
tools with measured Turtle geometry, four sonar channels and validity/
age, imperfect encoder feedback, delay/slip, no lidar/dock/IMU. Train
only small synthetic model if learning goal warrants; e.g. simple rule
distillation or tiny MLP on owned Mac CPU, portable export if supported.
Compare same >=50 held-out seeded scenarios against classical baseline
(success, stop/assist, invalid actions, collisions, worst case, inference
period), run in shadow without physical output first. No NVIDIA/paid
training assumption. If no demonstrable improvement/quality and safety
invariants, remain with rules. Any future live learned proposal must
pass separate approval and strict gate/source switch protocol; never
substitute for independent local sensors or hardware safety. No policy
learning from intended user's interactions.

## 7. Metrics, latency budget and logging

### Timing and targets (H, to be measured)

| Path | Initial user/system target | Measurement |
|---|---|---|
| MCU safety/control | loop ~100 Hz, validated serial lease <=150 ms, external watchdog <=150 ms, no-progress <=300 ms at qualified cruise | independent MCU/hardware timestamps plus external disable/stationary observation |
| Pi/edge authorization | 20 Hz, local valid permit gap <=150 ms, original TTL <=250 ms; clock uncertainty <=50 ms | capture/send/receive/accept age upper bound and misses, no stale renewal |
| Pi local reactive loop | ~20 Hz fresh proposals, p99 computation <=10 ms candidate, no missed 50 ms control period in soak | steady timer/callback jitter; compare actual ESP loop and serial schedule |
| Phone gaze/face metadata | visible gaze p95 <150 ms; metadata <=15 Hz, max usable age 500 ms for AV/non-safety perception | external stimulus/presentation and capture timestamp mapping |
| Parked feedback | local cue p95 <300 ms; networked press feedback p95 <=500 ms candidate | button→MCU/Pi/bridge/sound/visible, calibrated external capture |
| Dual-camera fusion | <=100 ms pair skew including clock error; observation age <=500 ms, <=5 Hz semantic output | mapped capture times/error, drop unpaired stale, quality |
| STT | end of utterance→final transcript p95 <=1.5 s H on short phrases | real end-of-speech/arrival, model/queue separately |
| TTS | text ready→first audible cue p95 <=1 s H; sync <=100 ms candidate; no underruns | native model + transfer + phone audio, external reference |
| Conversation | end of user cue→first meaningful response <=3 s p95 H for short tasks (rules faster); hard timeout 5 s H then fallback | full stage timeline including STT, model first token, TTS, output; overlapping stages not double-counted |
| Semantic vision | capture→validated result p95 <=500 ms H for optional slow scene inference; discard expired input | time capture, transport, queue, inference, return/validation |
| Head reconnect | first valid heartbeat/usable restored session <=5 s target after link restored | measured outage boundary, no old session playback |
| Broker policy | 100% rejected unauthorized external data/motor intent; >=99% schema-valid outputs for supported synthetic workload H | include fail cases and timeout denominator; deterministic negative tests all pass |

These are learning/availability budgets; physical limits require Rev A
test evidence. Inference and interaction targets are not drive-authority
timeouts. Allocate request budget explicitly, e.g. semantic vision
500 ms candidate = capture/preprocess 70 + transfer 60 + queue 50
+ compute 220 + postprocess/return 60 + reserve 40 ms; measured tail
components not assumed additive percentiles. Dialogue uses separate
deadline and first meaningful cue, never prolongs motion. Log actual end
to end and stage breakdown; overlapped streaming may reduce sequential
sum. Energy: integrated joules/task (W × seconds under measured conditions),
phone battery delta proxy with uncertainty; throughput req/s & bytes/s,
deadline misses, stop frequency, availability useful completed/attempted,
correctness, actual cost and privacy decisions.

Illustrative full-system run-manifest design (JSON/CSV or YAML). Existing E1/E2 profiles and campaign reports define their actual recorded formats; this example does not imply those experiments lack manifests:
```text
run_id, date, stage, scenario, seed, robot_id (opaque)
repo_revision/dirty_manifest, interface/protocol/model/policy versions
OS/runtime/image digest, compute unit, worker location, cold_or_warm
input_corpus_id, input_shape, size_bytes, rate, configured_network_profile
qualified_mode, motor_off_or_dummy, ambient/temperature, charge state
clock mapping/uncertainty, measurement equipment and sampling interval
sample_count, outcome_counts, units, thresholds and confidence intervals
```
Per-request/trace row:
```text
run_id, trace_id, request_id, attempt_id, interaction_epoch, task,
provider_id/model_digest, reason, capture/send/receive/enqueue/start/end/
return/validate/playout timestamps with clock domain, valid_age_upper_ms,
queue_ms, inference_ms, transfer_ms, total_ms, bytes_in/out,
deadline_ms, status, quality_metric, late_drop, fallback, cold
```
Per-control row: boot/arm/goal IDs, accepted/rejected original sequence,
clock error, TTL remainder, valid gap, MCU challenge/lease, fault reason,
hardware status, commanded vs measured speed, stop confirmation and measured
distance/time with uncertainty. Sample control events/metrics on Mac,
bounded counters/ring on Pi, not disk writes in safety loop. Enable
rosbag2 allowlist for `safety/state`, `safety/events`, range status,
motion status, odom, diagnostics and inference metrics with agreed
privacy (synthetic only if odometry could reveal private route); no
raw camera/audio, credentials or grants/signature blobs. Export aggregate
table, not private run manifests. Monitor recorder drop/CPU, compare
recording off/on, recording is optional and cannot slow control.

Useful artifacts for future experiments: sanitized JSON/CSV metrics,
paired comparison plots (latency distribution and ECDF/tail, quality vs
energy, p95 vs request rate, bytes/task, resource timeline), fault
matrix, experiment seeds, version manifest, model licenses/digests,
FAIL/NOT RUN reasons and recommendations. No fabricated result table.

## 8. Decision rules and implementation order

- E1/A gates reference semantics; E2/B gates actual minimal Pi graph, security
  integration and measured availability. Non-motion isolated preparation may
  overlap A; preserve negative controls and all original deadlines under stalls. If stops frequent, quality/availability
  poor, remain parked and improve link/placement; no relaxed safety caps.
- E3 gives usable parked experience without movement; H1 unresolved
  acoustic/thermal/profile issues may change role/feature selection.
- E4/E7 choose placement by measured quality and resource margin, not
  topology fashion. Phone metadata preferred if adequate; lower camera
  and Pi worker remain optional. Keep preloaded/rules fallback.
- E5/E6 demonstrate dynamic placement and offline fallback using synthetic
  cloud first; provider not eligible if privacy, quality, cost or
  deadline fails. No WAN is mandatory for normal operation.
- E8 validates coexistence; move workloads off Pi and shed media before
  compromising control. Charge only after electrical gate.
- E9/E10 require applicable A/B and integration acceptance, **all physical engineering gates**, C measured independent temporal cutoff before controlled floor motion, and D measured physical-mode qualification, no unauthorized motion,
  no stale restart, review of stop distances/forces/coverage before any
  use near people; my permission and caregiver permission are required separately.
- E11–E12 compare frontier and publish quantitative evidence. Keep
  reproducible rollback configuration: deterministic parked interaction,
  baseline Mac AV, lean Pi ROS runtime and hardware OFF. No extra purchase
  or paid service for planned synthetic/local baseline.
- E13 is an explicitly planned but optional post-V1 learning experiment;
  parked/offline preparation may start earlier. It is not a V1 release
  gate or a hardware purchase commitment. Live trials require E9/E10,
  E13 mapping/localization/plan gates, and separate approval.

Implementation sequence, with current progress: interface IDL and desktop contract harness have scoped E1/A acceptance; a partial Pi/edge typed runtime with disconnected stub exists but does not close B. Next separately authorized work targets the measured E2 availability/causal gaps, deployed trust/recovery, representative resources and soak; H1
and dual-camera diagnostics; inference broker and mock workers; MCU/serial
firmware after qualified electrical design; restrained safety verification;
classical motion; only then advanced vision/policy. No software or
configuration changes made by this documentation task.


## 9. E13 Post-V1 visual SLAM and Nav2

**Added 26 Dec 2026 · Planned research, not implemented or measured.**
Objective: regain the mapping, localization and goal-directed navigation
learning opportunity originally planned with lidar, starting exclusively
with existing hardware. Test whether camera-based positioning can provide
Nav2 with sufficiently accurate and timely state and environmental
representation, and quantify what is lost/gained versus the reactive
baseline. Neither a successful SLAM demonstration nor a valid route plan
constitutes physical collision-avoidance validation.

### Architecture and scope

- Existing iPhone front cameras capture local-only timestamped imagery for
  visual odometry/SLAM; Mac native or Linux edge processes run the chosen
  visual pipeline, Linux ROS 2 Nav2 and diagnostics. Pi remains the lean
  runtime/gate; ESP32 and independent hardware retain all stop authority.
- Begin with one camera; compare upper and lower separately, then test
  asynchronous multi-view fusion only if measured extrinsics, frame timing
  and overlapping/usable features justify it. Monocular visual odometry
  has scale ambiguity; wheel odometry or independently measured metric
  references may establish scale, but single-channel encoders and slip
  limit confidence. Do not treat the two upward-looking phone cameras as
  a synchronized stereo pair. No IMU feed assumed.
- Current HeadApp implements face metadata, not the snapshot/streaming
  capture path needed for visual SLAM. E13 needs an explicitly authorized
  new camera-data capability: capture-time monotonic stamps, frame sequence,
  intrinsics/extrinsics and validity, latest-frame bounded delivery directly
  to Mac. Existing optional 0.5–2 fps JPEG snapshots are not assumed
  adequate for SLAM. Experimentally characterize usable rate, resolution,
  blur and compression (e.g. 5–15 fps candidates only in isolated parked/
  hand-carried tests after E2/E7); qualify coexistence before movement.
  Keep media off Pi and separate from motion permit traffic. No change to
  the default metadata-only profile or privacy policy.
- Select an open-source visual SLAM candidate compatible with owned
  hardware, ARM64/macOS or Linux container, ROS 2 Jazzy adapters, licensed
  public fixtures and camera inputs. No particular package presumed to
  support these old phones, compute budgets or both views. The previous
  SLAM Toolbox/AMCL laser-based pair is not a drop-in visual alternative;
  do not generate a fabricated dense LaserScan from sparse sonar readings.
- Provide exactly one authority per transform: continuous
  `odom -> base_link` from qualified local state estimation; visual
  localization/SLAM supplies or is adapted to `map -> odom`;
  measured static optical/sensor transforms. Respect capture timestamps,
  covariances/quality and tracking-lost status; reject stale/discontinuous
  pose. Build or supply a qualified metric 2D occupancy grid and obstacle/
  range representation to Nav2, including unknown cells. A sparse visual
  landmark map alone is **not** a valid occupancy/costmap. Evaluate
  available Nav2 range layer or other measured sensor adapters only after
  checking actual Jazzy compatibility and coverage; no missing-echo
  clearance and no assumptions that image features establish free space.
- Use isolated Nav2 graph for simulation, replay and shadow outputs at
  first; no connection from raw planner/controller output to serial.
  Future qualified adapter must obey the
  [motion contracts](turtle-duo-ros2-contracts.md#3-qos-and-topic-directory),
  original timestamps, fresh permit, bounded scope and local veto.
  Disable autonomous reversing/recovery/spin and automatic restart in
  physical trials unless separately engineered and approved. Do not treat
  a multi-segment Nav2 goal as authorization to extend the existing
  one-primitive V1 grant. If needed, separately design and approve a
  bounded multi-step authority contract; until then only independently
  authorized primitives or shadow outputs.

### Progressive sub-stages and decision gates

| Sub-stage | Experiment | Proposed acceptance criteria (H; no measured values yet) |
|---|---|---|
| E13a: offline feasibility | Review model/package compatibility, replay public/synthetic visual sequences on Mac; compare wheel-only and visual trajectory estimation. | Reproducible versioned run, valid tracking status and metric reference, no new purchases; unsupported combinations marked NOT RUN. |
| E13b: capture and calibration | Existing phones parked/securely held, motor rail OFF; fixed test targets, known distances, different light/texture, capture timing and single vs dual view. | Intrinsic/extrinsic calibration for exact mode; report reprojection error (candidate <=1.5 px median), actual FOV/occlusion, frame gaps, clock uncertainty, dropped frames, actual bytes/s and thermal; no invented synchronized frames or unsupported depth. |
| E13c: metric visual odometry and SLAM | Motor OFF hand-carried secured mock-up or replay first; later qualified dummy acquisition under E9/E10 if needed. Repeat measured short paths and loops, compare encoder-only, single-camera visual and visual+wheel/second camera if viable. | Initial test target: >=10 runs on controlled 5 m path/loop, metric endpoint error <=0.25 m, measured heading error <=10°, scale error <=10% on surveyed segments; report absolute/relative trajectory error where ground truth exists, tracking-loss fraction, closure/relocalization success and pose age p95 <=200 ms candidate. Do not hide lost tracking by dropping trials or using scale alignment as metric success. |
| E13d: mapping and Nav2 shadow | Compare surveyed test-zone occupancy/unknown coverage and manually defined reference map versus visual-derived map; global plan and local proposals in simulator/replay, then live shadow with no actuation; vary lighting, camera loss, link stalls and unknown/blocked sectors. | Coherent metric TF and costmap with uncertainty, no falsely cleared unknown/occupied test cells in evaluated permitted path; >=10 eligible synthetic/replay goals, report planning success/route error and CPU/memory/link/AV load; all injected stale/invalid poses and prohibited motion proposals rejected. |
| E13e: conditional controlled Nav2 trials | Only after E13a–d and all physical E9/E10 gates pass, separate approval, adult-supervised dummy on the qualified test envelope; start at crawl; Nav2 proposes through adapter. Compare with classical baseline on same eligible bounded scenarios. | >=10 eligible supervised dummy runs, report goal success, endpoint error (candidate <=0.15 m for reachable surveyed goals), time, interventions, stops and resource load; zero unintended motion/contact in normal trials, no stale restart, preserve independently measured safety response. Remain in shadow/parked if scope, coverage, link or localization cannot qualify. |

Metric thresholds are preliminary learning targets, not a basis for
relaxing any Rev A control limit. Refine localization tolerances against
actual footprint, clearance, stopping error, ground-truth uncertainty
and test scenario before trials; report denominators and all failed runs.
Use existing measurement tools, known marker spacing and measured
trajectory endpoints; report limited ground truth honestly rather than
claiming continuous absolute pose accuracy from sparse measurements.
Inject feature-poor/reflective surfaces, motion blur, camera dropouts,
clock skew, false loop closures, relocalization jumps, map inconsistency
and link stalls in safe replay/simulation before any physical use.
A tracking-lost or invalid map state must prevent new Nav2 proposals;
if an active task relies on localization, discontinue it and require
the existing fresh authorization/rearm process. No planner recovery or
localization correction bypasses the independent safety system.

### Outputs and go/no-go

Write a future sanitized benchmark report with candidate versions,
capture/calibration configuration and uncertainty, map/pose quality
and eligible goal success rates; compare single-camera, dual-camera,
wheel-only and fused methods, edge processing latency/bandwidth, thermal/
power and control-deadline coexistence. Use synthetic/public image
sequences where possible; actual household frames, maps, feature maps,
routes and calibration-plus-location records remain private, short-lived
and explicitly consented, never public Git or a cloud endpoint. No
automatic collection of people or identifying imagery.

Decision: (1) retain reactive-only if feasibility fails; (2) retain visual
odometry/mapping as research if Nav2 inputs or physical constraints fail;
(3) adopt Nav2 later only through a separately approved technical scope
and qualified motion contracts. Nothing in E13 adds a lidar, IMU, camera,
GPU or paid service to the V1 bill of materials. A failed result is useful
evidence; do not purchase a sensor automatically.

Technical references: [Nav2 state estimation and lidar independence](https://docs.nav2.org/rolling/getting_started/navigation_concepts/state_estimation/),
[Nav2 environmental representation](https://docs.nav2.org/rolling/getting_started/navigation_concepts/environmental_representation/),
and [Jazzy mapping and localization tutorial](https://ros-navigation.github.io/mkdocs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/sensors/mapping_localization/).
Verify exact installed Jazzy interfaces and implementation package support
during E13a; these references do not validate Turtle Duo's sensor geometry.
