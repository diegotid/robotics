# Turtle Duo V1 — execution roadmap and acceptance gates

**Gate allocation approved 27 December 2026 · Status reviewed 30 December 2026, evidence through 29 December · Physical and commercial gates not released.** This replaces the [historical custom-base phase plan](historical/phases.md). It organizes existing requirements, not new implementation/purchase authorization. All acceptance targets reference [technical baseline](turtle-duo.md), [safety matrix](turtle-duo-safety.md), [technical BOM](turtle-duo-bom.md), [contracts](../software/turtle-duo-ros2-contracts.md) and [experiments E0–E13](../software/turtle-duo-inference-experiments.md). Only the dated evidence cited below establishes executed work: A is accepted for its isolated reference scope; B remains OPEN / NO-GO and C/D remain OPEN. Other tests are pending, not implicitly passed by the phase plan.

## TL;DR

Software behavior has been accepted only in the isolated reference lab. Distributed-runtime reliability, physical stop timing and robot integration remain open; disconnected work can progress, but movement requires the relevant safety gates.

```mermaid
flowchart TD
  Z["0 · Free inventory, FOV, AV mock-up"]
  A["2 · E1 / A: reference semantics"]
  Q["1 · Engineering + commercial release"]
  P["3 · E2 / B: Pi runtime + security / parked AV"]
  M["4 · Authorized kit: unpowered fit / dummies"]
  E["5 · E9 / C + D: restrained qualification"]
  L["6 · Bounded floor movement"]
  I["7 · Inference experiments (parked first)"]
  F["8 · Integrated supervised demonstration"]
  Z --> Q
  Z --> P
  A -->|accepted motion foundation| P
  A -.->|isolated preparation may overlap| I
  Q --> M
  M --> E
  P --> E
  E --> L
  P -.->|Pi workers require measured E2 headroom| I
  L --> F
  I -.->|qualify only capabilities enabled for release| F
```

Solid arrows are release dependencies, not a serial schedule for isolated work. The E1/A → E2 arrow applies to acceptance of the motion foundation and motion-capable integration, not the start of disconnected Phase 3 work. Quotes/circuit design and isolated synthetic work may start in parallel. Do not grant any real-motion authority in a simulated or disconnected graph. Phase 1 retains its stated engineering/commercial prerequisites; Phase 7 is not a requirement to complete every optional experiment before Phase 8. Dashed arrows identify conditional capability dependencies or permitted overlap, not physical release. Each stage requires my explicit authorization where specified; no stage automatically authorizes spend.

<a id="acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026"></a>

## Acceptance dimensions A–D (explicitly approved gate amendment, 27 Dec 2026)

The [project decision](turtle-duo-review.md#r12-acceptance-gate-realignment--owner-approved-27-dec-2026) adopts the prospective allocation from the [independent E1 review](../software/turtle-duo-e1-independent-review.md#6-proposed-prospective-acceptance-split-owner-decision-required). Report these four gates separately for the exact supported configuration and mode; there is no composite PASS or percentage across them. The previous all-PASS Colima timing matrix is no longer an entrance prerequisite for activities physically incapable of driving. The matrix remains an unchanged regression and characterization instrument; every historical and future FAIL keeps its original denominator, criterion and result.

| Gate | Closure criterion and necessary evidence | Accountable architectural layer / dependencies | Present disposition |
| --- | --- | --- | --- |
| A — semantic and functional conformance | Pinned IDL, interoperable authenticated endpoints, versioned reference profile and supported forward-only subset; strict positive/negative corpus including original/equal/late deadlines, exclusive IPC, all required field-to-veto semantics, terminal-once and UNKNOWN if unconfirmed, no unauthorized numeric output or automatic rearm. Resolve the Phase 2 checklist below; deterministic regressions plus targeted actual IPC/ROS cases with valid control, observed fault and asserted causal outcome. | E1: caregiver gateway issues authenticated grant/permit, Pi authority/gate and private serial gateway enforce their boundaries, reference MCU and independent fake latch enforce their own veto/expiry. No physical or commercial dependency. A PASS required to accept the reference motion foundation. | PASS / ACCEPTED for the isolated reference profile under explicitly approved clock-a2; new clock routes 6/6, affected native 52/52, Linux boundaries 7/7 and retained Jazzy 13/13 PASS. All historical FAILs unchanged. See [A decision](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance). |
| B — availability and robustness under load | Measure positive-control success, valid permit gaps/ages, original command/enqueue/ACK/processing gaps, queue/backpressure, recovery, workload/resource/link and cold/warm tails; meet Phase 3/E2 thresholds on actual Pi/edge and intended router/ROS/disconnected serial stub. Include authenticated replacement/reconnect and fail-closed resource shedding. Retain all Colima misses and investigate evidenced defects; an unavailable controlled run is not successful. | E1 diagnostics; E2 Pi/edge/runtime/transport owners qualify actual workload. Disconnected preparation may overlap A; accepted motion-capable runtime requires relevant A and deployed security gates. | OPEN; Colima availability not accepted, Pi envelope not yet qualified. |
| C — temporal safety | Exact original expiry logic in A; E2 measures actual software gaps without assuming real-time Linux. E9 independently qualifies actual MCU local serial lease and independent hardware watchdog disable within the applicable **150 ms** ceiling, including detection, clock/tolerance, execution, propagation and measurement uncertainty. Record externally observed fault/last-valid-input to electrical disable; separate physical rest and clock-detection windows. | ESP32-S3 safety loop/clock/lease and independent hardware OFF/ARM/NC/watchdog/latch, never dependent on Pi/ROS/inference progress. E9 requires released engineering, Phase 4 mechanics and accepted relevant A/B and E2 integration before restrained qualification. | OPEN; virtual timing FAILs retained; no actual physical bound demonstrated. |
| D — integration and physical safety | Applicable electrical, reset/default-OFF/no-restart, power, charge, real sensors/feedback, braking/coast/force, coverage, retention, stability, guards, accessible parked behavior and qualified operation envelope. Pass applicable S01–S14 with dated measurements, repeats and uncertainty; a separately approved operating mode and supervision. | Phases 1/4/5/6/8, E9/E10: hardware, ESP, Pi runtime, AV and mechanical integration; stage-specific competent testing and my explicit release. C required for controlled floor progression, then D mode-specific qualification; separate user-adjacent approval. | OPEN; no assembled-robot verification. |

Gate A closure is not a timing guarantee or production approval; neither a B nor C failure becomes an A PASS by relabeling the test. B must qualify the actual intended runtime, C and D are non-waivable motion-release gates. Preserve the existing 150 ms watchdog/lease and silence limits, 250 ms origin TTL and all other protections, diagnostic observation criteria and positive controls. No test or deployment is authorized by this amendment alone.

## Phase 0 — no-purchase qualification and inventory (E0, early E3/E7)

**Objective:** reduce uncertainty in existing phones/Pi, accessible fit, tool/charger inventory and cost. **Prerequisite:** intact devices and supervision; traction absent/OFF. **Deliverables:** actual model/build/condition, measured dimensions/weights/clearances, battery and tool/charger inventory privately; cardboard deck Ø170 at nominal z75, padded provisional phone supports and button; actual field-of-view and accessibility record. Inspect phone health before charging; suspect devices remain out of use pending professional assessment. Use native camera proxy first, then actual app-mode diagnostic if needed.

**Acceptance/tests:** measure horizontal and vertical FOV separately at 1 m and repeat at 0.6 m, actual lens offset, pitch, near-floor blind zone, seat/standing-height paper targets and bracket occlusions; upper 15°/lower 30° first, assess alternative fixed holes only if required. 30 min supervised stationary AV/thermal/charge check with healthy devices; no warnings/crashes and actual current, yield and uncertainty recorded. Mock button reach and force, not impact on people. Confirm available tools (including fused meter, current-limited PSU/scope, force fixture, crimp/metalwork access). Record actual inventory/status and invoice/refund information. **Pending:** camera role/FOV, 6s health/service, accessible restraint, exact board and chargers/tools. **Gate:** no new purchases; if health or fit uncertain, stop affected test and review.

## Phase 1 — commercial and engineering release

**Objective:** turn Rev A candidates and new financial reconciliation into one safe, affordable delivered plan. **Prerequisites:** Phase 0 measurements relevant to cost; vendor qualification and identified gaps, availability of required tools or services. **Outputs:** exact kit/motor/encoder and load evidence, controlled current and cutoff/ARM schematic, charge source/switch/feedback/watchdog design, pin map, exact parts/ratings/quotes, mock footprint and costed safeguards/fixture; reconciled paid/actual refunds, all required delivered costs, chosen reserve.

**Acceptance/tests:** reconcile actual seller order and received/refund evidence; validate motor documentation conflict and load/shaft/caster rating, obtain exact current-limited driver and DC cutoff qualification plan. Check all BOM functions, material/tool/service/freight needs, avoid duplicate parts/refunds; choose one supply path. Forecast cumulative ≤500 EUR; preference ≤450 EUR, smaller contingency requires my acceptance. Current reference is **not released**; observed prices or allocations alone are insufficient. No expenditure or return until I approve; preserve packaging before compatibility/disposition decision. Refund actually credited before relying on it for new spend.

**Pending:** exact delivered quotes, return eligibility/net refunds, health/repair, circuit ratings, tool loans and fixture cost. Phase 1 may yield a staged kit-only authorization while actual geometry awaits delivery, but only when projected complete remaining required plan fits and I explicitly approve; stage 4 measurements precede irreversible fabrication, stage 5 circuit release precedes power-on. If no safe within-cap path, stop and request decision.

## Phase 2 — software-only contract lab (E1)

**Objective:** build the minimum typed interface boundary safely before hardware. **Prerequisites:** read current contracts; existing Jazzy environment and mock/sim graph physically incapable of driving. **Deliverables:** versioned IDL, desktop mock Pi/MCU/physical arm, conformance and negative test matrices, recorded versions and test results. Reuse head simulator, conformance fixtures, ros2-link probes and old trace replay; replace prior option B resume and simulated clock oracle. No old geometry/threshold inherited.

**Acceptance/tests:** both Jazzy ends compile compatible types; version/size/NaN/epoch/sequence/expiry/replay/clock/auth/cancel/failure tests, no unauthorized output or automatic resume (S03–S05/S14), no routable actuator API. Validate QoS behavior, private local gate/serial boundary and typed stop. **Reference acceptance:** the checklist below now has scoped A evidence under clock-a2; production identity/security/runtime and physical qualification remain separate gates. The pinned package, authentication primitive and virtual serial boundary are not production release. Software-only authorization only. No procurement dependency or production deployment implied.

**Historical Phase 2 disposition (27 Dec, before final clock-a2 acceptance; preserved):** [results](../software/turtle-duo-phase2-results.md), [focused engineering review](../software/turtle-duo-e1-engineering-review.md) and [independent review](../software/turtle-duo-e1-independent-review.md). Native/deterministic 52/52, final Jazzy 12/12, 30 executor stress and 30 phone-simulator cases PASS; final full process matrix **251/260 PASS, nine FAIL** (seven positive controls, cutoffs 151.574682 / 150.068348 ms). Original 155.034 / 161.563 ms failures and all subsequent campaigns remain evidence with unchanged results. The seven failed controls do not qualify their requested injected fault; the replay cutoff is not established as native watchdog lateness, while MCU suspension is a measured native-wakeup overrun. Conditional model correctness is not a physical 150 ms cutoff. Under the amended gate E1/A remains OPEN on its own semantic evidence, not on the unconditional all-PASS VM timing prerequisite.

**A closure checklist (E1, software-only; satisfied for the accepted reference scope):**

**Explicitly approved clock-a2 correction (27 Dec):** no fixed order is required
between actual clock trust loss and preventive lease cutoff. Apply the
[canonical two-route causal criterion](../software/turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026):
real fault effect, inhibition, detection, retirement, invalid grant/permit
denial and restored-input no-rearm are mandatory in both reachable routes.
Omission-only trust-first is unreachable under the immutable conservative
clock bound; authenticated discontinuity tests the valid-lease route.
No lease extension, margin change or altered 150 ms safety ceiling; all
historical FAILs and all B/C/D criteria remain unchanged.

- IR-S1: I approved exclusively profile-1 wrapped grant/permit MAC (kinds 3/4, no legacy downgrade) on 27 Dec. Implemented; native tests pass. Exercise actual admission and live renewal across pair/epoch changes, reject wrong versions and downgrade. Oracle vectors alone are insufficient.
- IR-S2: carry the immutable minimum of every required original deadline (permit, goal, snapshot, aggregate/individual beam evidence, map and current credential/session freshness) through proposal, enqueue and serial write. Test unequal ages, equality/late expiry during encoding/queueing and mapping renewal without deadline extension; retain independent MCU expiry.
- IR-S3: specify and test the semantic adapter, not just eleven-frame decode. Contradictory, invalid, stale or absent state, OFF/ARM/drive/NC/fault, required beam age/zone and wheel evidence must veto. Explicitly support or reject safety-relevant fields including remaining time; no implied turn/reverse or real odometry/coverage qualification.
- IR-S4: reject partial/blocked/failed writes as terminal transport faults, preserve original deadlines, no nonzero retry as fresh. Local goal retirement and terminal UNKNOWN must not depend on successful inhibit transmission; test failed send and late ACK.
- Close coverage gaps with targeted positive and negative deterministic and actual IPC/ROS regressions: require an authorized positive audit and the existing 250 ms positive control for process fault cases, prove injection receipt/effect and exact outcome/retirement (including replay, credential/clock, queued traffic). Do not count incidental stops or absent injection. Verify denial of old authority/no rearm on restart; successful authenticated replacement and operational recovery additionally qualify in E2. Retain pinned executor/QoS fallback regressions, repeat affected suites on changes, and record any explicitly reviewed/rejected unsupported subset with negative tests. No unsupported safety semantics may be silently dropped.

**Historical 27 Dec semantic follow-up (before clock-a2):** the [earlier A attempt](../software/turtle-duo-phase2-results.md#27-december-2026--dimension-a-semantic-and-functional-closure-attempt) records 68/68 native tests, 8/8 canonical vectors, implemented IR-S1–S4 corrections and initially blocked daemon access. The [later directed integration](../software/turtle-duo-phase2-results.md#27-december-2026--directed-a-integration-validation-and-acceptance-decision) executed the documented 13 × 3 process cases and Jazzy campaign once: Linux affected corpus 43/43, boundaries 7/7 and Jazzy 13/13 PASS; processes **35/39 PASS, four FAIL**. All three clock-loss cases lack required causal evidence (A blocker); one bad-MAC case failed its positive control before injection (B availability, no qualified injection). **A NOT ACCEPTED / OPEN**; B/C/D remain open separately. No full-matrix rerun, criterion change or new endpoint implementation defect established. Original full-matrix evidence above remains unchanged.

**Historical focused clock-loss investigation (before clock-a2):** [dated reconstruction](../software/turtle-duo-phase2-results.md#27-december-2026--clock-loss-causal-investigation) now correlates actual omitted response, immutable map-bound dispatch, matching accepted MCU lease, early cutoff, later trust detection, retirement and restored-link no-rearm in three new cases. The original trust-before-cutoff assertion remains FAIL 3/3; no marker was backdated or alternative predicate substituted. Final directed processes 3/6 PASS, three FAIL; bad MAC is separately 3/3 PASS and its historical pre-injection failure remains B. Linux affected regressions 47/47, oracle 8/8 and boundaries 7/7 PASS. A remains NOT ACCEPTED pending [my review of the ordering conflict](turtle-duo-review.md#r12-follow-up--clock-loss-ordering-conflict-27-dec-2026); no A–D criterion or protection changed.

**Current A acceptance (27 Dec, after clock-a2 approval):** [new directed results](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance)
record clock-loss preventive expiry 3/3 and abrupt clock-step/live-lease
inhibition 3/3 PASS, actual invalid grant/permit denial before/after restored
input, and same-Pi fresh authenticated clock recovery without rearm in model
tests. Affected native 52/52, oracle 8/8 and Linux boundaries 7/7 PASS; retained
Jazzy 13/13 and other IR-S1–S4 evidence remain applicable. **A PASS / ACCEPTED
for the supported isolated reference configuration.** Earlier OPEN decisions
above remain dated evidence; none of their FAILs is retrospectively passed.
No B/C/D criterion, 150 ms safety ceiling or margin changed, and no physical
or production release follows.

A PASS requires dated evidence for the entire applicable checklist and reviewed reference scope; unresolved gaps keep A open. Keep the 26 × 10 matrix, all three boot orders and historical case criteria/results intact, including limits and all failed controls; new clock cases explicitly use approved clock-a2 without retroactive relabeling. Use targeted campaigns after concrete changes, not repeated unchanged runs or a favorable sample as acceptance. Attribute B availability and C temporal misses only where evidenced; unresolved application/fixture semantic defects remain A work. Record separate B diagnostics and C temporal findings without rewriting the matrix.


## Phase 3 — lean Pi runtime and parked accessible AV (E2, E3, early E7)

**Objective:** prove existing compute and head stack are usable without motion. **Prerequisites:** relevant E0/health, explicitly authorized isolated graph and motor rail physically absent/OFF with no physical actuator serial path. E1/A acceptance is required for the accepted motion foundation, not for disconnected preparation and measurements. **Deliverables:** pinned ROS Base/router/gateway stub, resource/link soak report, H1 measurements and parked interaction prototype with simulated green events. Reuse real Pi/Zenoh service, H1 tools, existing iOS packages and bridge; do not repurchase hardware from historical plan.

**Separately authorized disconnected work (overlap was also permitted before A closure):** pin OS/image/packages, prepare deployment manifests and resource/link tools, run Pi/edge lean ROS/router and serial stub resource/latency/soak with synthetic identities and no production authority, test isolated service principals/ACL/credential lifecycle and parked reconnect, prepare head-bridge simulator, synthetic green→cue, E3/early E7 parked AV/metadata and fallback under applicable E0/health/consent gates. No physical serial actuator access, motion-capable deployment/provisioning, charge circuit operation or completed Phase 3 acceptance follows.

**E2 integration obligation:** qualify actual authenticated grant/permit and monotonic map, service/UID/group/device ownership, actual graph/action/service endpoint ACLs, keystore/secret-reader privileges, operational revocation distribution, trusted local maintenance and caregiver confirmation, boot-local or persistent lifetime/rollback/recovery policy. Test denied principals, stale/replayed inputs, newly supervised authenticated replacement reaching usable parked state without rearm, real reconnect/boot orders and no downgrade before enabling real network authority. Actual Pi and serial-stub timing, including credential I/O, cadence/queue/backpressure and delayed valid packets, must support B; investigate 50 ms sender/45 ms MCU arrival-spacing hypothesis and 20 ms challenge/two-hop reserve without weakening limits. Reference trust/lifetime choice and negative tests stay in A; actual board/firmware and independent electrical timing stay in E9.

**Acceptance/tests:** E2 ≥3 warm 5-min repetitions per cell and representative 1 h soak; sustained MemAvailable ≥400 MiB, free disk ≥5 GiB, aggregate CPU ≤70% and no saturated control core, no OOM/sustained swap, missed control deadlines, undervoltage/throttle/reboots, candidate ≤70°C. Link target RTT p95 ≤100 ms/p99 ≤250 ms, loss ≤1% (availability only); actual permit valid gap ≤150 ms and origin age upper ≤250 ms, no stale renewal. Preserve failures, do not relax timers. H1 physical targets: gaze <150 ms p95, local cue <300 ms p95, echo test valid 5 min, 2 h supervised AV thermal/endurance, usable reconnect ≤5 s after link restored; measure acoustic timing, permissions, actual dual-device build and app capability. Simulated green→visible/audio feedback p95 ≤500 ms candidate, predictable choices/no speech, stable parked fallback. No verified offline physical green game in current app. **Pending:** authentication/pairing, old phones signing, role and second-camera changes, acoustic timing, offline game. No physical motion/charge circuit authorization.

### Adopted E2 allocation by flow — E2-FLOW-1

I approved [E2-FLOW-1](../software/turtle-duo-e2-flow-review.md)
prospectively from 28 Dec 2026, 23:28:39 UTC, and authorized directed disconnected
validation. Echo RTT/loss/stall targets above remain mandatory characterization
with their original verdicts; they no longer independently decide every inference
or actual-authority flow's qualification. New decisions require the applicable
real per-flow contracts and scoped task evidence under E2-FLOW-1. Historical
criteria/FAILs are unchanged. B remains OPEN / NO-GO; E1/A, live host authorization,
original cadence/leases/freshness, authentication, no automatic rearm/resume,
resources/security and C/D gates are unchanged. [R07](turtle-duo-review.md#r07-follow-up--e2-flow-1-adoption-and-directed-validation)
records adoption; [directed results](../software/turtle-duo-e2-flow-results.md)
record execution separately. This does not release a replacement deployment,
full acceptance rerun or physical activity.

**29 Dec directed integration:** the [E2-only typed adapter and disconnected
stub](../software/turtle-duo-e2-authority-integration.md) now exercise actual
Pi/Mac synthetic F0–F3 contracts. The 45 main cases and nine affected follow-ups
retain unsuccessful controls and map/lease failures; no normal flow or B runtime
is accepted. Production trust, full recovery, causal F3 and resource/soak gates
above remain open. No original criterion or historical FAIL is changed.

**Later 29 Dec v10 continuation:** [twelve short controls and analysis correction](../software/turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation) add real Pi/Mac timing evidence without changing the runtime contracts. The six distributed controls do not qualify; three Pi-local and three Linux-local controls pass only their finite scope. An original finite PASS is retained alongside its corrected FAIL after an evaluator ordering defect was found. New F3 injections remain NOT RUN / NOT ELIGIBLE; historical causal 0/3 is unchanged. B remains OPEN / NO-GO. Neither a native gateway replacement nor a new preventive-expiry F3 criterion is selected by this evidence.

## Phase 4 — authorized kit and unpowered mechanical fit

**Objective:** revise geometry from actual parts and prove safe structure before real phones or batteries on moving assembly. **Prerequisites:** explicit limited purchase authority from phase 1; kit data/parts, actual load/geometry and fit plan. **Deliverables:** measured contact points/holes/dimensions, scale masses, actual CG, revised supported cut/parts list and mechanical release record. Unpowered cardboard/block fit before cutting, assembly with dummy phones and known masses.

**Acceptance/tests:** actual hard clearance ≥5 mm, fan clearance ≥10 mm, bend radii and service access; actual CG margin ≥20 mm incl uncertainty, 10° loaded tilt, 15° intrinsic target (prefer 20°), pad/floor seam and payload/shaft/caster qualification. S10–S12 dummy retention 5/10/20 N ×3 each 10 s and controlled impact after static pass; no residual deformation >2 mm/release; separately prove free-standing or parked restraint safe. Bumper/guard gaps, accessible 20 presses with no false events, initial ≤3 N force and caregiver reach. **Pending:** measured hole map, exact guards/fixture, angle/role, load limits. No irreversible adaptation while return eligibility needed. Re-cost changes and seek explicit engineering/fabrication release; no live motors or user stress tests.

## Phase 5 — qualified electrical assembly and restrained safety lab (E8/E9)

**Objective:** release actual low-voltage circuit then prove independent stop and charge-off before free floor operation. **Prerequisites:** phase 1 exact ratings and cost, phase 4 mechanical gates, accepted relevant A and B, Phase 3 minimum runtime and deployment-security gates, competent bench help. Distinguish isolated charge qualification from traction circuit. **Deliverables:** reviewed schematic/BOM/pin map, qualified safety firmware/serial gate, measured power/current/thermal, charge and local fault matrix with retained evidence. Bench current-limited, motor restrained/isolated and no intended user.

**Acceptance/tests (C and D):** S01–S05/S08/S09/S13/S14 with actual parts; ≥10 repeats per cutoff/reset/link/fault sequence, independent ≤150 ms watchdog/lease targets tested, no uncommanded twitch, no resume; NC proof test, positive isolation/default-off even dark logic, calibrated encoder and measured current caps. Measure actual stop and force independent of ROS reports. E9 must qualify the actual bounded firmware parser/framing/throughput and exclusive USB/UART, MCU clock/tolerance, original challenge and lease, command sequence/caps, independent expiry and retirement, qualified safety-loop heartbeat and independent electrical watchdog, stale/invalid sensor/encoder/current veto and green stop without Wi-Fi. Trace original challenge/lease, fault onset/last valid heartbeat or permit, MCU decision and external electrical disable with uncertainty and worst applicable tolerance within 150 ms; then separately measure decay/coast and rest. Include replay/queued commands, MCU suspension/lost qualified heartbeat, actual MCU/host clock mapping and serial disappearance, blocked/partial transport and all reset/power orders. A virtual edge or ACK cannot discharge C. Qualify 5 V combined rail/no backfeed/current-limit/charge timeout, one phone at a time parked, no charging on motion; unknown charge state OFF. E8 contention with motor OFF, no missed deadlines, safe media shed. **Pending:** circuit and actual thresholds/current/energy/charge qualification; when needed restrict mode. Explicit approval required before energizing real traction and before floor tests; all costs included.

## Phase 6 — classical bounded autonomy on controlled hard floor (E10)

**Objective:** reach minimum usable local movement without Nav2 or a map. **Prerequisites:** A accepted, B qualified for intended mode and E2 security passed, C verified on actual safety path, all relevant D electrical/mechanical/retention/coverage/braking gates passed, dummy load, qualified clear sector/braking and my explicit approval and caregiver approval for supervised floor trial. **Deliverables:** measured speed/force/stop/coverage and failure results, qualified footprint and mode bounds, deterministic short forward segment and possibly short turn, stop/help.

**Acceptance/tests:** S06–S09/S14, five runs at each staged speed 0.05 to 0.25 m/s and pack conditions, ≥10 stop samples per direction/speed/worst pack; coverage matrix including low/soft/oblique targets, unknown/no echo counted, clear paths only. Ten supervised dummy demonstrations without collision/unauthorized movement, bounded time/distance and assistance request. No automatic reverse/retry; full swept-clearance proof before turn and no user V1 reverse. Any inability to reach target safely requires my review; it is not a speed waiver. **Pending:** speed, sensor mix/coverage, Wi-Fi availability under strict lease. Floor trial is never user-adjacent approval.

## Phase 7 — distributed inference research (E4–E8, E11–E12; shadow E10)

**Objective:** measure placement alternatives and failure/degradation, not introduce actuator authority. **Prerequisites:** isolated synthetic mock workers may be prepared/run in an explicitly authorized non-motion scope independently of physical release; accepted motion foundation requires A; E2 resource margin before optional parked Pi worker; E3/health/calibration for real phone experiments; released charging before E8 actual AV charge load. Physical shadow-policy tests after E9/E10 only. **Outputs:** model/task/corpus/version manifest, matched static vs dynamic local/remote-mock runs, metrics and reproducible configuration, rollback to deterministic parked mode. Compare equivalent workloads/quality and disclose unsupported combinations.

**Acceptance/tests:** [E4–E12 procedures](../software/turtle-duo-inference-experiments.md#2-staged-experimental-sequence); record p50/p95/p99/max, sample counts/uncertainty, queue/transfer/compute/tail, bytes, drops, quality, energy/cost, jitter, availability and all failures. Unauthorized data/motor intent rejection 100% in test corpus; schema-valid supported outputs ≥99% candidate; bounded deadline, cancellation, fallback and no duplicate side effects. Optional phone/Pi/remote features disabled if quality, resource, privacy or deadline fail; WAN emulation first; no paid or private-media remote inference without explicit approval. Proposed per-task targets in experiment register, never motion leases. **Pending:** eligible model and actual worker performance, security, camera calibration; separate approval for implementation/remote use.

## Phase 8 — integrated supervised acceptance and release review

**Objective:** validate the configuration that actually ships to build use. **Prerequisites:** phases 4–6 passed in intended mode, relevant phase 3/7 capability gates and final actual ledger; no unresolved safety failure, I agree to the operating limits. **Outputs:** dated configuration/parts and cost reconciliation, signed-off safety matrix, actual 30-minute supervised mixed movement/AV endurance, stationary accessible play evaluated by caregiver, independent physical OFF demonstration and explicit permitted modes; no unnecessary experimental capability required.

**Acceptance/tests:** verify all applicable S01–S14 with actual configuration, measured repeatable local movement and stop/help, no dangerous gaps/tip/release, no unintended restart, thermal/current stability, working AV at drive OFF and safe degradation during required link failure. Record any deferred/disabled features and reasons. User involvement begins parked only under agreed restraint/supervision; user-adjacent autonomy requires a separate explicit decision after physical acceptance. Never test safety with intended user. No safety certification or clinical claim. **Pending:** all robot verification. Release after evidence and my authorization, not after documentation alone.

## Immediate next work

A is accepted for the supported isolated E1 profile; preserve its original semantics and affected regressions on later changes. Continue separately authorized Phase 0 qualification, Phase 1 vendor/circuit/quote preparation and disconnected Phase 3/E2 or parked AV work within their gates. The [latest E2 timing continuation](../software/turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation) leaves B OPEN / NO-GO: short local controls do not substitute for distributed availability, F3 causal qualification, production trust/recovery, resources or soak. No real traction energizing or movement is released. The staged E9 restrained qualification itself requires separate engineering, mechanical, runtime and my authorization; controlled floor movement remains blocked until applicable A/B/C/D prerequisites pass. Prior simulation, Wi-Fi and H1 results are evidence, not repeatable PASS for the changed robot. Do not start fabrication or purchase from the legacy plan.
