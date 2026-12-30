# Turtle Duo V1 — E2 qualification by flow

**Revision E2-FLOW-1 · Prepared 28 December 2026 (UTC); adopted prospectively from 28 December 2026, 23:28:39 UTC · Qualification pending.**

## TL;DR

The approved test strategy evaluates motion authority, optional inference, stationary audiovisual interaction and monitoring separately. Each flow needs its own reliability evidence; no safety requirement or historical failure is changed.

I requested preparation and documentation of this review after the
[communication root cause analysis](turtle-duo-e2-root-cause-analysis.md).
This document records the adopted allocation of **E2/B acceptance to
flows**, prospectively from the approval above. It is not a new experiment
result or an approved runtime replacement. It supplements the [roadmap](../platform/turtle-duo-roadmap.md#acceptance-dimensions-ad-explicitly-approved-gate-amendment-27-dec-2026)
within B; A/C/D and all safety/authority invariants remain unchanged.
**B remains OPEN / NO-GO.** No new task, deployed security boundary, motion mode,
Pi worker or physical integration is accepted by preparing this document.

The [E1 decision](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance),
[reference profile](turtle-duo-e1-profile.md), [ROS 2 contracts](turtle-duo-ros2-contracts.md),
[architecture](turtle-duo-distributed-architecture.md) and
[safety requirements](../platform/turtle-duo-safety.md) are unchanged.
The allocation changes no existing encoding, endpoint, QoS, timer, clock-map,
authority, deployment or physical-safety requirement. New directed fixture
implementation and execution are documented separately in the flow results.

## 1. Adopted allocation

Evaluate transport characterization, non-authority inference service quality and
the actual motion-authority path separately. A generic echo benchmark continues
to report its original RTT/loss/stall targets and verdict, but does not by itself decide whether every inference task or the actual motion path is
qualified. Motion availability must instead be demonstrated on the original
authenticated grant/permit, gate and disconnected serial-stub path, with every
applicable deadline and protection intact. A favorable inference or echo result
cannot compensate for a failed authority, resource, security or recovery test.

The adopted change concerns a **non-safety surrogate's role in gate B**, not
motion freshness or fault handling. Historical criteria, verdicts and decisions
remain as recorded; only new scoped decisions use this allocation.

S0/S1/S2 describe functional roles and timescales here, not safety classes.
Classification follows actual data dependencies and failure effects. A host
may run slow planning and also a time-sensitive authorization gateway. A fast
S1 policy can be necessary for a control loop; calling it inference does not
make its output optional. The independent physical veto/watchdog is not replaced
by a learned S0 controller. Learned physical motion policies remain outside V1.

## 2. Invariants and explicit exclusions

| Existing requirement | Treatment in E2-FLOW-1 |
| --- | --- |
| ROS 2 runtime on the Pi; distributed inference as a project objective | Required. Native inference/RPC does not remove the ROS runtime or typed integration obligations. |
| Live independent edge permit during V1 movement | Required. The host gateway remains in the authorization dependency even if all model workers are S1/S2. No cached intent, local timer or inference result can synthesize its renewal. |
| Permit source period 50 ms / 20 Hz; receive-silence ceiling 150 ms; origin TTL at most 250 ms | Unchanged, including the canonical exact-boundary rules, applicable clock/credential/context validity and conservative remaining lifetime. No delivery ACK renews authority. |
| Clock exchange and map trust | Original authenticated profile, RPC/map age, uncertainty and drift rules remain. The initial 50 ms uncertainty and 1 s map-age bounds are not expanded. A new task deadline cannot preserve an unusable authority map. |
| Original deadlines through proposal, enqueue and serial write | Immutable minimum of all required original deadlines, including evidence, goal, map, credential and session bounds. No relay re-stamping, queue residence or retry extends them. |
| Local serial lease and independent watchdog at most 150 ms in their applicable windows | Unchanged; actual electrical qualification belongs to C/E9, with tolerance and measurement uncertainty. E2 software observations do not discharge C, and these intervals are not blindly added. |
| Physical OFF/ARM, NC/local vetoes, sensor freshness and one primitive per arm | Unchanged. Unknown, contradictory or stale required evidence inhibits. Inference cannot declare a physical safety zone clear. |
| Authentication, anti-replay, exact epoch/session/goal binding, exclusive writer and privilege separation | Unchanged. Models cannot sign grants/permits, open the actuator path or obtain authority credentials. Namespace/domain separation is not authentication. |
| Fault retirement and recovery | No automatic resume, retry of motion, reverse or rearm. Restored communication/provider output cannot revive a retired context. New physical ARM and fresh caregiver-authorized goal remain required. |
| Hardware, workload and qualification gates | Existing resource, deployment-security, physical/electrical, phone-health, charging, cost and explicit release gates remain. No purchase, account/provisioning or persistent configuration change is authorized. |

The generic echo probe and signed E2 surrogate remain diagnostic tools. Neither
is the actual E1 grant/permit implementation. R10 echo success does not select
R10 for `motion/permit`: the current canonical QoS and E1 fallback guards remain
unchanged. A QoS or queue-policy implementation change requires separate review
and affected validation, not adoption through a benchmark's favorable result.

## 3. Flow classification and acceptance allocation

Register endpoints and their dependencies **before** a campaign. The same
message cannot be called optional after its loss has invalidated a goal.
The following IDs are test/reporting categories within E2, not new A–D gates.

| Flow | Function and examples | Proposed qualification measure | Required failure behavior |
| --- | --- | --- | --- |
| F0 — motion authorization and its trust inputs | Authenticated grant, live `motion/permit`, pairing/clock exchange and credential/session validity; caregiver gateway to Pi authority | Original valid-permit silence and origin-age bounds; effective immutable expiry and clock trust; positive admission/renewal controls, unexpected retirement count, actual denial and supervised replacement | Missing/invalid authority or unusable clock inhibits and retires under the original policy. No grace period for model work or host/VM suspension. |
| F1 — local control and serial path | Pi authority/controller/gate, required hardware-state/range/wheel evidence, exclusive IPC and gateway to disconnected MCU stub | Original evidence ages and all proposal/enqueue/write/challenge/ACK/processing deadlines; actual queue/backpressure traces; zero missed required control deadlines under the qualified normal workload | Stale/unknown state or blocked/partial transport is terminal as defined by the existing contracts. No fresh nonzero retry; ACK is not proof of stationary wheels. |
| F2 — goal, stop and terminal lifecycle | Bounded action admission/cancel, supplemental stop requests, terminal status and fresh-session recovery | Correct authenticated context, admitted bounds, eligible causal fault controls, terminal-once and confirmed/unknown outcome; original lifecycle deadlines | Reject invalid/new authority after retirement; never queue a later motion or re-execute on reconnect. A service response/UI status is not permission or physical stop evidence. |
| F3 — task-required observations or services | Any modality/observation whose validity an admitted goal actually requires, including an otherwise optional worker used as a required input | The stricter applicable original evidence, snapshot, task and authority deadlines; dependency-loss tests. A slower model budget cannot extend a required observation's freshness | Stop/invalidate or deny admission when required data is absent or unusable. No camera/model substitution for local safety sensors. Remote learned motor proposals remain disabled baseline. |
| F4 — non-authority inference | Native worker/broker requests, scene hypotheses, dialogue and suggested intentions not required by an active primitive | A predeclared task profile: correct on-time result rate, quality, end-to-end deadline, cancellation, bounded queues, stale-result rejection and explicit unavailability | Rules/eligible fallback/unavailable only within the original task deadline. No automatic new goal or renewed permit. If the task becomes required for a goal, classify that dependency as F3 before admission. |
| F5 — parked interaction and AV | Eyes/mouth, cues, synthetic green events, scoped microphone/playback and optional metadata | Existing H1/E3 task/interaction timing, permissions, deduplication, acoustic/display evidence and reconnect/thermal criteria as applicable | Safe-state and explicit unavailable cues; no old utterance/event resumes on reconnect. Green motion-stop handling remains local and independent. This category does not relax charging/S13. |
| F6 — telemetry, recording and observers | Non-authoritative status displays, experiment metrics, diagnostic echo streams and audit capture | Bounded observer cost, drop/high-water counters and sufficient provenance for the claimed result; existing payload/rate limits | Optional recording may be shed before authority/control. Missing acceptance evidence means INCOMPLETE/NOT RUN, never an inferred PASS. Loss of a UI/audit copy cannot erase a locally latched fault. |

Provider placement does not change authority ownership. A cloud or Mac model
returning a plan is F4 only while it is non-authoritative; no model output
directly becomes a grant, permit or actuator command. A goal still requires
the independent live host permit and all original local evidence even when
its classical primitive does not require continuous model inference.

## 4. Retained criteria and adopted use

| Criterion | Current recorded use | Adopted prospective use | What does not change |
| --- | --- | --- | --- |
| Echo RTT p95 at most 100 ms / p99 at most 250 ms; loss at most 1%; original 250 ms no-echo diagnostic criterion | Link comparison, retained original verdicts and current E2 gate record | Mandatory characterization with original PASS/FAIL reported. No standalone inference or motion acceptance decision from this surrogate alone. Persistent failures still require explained traces and actual-flow qualification | No edited probe evaluator, deletion of a failed cell, or replacement of its denominator. RTT is not origin age; RTT/2 is not a freshness proof. |
| F0 valid silence at most 150 ms; origin-age upper bound at most 250 ms | Actual authority requirement | Remains mandatory for normal qualified operation of the actual authenticated path | No tolerance, averaged/percentile replacement, slower permit cadence or extension to a queued/old envelope. |
| F1 original local control/serial/evidence deadlines | Required actual-platform integration evidence | Remains mandatory; record actual creation, admission, queue, write, ACK and processing stages under the declared concurrent workload | C/E9 independently proves actual local lease/watchdog electrical behavior. A fake MCU result cannot release hardware. |
| Inference latency/loss | No uniform model-specific qualification established by an echo run | F4 uses the task's declared deadline, output-quality and useful-result criteria. Latest-only streams may supersede old samples when explicitly registered; requests and authority are not silently coalesced | Existing typed observation validity still applies. A task deadline never renews a stale source observation or motion envelope. |
| Failure, restoration and operation quality | Fail-closed recovery plus B availability obligations | Report useful-operation time, admitted/completed tasks, unsuccessful positive controls and unexpected terminal stops, alongside all original protection checks | A safe stop is not a successful task. Frequent safe stops do not demonstrate useful motion availability. No automatic rearm to improve a score. |
| Resources, deployed trust, repeats and soak | Existing Phase 3/E2 thresholds and integration requirements | Retained for every claimed deployment/mode and its declared load. Non-motion claims cannot substitute for qualification under an active authority path | No OOM/sustained swap, resource/core/deadline failure, flag/reboot or observer blind spot is waived by an inference success. |

An isolated lost sample at a nominal 20 Hz does not establish a violated
150 ms valid-silence bound; conversely a good aggregate loss percentage can
hide a fatal burst, stale mapping or expired original envelope. Only actual
authenticated eligibility and remaining deadlines decide whether authority
continued. The earlier lossy echo runs establish neither that F0 passed nor
that it must fail at the same percentage.

Normal qualified F0/F1 windows must satisfy their original timing/validity
requirements and contain **zero unexpected authority retirements** or missed
required control deadlines. Intentional stops, finite normal completion and
fault injections are predeclared and reported separately. An induced outage
can pass its fail-closed fault test while still being unavailable; it cannot
be counted as a normal-operation availability success. Positive-control failure
before injection leaves that fault test unqualified.

## 5. Per-task inference profile and W0 reference condition

No inference task passes on an unspecified deadline or an average latency.
Each profile must freeze: task/schema/model or deterministic-worker revision;
synthetic/licensed corpus and quality floor; request/stream semantics; original
deadline and input validity; offered rate and burst pattern; in-flight/queue/
byte bounds; worker placement and resource cap; allowed fallback/retry;
cancellation and duplicate handling; normal and fault outcome denominators;
required versus optional goal dependency; and permitted data/identity roles.
Missing fields mean **NOT QUALIFIED**, not an inferred exemption.

The following is a concrete **W0 reference acceptance profile**, not a
deployed endpoint, new ROS contract, model benchmark or motion authority.
The exact worker, transport and implementation revision must still be frozen
in its registration before execution; no unregistered variant can claim its result.
Numbers here apply only to an opaque non-motion synthetic request/echo task;
they do not widen any perception or motion TTL.

| Candidate W0 profile field | Adopted reference value / acceptance |
| --- | --- |
| Work and placement | Deterministic no-op/echo of a 40-byte synthetic token, exact output comparison; existing native Mac worker or local mock-remote path, recorded separately. No image, physical-state claim, motion vocabulary or production key. |
| Normal offered load | One logical client, 1 request/s; cold start separate, 20 warm-up requests. At least three warm measured windows of at least 300 s and at least 1,000 measured requests per condition in total; extend windows to meet both requirements. Reuse 0.2 and 5 Hz as separate capacity/overload conditions, not pooled into the 1 Hz claim. |
| Task deadline | 1,000 ms from the client's original monotonic creation through queue, transport, worker, returned-result validation and usable result. Reject at expiry; retries/queueing cannot move that deadline. This is not a permit or sensor deadline. |
| Normal service target | At least 99% of offered measured requests return a correct usable result strictly before the original deadline; end-to-end p95 at most 500 ms. Report p50/p95/p99/max and actual counts, including timeouts. These adopted service targets still require scoped measurement; adoption alone supplies no PASS. |
| Quality and bounded state | Every accepted result exactly matches its token and schema. At most one live request, no waiting request and no retry in this candidate profile, consistent with the canonical interactive-modality limit. Busy/overloaded rejection receives an explicit terminal outcome and remains in the offered denominator. No unbounded queue or silent request loss. Offline batch queue allowances are not enabled by this profile. |
| Unavailability accounting | UNAVAILABLE, TIMEOUT, CANCELLED, SUPERSEDED, invalid output and admission/busy rejection are not successful inference. Report successful fallback separately; this no-op profile has none. Preserve scheduled-but-unissued requests as generator misses instead of reducing the denominator to make success look better. |
| Fault and isolation target | In the declared finite corpus, 100% denial/non-use of late, stale-input, malformed, duplicate, wrong-session and revoked/unauthorized results; zero duplicate side effects and zero motion-authority effects. All requests receive a recorded terminal outcome; fault/unavailability indication is bounded by the original deadline. |
| Overload and worker loss | At 5 Hz or a delayed/crashed worker, bounded explicit degradation is required, not the normal 99% success target unless 5 Hz is separately advertised and qualified. Restoring a worker does not revive expired requests or any motion context. |

Use the [existing experiment register](turtle-duo-inference-experiments.md)
for actual vision, speech, dialogue and AV task targets and quality measures.
Their model/corpus choices and unqualified capabilities remain pending. A
W0 service result cannot qualify those tasks, enable an optional Pi model
without the resource gate, or permit physical motion. Task-specific input
freshness, including the original typed observation validity, always dominates
a longer service deadline. Never re-stamp an old capture as new evidence.

## 6. Required measurements and decision record

For F0/F1, freeze the actual accepted E1 reference implementation/profile in the
disconnected E2 deployment; add provenance outside its semantic implementation.
Record expected release, callback entry, original creation, publish return,
receiver entry, authentication/sequence/map decision, effective accepted
deadline, retirement reason, proposal/enqueue/write/ACK and stub processing.
Record queue depth/high-water and observer losses with bounded buffers. Do not
infer these stages from a single RTT or a diagnostic retirement print.

Use receiver-local monotonic timing and the original authenticated mapping with
uncertainty for origin age. Count first/trailing silence where the context is
actually required and eligible. Record admission delay and unsuccessful positive
controls separately; never omit them as warmup or count post-retirement arrivals
as recovered availability. A retired session cannot be silently reset inside a
measurement window. Record planned idle/closed intervals and productive/eligible
time so filtering cannot hide stops. Long runs must not lengthen a primitive:
each repeated bounded goal still needs the required fresh test ARM/grant/context.

Keep separate denominators for offered/scheduled, emitted, transport-returned,
authenticated-valid, admitted/effective, on-time useful and retired/ineligible
events. A positive service response or receipt ACK is not physical stop proof.
Use the existing profile boundary/equality semantics without changing E1.

For every flow claim record configuration/source/image/firmware and task profile
revision, packet/application size, actual route and radio state, boot continuity,
warm/cold distinction, sampling/observer conditions, repeats, uncertainty,
tails/maxima, failures and explicit coverage gaps. Publish only synthetic labels
and sanitized aggregates; no endpoints, raw household media or private links.
Use confidence/uncertainty appropriate to sample size and correlated bursts;
a short zero-loss window supplies no general hard bound.

Claims are attached to a **configuration, mode, workload and flow/task profile**:

| Claim scope | What could be concluded after suitable new evidence | What it cannot conclude |
| --- | --- | --- |
| Disconnected parked inference experiment | A declared F4 service/profile may be usable under its own deadline/quality/resource/privacy conditions. Existing separately authorized synthetic research can progress within its scope | Does not accept B for motion, qualify a Pi worker without headroom, waive phone/charging gates or provision production identity. |
| Actual disconnected motion-foundation qualification | F0/F1/F2 and every required F3 dependency plus shared resources/security/recovery meet the original contracts on the intended Pi/edge and stub configuration, including representative concurrent inference | Does not prove C electrical timing or D physical safety. A generic signed surrogate is insufficient. |
| Physical movement mode | Only the original roadmap's relevant accepted A/B, deployed trust, C/D and my explicit release can permit that mode | No physical acceptance is supplied by this proposal or by changing an echo metric's classification. |

These are scoped report conclusions within B, not alternative routes around
the roadmap. There is no weighted average across flows or A–D. A missing required
flow, absent clock proof, unknown resource result or missing security evidence
keeps the affected claim OPEN / NOT QUALIFIED.

## 7. Targeted validation sequence

Preparation is complete and I have authorized directed disconnected
validation under this allocation. Execution status and limitations must be
recorded separately in the [directed results](turtle-duo-e2-flow-results.md).
No full acceptance campaign is scheduled or launched by the adoption.

1. **Register and review dependencies.** Freeze F0–F6 and the proposed task
   profile, admitted mode and deployment manifest. Show which Mac process owns
   the caregiver gateway and which workers cannot access authority. Keep
   `motion/remote_proposal` disabled and use synthetic credentials/stub only.
2. **Trace the actual queues before selecting a correction.** Reuse the existing
   probes, counters and burst reproducer. Compare regular 20 Hz with two sends
   per 100 ms; BE1 versus R1 changes reliability only, R1 versus R10 changes depth
   only. Buffer versus stream is a separate observer factor. These are isolated
   diagnostic configurations, not a change to canonical motion QoS.
3. **Run targeted actual-profile controls.** Use the accepted reference profile
   unchanged on the actual Pi/edge and disconnected stub. Prove successful
   admission/live renewal and original deadlines, then delayed/old/replayed/
   malformed inputs, blocked/partial transport, credential/clock faults and
   explicit fresh replacement. Require eligible positive controls and actual
   observed injection/effect; the historical 2/10 eligible pauses do not close
   the ten-eligible-repetition obligation. Fix and verify the existing echo
   teardown defect separately; keep every earlier exception and FAIL.
4. **Separate inference quality from authority contention.** Qualify the declared
   F4 task alone, then run identical requests with the actual F0/F1 graph and
   stub active. Add worker delay/crash/load one factor at a time. Optional load
   must be rejected/shed before it invalidates a normal-operation authority or
   resource claim. Keep normal-operation and intentional-fault outcomes apart.
5. **Authorize only a justified affected campaign.** After a concrete reviewed
   correction and repeatable targeted improvement, perform the remaining
   applicable E2 qualification at the existing minimum three warm five-minute
   repetitions, representative one-hour soak, required causal fault/recovery
   counts and unchanged resource/security criteria. The W0 profile also needs
   its declared sample count. Do not repeat every old cell merely to find a
   favorable run; do not reduce required coverage to the short diagnostics.

No model download, paid provider, new hardware, real phone/media/charge test,
account/provisioning, reboot or interface change is authorized by this sequence.
Existing separately authorized disconnected activities retain their scope.
Physical C/E9 and D activities require their original distinct release gates.

## 8. Historical evidence and adoption record

The [E2 results](turtle-duo-e2-results.md),
[27 December bench aggregates](turtle-duo-e2-bench-20261227.json),
[RCA](turtle-duo-e2-root-cause-analysis.md) and
[28 December diagnostic aggregates](turtle-duo-e2-rca-bench-20261228.json)
remain byte-preserved by this documentation change. Nine normal echo FAILs,
nine signed-surrogate FAILs, long-run failures, unsuccessful positive controls,
clock rejections, teardown exceptions and all later diagnostic outcomes retain
their original criteria, counts, dates, configuration and limitations. The
Ethernet state I prepared and power cycle remain comparison confounders;
the result is not relabeled as an isolated RF test.

Under this adopted policy a new test can qualify a particular flow
despite a retained diagnostic echo FAIL. That is a **new scoped decision with
new qualifying evidence**, not a conversion of an earlier FAIL into PASS.

| Decision item | Present record |
| --- | --- |
| Preparation of E2-FLOW-1 | Requested by me; documented here. No runtime execution or gate adoption implied. |
| Prospective allocation change | EXPLICITLY APPROVED / adopted E2-FLOW-1 from 28 Dec 2026, 23:28:39 UTC; see [R07 adoption](../platform/turtle-duo-review.md#r07-follow-up--e2-flow-1-adoption-and-directed-validation). No historical recalculation or safety change. |
| Actual implementation and new qualification evidence | Directed disconnected validation authorized; see [results](turtle-duo-e2-flow-results.md). Adoption alone qualifies no flow or profile. |
| A/E1 | Unchanged accepted isolated reference scope and all historical FAILs preserved. No source, profile, tests, oracle, boundary rule or semantic criterion changed. |
| B | OPEN / NO-GO for accepted motion-capable runtime; preparation of an inference profile is not motion acceptance. |
| C / D | OPEN; all physical/electrical/temporal limits and dependencies unchanged. |

An adoption record must name the approved profile/flow scope and the surrogate
metrics whose gate role changes, retain every invariant in section 2 and identify
what was pending at adoption. Subsequent implementation and measurements must
link their own dated evidence: the [typed E2 subset and v10 timing continuation](turtle-duo-e2-authority-integration.md) now exist, while qualification remains incomplete. Runtime deployment, acceptance completion and physical release are
distinct later decisions. No commit or push accompanies this adoption.
