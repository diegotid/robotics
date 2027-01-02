# Turtle Duo V1 — consolidation review and open decisions

**Current review summary checked 30 December 2026 · Decisions/evidence through 29 December · No hardware/commercial release.** Current public authority: [technical baseline](turtle-duo.md); [technical BOM](turtle-duo-bom.md); [safety matrix](turtle-duo-safety.md); [architecture](../software/turtle-duo-distributed-architecture.md), [contracts](../software/turtle-duo-ros2-contracts.md), [experiments](../software/turtle-duo-inference-experiments.md); [roadmap](turtle-duo-roadmap.md). Private engineering evidence/ledger is kept separately by me. The concept is approved; the completed Rev A engineering, economic analysis and architecture contracts are conditional designs; final hardware, software implementation and real robot acceptance are not implied.

## TL;DR

Reconciles mechanical, electrical, cost and software decisions for Turtle Duo. Tracks unresolved design and purchasing issues, alongside approved changes to how functional reliability and safety are tested.

**Current disposition:** [A accepted for the isolated reference profile](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance); B OPEN / NO-GO; C/D OPEN; no assembled-robot acceptance. The table below is the current issue summary. Dated follow-ups preserve what was known and approved at each step; an earlier OPEN or access blocker does not supersede a later scoped decision. The [roadmap](turtle-duo-roadmap.md) remains canonical for gates and dependencies.

## Cross-block consistency decisions

| Previous discrepancy | Consolidated interpretation |
| --- | --- |
| Pocket/custom chassis, optional runtime ROS, 4–6 cm/s or custom drivetrain, powered head, lidar/IMU/dock/Nav2 required | Superseded by approved commercial Turtle, both fixed phones, ROS 2 mandatory, 0.25 m/s target, local reactive primitives. Rich navigation, learned policy and extra sensors remain deferred, not hidden BOM dependencies. |
| Old bounded automatic resume after short communication outage | Superseded by independent hardware/MCU stop, terminal invalidation, new physical ARM and fresh caregiver-confirmed goal. Proposed software design also disarms at successful normal completion/cancel; no queued autonomous continuation. |
| Earlier remote Nav2 raw velocity path | New baseline local Pi reactive controller + gate → exclusive wired serial/ESP; host grants one primitive and supplies fresh independent permit, no raw remote actuator topic. Remote inference only typed suggestions; experimental remote proposal separate, default disabled. |
| Battery-only Rev A functional drawing vs permanent Lightning leads | My later charging preference supersedes disconnection assumption. Separate independent stationary regulated 5 V source with two default-off controlled channels, one at a time; proposed/safety qualification pending. Dedicated compute bank untouched, no motion charging by default. Diagram annotated; AV costs included in commercial analysis. |
| Earlier three sonars, single phone or extra separate wheels/caster | Rev A uses four provisional sonars and two phone roles, stock two-wheel/caster kit, four NC zones, exact encoders and safeguards. No duplicate drivetrain. |
| Camera FOV illustration vs actual coverage and existing app | Rev A measured-height hypotheses replace earlier illustrative heights; 15°/30° are fixed nominal inclinations, not verified coverage. Upper profile metadata only currently; lower capture/snapshot/fusion need implementation. No vision override of local sensors. |
| Prior cost estimates vs final economic review and newer order evidence | Historical cost figures retained as dated assumptions, current private ledger reconciles actual order detail and unconfirmed refunds. Reference remains over cap; no commercial release despite complete analysis. Public BOM only functional parts, no order/price disclosures. |
| Drawings/calculator and historical measurements vs proof of fit | Layout and mass/CG/RPM arithmetic are Rev A screening, not actual geometry; prior face/Pi/link bench and original simulation evidence preserved with limitations. None is physical Turtle Duo validation. |
| “Offline” interaction vs current bridge dependency | Internet not required; local edge network is required for baseline green event to reach phones and for movement permit. Existing local cues/safe state only; standalone offline green game not implemented. Do not promise movement when edge is lost. |

<a id="blockers-requiring-measurements-release-or-owner-review"></a>

## Blockers requiring measurements, release or my review

| ID | Open issue and decision authority | Affected gate |
| --- | --- | --- |
| R01 | Supplier motor conflict (0.47 vs 2.8 A stall, torque/duty conflict); actual payload/axle/caster/shaft/encoder rating and loaded performance. Confirm data or competent proof, qualify driver/current cap. If 25 cm/s unattainable safely, I will choose a lower target or reopen the drive choice. | Roadmap 1/4/5/6; S06/S09/S10 |
| R02 | Exact motor bridge, fuse and DC OFF/actuator, protected levels, external watchdog, latch/default-low and pin map unresolved. No production wiring based on functional diagram. Need separate qualified schematic, assembly and test release. | 1/5; S01–S04/S13 |
| R03 | Actual hull/bridge/phone geometry, CG, wheel gaps, load/guard/parked restraint; only ~2.36 N calculated high-contact tip threshold. Validate dummies and caregiver interaction. Owner prefers Pi and ESP inside the stock decks if safe and feasible; actual fit is unknown and Rev A remains the reference. See the [scheduled packaging comparison and owner decision](turtle-duo-roadmap.md#phase-4--authorized-kit-and-unpowered-mechanical-fit). If visible guards/major angle or mount change needed, present the design for my review; no weakening safety. | 0/4/8; S10–S12 |
| R04 | Sonar no-echo unknown may preclude useful clear-floor movement; blind sectors, soft/low objects, crosstalk and turn/rear coverage. Validate restricted primitive and stop envelope; if unusable revise sensor mix/strategy and re-cost for my review; no clearance guesses or automatic reverse. | 5/6; S07–S09 |
| R05 | Real phone health, charge currents/thermal/runtime and possible professional service; independent stationary source, switch/lease/interlock/current protection not released. Permanent manual-only charger workflow or mobile/second bank would change direction or cost/CG and requires my decision. | 0/1/5; S13 |
| R06 | App capture modes, actual FOV/angles, upper/lower assignment, lower capture/snapshot, acoustic timing, permissions/signing and accessible stationary fallback. Existing H1 physical targets incomplete; privacy/auth pairing not yet implemented. Use native camera only as proxy, measure actual app. | 0/3/7 |
| R07 | A is accepted only for the isolated E1 reference profile and supported synthetic forward subset; IR-S1–S4 reference corrections and directed evidence are recorded in R12. E2/B remains OPEN / NO-GO: [typed integration and v10 timing](../software/turtle-duo-e2-authority-integration.md) exist, but sustained distributed controls, causal F3 qualification, deployed trust/recovery, representative resources and soak are unqualified. E9/C actual ESP/independent cutoff timing and D physical integration remain open. All earlier bench, clock and availability FAILs are retained below and in their reports. No replacement deployment or F3 criterion is selected; my review is required before such changes. Never loosen leases or remove ROS to hide failure. | 2/3/5/6; S03–S05/S14 |
| R08 | Conservative one-primitive-per-arm and no automatic restart may limit usable autonomy. It is the proposed baseline, not a decision for unattended multi-step operation. My review and safety review required before broadening; test intervention frequency and clear semantics. | 2/6/8; S04/S14 |
| R09 | Commercial reference exceeds cap; actual refund, exact carts, necessary tool loans/services, cut/fit/guard/fixture and battery repair may change spend. Reconciled order evidence is private; no budget closure, and smaller-than-preferred reserve requires my decision. | 1/4/5/8 |
| R10 | All physical stopping, current, mechanical, perception and user-adjacent acceptance tests pending. Any physical fault not covered by measured tests blocks the affected mode. No pilot near people without my separate approval. | 4–8; all S rows |
| R11 | Production models/providers, media extensions, optional on-phone/Pi workers, remote endpoints and datasets remain unselected/unqualified. [Native W0 service and F6 tracing](../software/turtle-duo-e2-flow-results.md) have synthetic fixture evidence; this is not model-quality, remote-inference or robot qualification. Do not promote a fixture to runtime or use sensitive data. | 7; experiment policy |
| R12 | Explicitly approved A–D allocation, wrapped-only E1 wire form and clock-a2 criterion. Directed post-change native/Linux/Jazzy evidence completes A for the isolated supported reference subset. Historical OPEN/NO-GO decisions and FAILs below remain dated records; B/C/D remain independent and open. | 2/3/5/6/8; applicable S01–S14 |

### Phase 2 update (26 Dec 2026)

[R07/R08 executed evidence](../software/turtle-duo-phase2-results.md) and
[reference integration profile](../software/turtle-duo-e1-profile.md) now cover
paired authenticated clock maps, versioned canonical HMAC bytes, synthetic
credential expiry/rotation/durable revocation, actual private SO_PEERCRED IPC,
exclusive allocated PTYs and all eleven serial frame types. Original native
model/limits and the original 22 source interfaces remain unchanged. The
existing VM/image were reused; no environment recreation was necessary.

**Historical focused engineering disposition — E1 NO-GO under the then-mandatory full matrix (27 Dec 2026).** See the
[full disposition](../software/turtle-duo-e1-engineering-review.md). The retained
258/260 record is unchanged. The final post-review process matrix is **251/260
PASS, nine FAIL**: seven failed controls and cutoffs 151.574682 / 150.068348 ms.
A first corrected campaign's 259/260 FAIL exposed a budget-composition defect;
separate admission/write deadlines now allocate the existing 5 ms [H] total
between queue and serial. Proposal creation is not enqueue or ACK. Conditional
models pass, but OS/VM/credential-IO progress remains unbounded by this fixture.
The native 161.562622 ms cutoff is reconstructed exactly and still FAIL; no
specific guest-versus-host cause is invented. Hardware independence is not
provided by another process on the same VM.

The focused review corrects the earlier scope inference about security:
versioned reference auth/trust/lifetime policy and denial tests are mandatory
E1 work. Actual service UID/credential custody, keystore/graph ACL, persistent
reboot/rollback and operational recovery enforcement are E2/phase-3 deployment
gates, not all mandatory desktop E1 implementations. Physical OFF/ARM, actual
UART/firmware, electrical watchdog and braking are separate later gates. No
production requirement or 150 ms limit is removed. At the time of this review the mandatory process gate remained FAIL and an alternative phase split required my explicit approval. That prospective approval is recorded in R12 below; the measured failures are not changed.

The former rclpy warning is resolved for the pinned installed executor:
twelve ROS action scenarios and thirty concurrent-callback shutdowns pass
without unretrieved/destroyable exceptions. Quiescence retrieves/propagates
callback errors before destroying the guard. Repeat on rclpy changes. Measured
RMW QoS incompatibility/lifespan/event limitations still require the explicit
application guard and unchanged original expiry checks. Native 40/40 and
phone simulator 30/30 PASS do not override the failed process matrix.
Physical qualifications remain later gates, independent of phase-0/1 inputs
to this software lab. No purchase, deployment or motion release.

No unresolved issue above is considered approved by consolidation. Where design documents differ, the explicit later decision wins only for the affected requirement; tests and historical evidence are not rewritten. Adapt the configuration or ask me if a required feasibility gate fails.

<a id="r12-acceptance-gate-realignment--owner-approved-27-dec-2026"></a>

### R12 Acceptance gate realignment — explicitly approved 27 Dec 2026

**Approved constraint / decision, not test evidence.** I explicitly
approved the A/B/C/D separation proposed by the [independent review](../software/turtle-duo-e1-independent-review.md#6-proposed-prospective-acceptance-split-owner-decision-required)
and removal of complete Colima timing-matrix success as a prerequisite to
starting subsequent activities physically incapable of driving. The
[roadmap](turtle-duo-roadmap.md#acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026)
is canonical for closure, evidence, architectural ownership and dependency
rules. This supersedes the earlier *gate dependency*, not the historical
recommendations or measurements.

- A (E1 semantic/function) remains OPEN, including IR-S1–S4 and causal
  coverage; accept the reference motion foundation only on its own evidence.
  B (availability, E1 diagnostics/E2 target qualification), C (temporal safety,
  E9 actual ESP/independent hardware), D (physical integration, E9/E10 and
  stages 4–6/8) are also OPEN. No relabeling or weighted aggregate PASS.
- All existing matrices and dated records are retained, including the final
  **251/260 PASS, nine FAIL** and historical overruns. The seven failed
  controls did not qualify their injections; replay and MCU-suspension late
  cutoffs remain FAIL, with different evidenced causal paths. No reduction
  of the 150 ms limit or other safety protections, no assumption of a qualified
  Linux/VM scheduler, no production security acceptance.
- Disconnected E2/Phase 3 and parked AV/synthetic work may start in parallel
  with A remediation within individually authorized isolation/health scope.
  E2 must enforce real deployment identities, trust/ACL/credential lifecycle
  and recovery before network authority. Actual electrical, mechanical, local
  timing, braking, sensing and my explicit release remain mandatory for the
  applicable physical stages. No physical actuator path or energized traction
  is authorized by this decision.
- **Original open profile decision IR-S1 (superseded by decision below):** the reference profile describes
  wrapped grant/permit authentication while actual endpoints use the
  original canonical MAC under a checked pair. Decide which exact versioned
  wire form is supported, including epoch/profile/lifecycle binding and
  rejection of downgrade, after a targeted proposal; neither form is newly
  approved by this gate amendment. Do not silently select a replacement.
  The Pi/serial adapter deadline, safety-field and terminal handling gaps
  IR-S2–S4 and injection evidence remain unresolved until the applicable
  targeted negative and positive checks pass. No changes to code are made
  in this documentation decision.

The evidence reports and both engineering reviews retain their as-of-review
NO-GO dispositions and original criteria; use this decision and the roadmap
for prospective progression, not older gate statements as new instructions.
The accumulated budget, purchase/return restrictions, engineering releases,
no automatic rearm/resume/reverse and separate user-adjacent approval are
unchanged.

## Publication and evidence rules

The public diagrams describe proposed system/geometry and contain no private order/health/network details. Keep detailed private engineering inputs, receipts, supplier quotes, device/account setup and raw measurements outside Git; never link them from public documents. Historical design references and dated experiments remain available in the [index](../README.md). New resources require versioning in a later authorized commit/push before they can be checked on GitHub. Do not infer publication or physical release from a local working tree.

<a id="r12-follow-up--e1a-owner-wire-decision-and-acceptance-attempt-27-dec-2026"></a>

### R12 follow-up — E1/A wire-format decision and acceptance attempt (27 Dec 2026)

I explicitly approved the already documented profile-1/epoch/context
wrapper for grant and permit (kinds 3/4), exclusively, with no legacy MAC
fallback at E1 endpoints. See the [amended reference profile](../software/turtle-duo-e1-profile.md#canonical-bytes-and-version-negotiation).
The semantic task implemented the four source corrections and directed
coverage checks; [A results](../software/turtle-duo-phase2-results.md#27-december-2026--dimension-a-semantic-and-functional-closure-attempt)
record 68/68 native tests plus 8/8 synthetic oracle vectors PASS, but Linux
IPC/process and ROS integration NOT RUN (the existing daemon was inaccessible).
**A FAIL / OPEN:** missing qualifying post-change evidence, not a measured
new endpoint failure. No change to B/C/D, historical failures or physical
release. Required next action for me: provide a session authorized to run the
existing isolated launchers or execute the recorded commands and return their
complete logs; no new infrastructure purchase, provisioning or replacement.

### R12 follow-up — directed integration disposition (27 Dec 2026)

The requested campaigns have now executed once on the existing isolated
Colima/Docker image, with no infrastructure or implementation change. The
[canonical acceptance decision](../software/turtle-duo-phase2-results.md#27-december-2026--directed-a-integration-validation-and-acceptance-decision)
records Linux boundaries **7/7 PASS**, affected Linux native corpus **43/43
PASS**, oracle **8/8 PASS**, Jazzy **13/13 PASS** and directed processes
**35/39 PASS, four FAIL**. All raw failures and historical results are retained.

**A acceptance refused / FAIL / OPEN.** Three clock-loss cases did not establish
the required causal trust-failure-before-cutoff evidence; one did not even
observe the requested loss. Two observed omitted clock replies and subsequent
lease expiry, but neither proves the exact limiting RPC/map deadline caused
that cutoff. Conservative early lease expiry can precede a trust-expiry check;
the absent marker alone is not proof of an endpoint defect. Do not waive the
causal requirement or weaken any timing/protection to close A. The fourth FAIL
is a bad-MAC positive control that ended before injection: a B availability
miss, not an unsafe MAC acceptance or qualified rejection test.

**Review requested:** decide the narrowly scoped clock-loss evidence
follow-up: instrument the original RPC/map bound and dispatched/accepted lease,
correlate actual omitted response, retirement and restored-link no-rearm, and
retain the original assertions/limits and these FAILs. No replacement clock
policy or broader implementation is silently selected here. The old daemon
access request above is resolved; another unchanged full or directed campaign
is not the remedy. Actual deployed recovery/credentials/ACLs and Pi availability
remain E2/B, independent physical temporal qualification remains C, and D
remains unverified. E2 work is preserved; no motion, purchase or production
release follows.

### R12 follow-up — clock-loss ordering conflict (27 Dec 2026)

The requested focused investigation is complete; see the
[canonical measured sequence and all attempts](../software/turtle-duo-phase2-results.md#27-december-2026--clock-loss-causal-investigation).
Three new cases establish actual omitted reply → original map-limited dispatch
→ matching accepted MCU lease → lease-due cutoff, with actual later trust
expiry, grant retirement and restored-link no-rearm. The existing conservative
margin means the lease can expire while the map is still valid. No trust marker
was assigned to that earlier bound-selection event. In one case stopped/invalid
telemetry retires the grant before the later clock check; that distinction is
retained too. The older three incomplete records remain FAIL, without invented
missing measurements.

**A NOT ACCEPTED / FAIL / OPEN:** the literal requirement for a trust-failure
marker before cutoff remains unmet in all three new cases. Its evaluation is
now delayed until after observing the later real sequence and restoration;
its ordering/limit is unchanged. Final processes **3/6 PASS, three FAIL**;
all three independently injected bad-MAC cases PASS with positive control,
observed rejection without renewal, original cutoff limit and no restart.
The earlier bad-MAC control failure stays an unqualified injection and B FAIL.

**Clarification needed:** is the strict trust-failure-before-cutoff
order itself mandatory for A, including when a command was demonstrably capped
by the original clock deadline and the independent lease stops it earlier?
Or should the causal requirement explicitly distinguish that conservative
pre-expiry path from gate-triggered inhibition? This is a question about the
observed conflicting order, not permission to increase any deadline, backdate
trust loss, drop a control, waive retirement/no-rearm or erase a FAIL. No
replacement criterion or reference behavior is chosen without that decision.
The project instruction to ask me when a requirement conflicts applies.

B availability and actual Pi/edge/security/recovery obligations remain open;
C independently qualified physical temporal cutoff and D physical integration
remain open. No broader campaign, deployed security, physical release,
infrastructure change or E2 modification follows. Initial diagnostic tooling
startup failures, the single ordering diagnostic FAIL and final campaign are
all preserved; the instrumentation's absent-initial-map read was corrected.

<a id="r12-follow-up--clock-a2-owner-approved-correction-27-dec-2026"></a>

### R12 follow-up — clock-a2 explicitly approved correction (27 Dec 2026)

I explicitly approved acceptance of preventive lease expiry before
clock trust-loss detection, with no fixed order between the two protections.
The [canonical clock-a2 criterion](../software/turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026)
requires actual causal proof for both reachable routes, real failure detection,
inhibition, local retirement, denial of invalid new authority and no unintended
resume after recovery. Omission-only timeout cannot have a still-valid lease
at trust expiry under the inherited bound/margin; authenticated clock step
tests the abrupt-trust-loss/live-lease route without extending anything.

This resolves the ordering question above prospectively. Historical ordering
FAILs, unobserved injections and all availability/temporal FAILs retain their
original status and denominator. No limit, margin, physical authority or B/C/D
criterion changed. A acceptance still requires executed directed evidence;
my approval alone is not a PASS or production/motion release.

**Executed decision:** [clock-a2 validation](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance)
now records **6/6 directed PASS** (three preventive-expiry and three
abrupt-trust-loss/live-lease cases, three boot orders), **52/52 affected native
PASS**, oracle **8/8** and Linux boundaries **7/7 PASS**. Both routes require
actual grant/permit denial before and after input restoration; deterministic
tests additionally recover a new authenticated clock on the same parked Pi
without reviving its retired arm epoch. Combined with retained IR-S1–S4,
Jazzy 13/13 and separate bad-MAC evidence, **A is PASS / ACCEPTED for the
isolated reference profile and supported synthetic forward subset**.
All preceding FAILs remain; B, C and D stay independent and open. No production,
physical, purchase, provisioning or movement release; E2 work is preserved.

### R07 follow-up — E2 communication diagnosis (28 Dec 2026)

The [focused root cause analysis](../software/turtle-duo-e2-root-cause-analysis.md)
separates native socket tails, host/guest timers, clock-map invalidation,
observer cost and a reproducible Pi-local ROS burst/history-depth loss mechanism.
It preserves E1 and every earlier E2 result; B remains OPEN / NO-GO.
Exact queue-stage attribution, representative inference contention, deployed
typed graph/security and independent physical timing remain unqualified.
Ethernet comparison is coordinated by me; its observed status belongs in the
analysis, not an assumed deployment change. The report proposes zero-purchase
deployment alternatives for review. No replacement architecture, mapping policy,
lease/expiry change or acceptance-campaign restart is selected by this entry.

The later Pi Ethernet comparison adds 15 short controls:
depth-1 ROS echo loss persists at 2.5–5%, while depth 10 returns 600/600 echoes
in its three ten-second windows. The Mac remains on Wi-Fi; I also
power-cycled the Pi and disabled its radio, so this is not an isolated RF
comparison. See the same analysis for exact counts and limitations. B remains
OPEN / NO-GO; the short depth-10 results do not authorize an acceptance rerun.

### R07 follow-up — E2 flow review proposal

**Prepared 28 Dec 2026 (UTC); proposed, not adopted.** I requested
preparation and documentation of [E2-FLOW-1](../software/turtle-duo-e2-flow-review.md),
separating non-authority inference service quality from actual motion permits,
control and transport characterization. The proposal keeps the original echo
targets/verdicts as recorded diagnostics while making real per-flow contracts
the proposed basis for a future scoped qualification. It includes a concrete
candidate W0 service profile, outcome denominators and targeted validation.

Preparation does not activate that allocation or accept a runtime. Prospective
adoption must identify the revision, scope and effective point and preserve all
listed invariants; implementation and qualifying evidence remain pending. No
adoption decision or new PASS is recorded here. E1/A, original live edge
permit/cadence/leases/expiry, clock trust, authentication, local vetoes, no
automatic rearm/resume/reverse and C/D requirements are unchanged. Existing
source/evidence and every historical FAIL remain intact. B stays OPEN / NO-GO;
no full campaign, purchase, provisioning, configuration change or motion follows.


### R07 follow-up — E2-FLOW-1 adoption and directed validation

**Explicitly approved prospectively, 28 Dec 2026, 23:28:39 UTC.** I explicitly
approved [E2-FLOW-1](../software/turtle-duo-e2-flow-review.md) and authorized
continued directed disconnected validation by flow. Its allocation now applies
to new scoped decisions: retain original echo targets/verdicts as characterization;
qualify actual motion flows by their original authenticated contracts and
non-authority inference by registered task profiles. All section-2 invariants,
E1/A, resource/security and C/D gates remain. No historical FAIL is recalculated.
No runtime or flow is accepted by the adoption; B remains OPEN / NO-GO.
The [directed results](../software/turtle-duo-e2-flow-results.md) record execution,
coverage and limitations separately. No full acceptance matrix, purchase,
provisioning, persistent configuration change, actuator connection, movement,
commit or push is authorized by this decision.

Cycle 1 subsequently measured 1080/1080 useful on-time results in the registered
native W0 fixture, 45/45 finite fault checks, and twelve F6 trace cells with 24
clean process exits. These are scoped fixture/diagnostic results, not production
inference or motion qualification. The actual networked F0–F3 integration is
incomplete; its separately reviewed E2 adapter and disconnected stub path are
the next prerequisite. Ten new legacy echo diagnostic FAILs remain reported.
See the directed results for denominators, current Wi-Fi configuration,
source-timing evidence and preserved concurrent documentation changes.
B remains OPEN / NO-GO.

### R07 follow-up — typed E2 adapter and directed F0–F3, 29 Dec 2026

I authorized the E2-only typed adapter and disconnected gateway/stub integration
under E2-FLOW-1. The [integration record](../software/turtle-duo-e2-authority-integration.md)
now supplies actual Pi/Mac synthetic grant/permit, clock and exclusive PTY/MCU
measurements. It does not modify the E1 launch guard, source, accepted semantics
or any original bound; inference gains no authority and no actuator is opened.

The main directed series is 45 cases: 32 finite scoped checks PASS, 13
FAIL / INCOMPLETE. Nine affected follow-ups add three startup-denial checks PASS
and six unsuccessful normal/parked controls, all with clean closure. All pilot,
preparation, interrupted and prior historical FAILs are preserved separately.
Clock uncertainty above 50 ms and early conservative leases prevent a new B
availability claim; F3 omissions did not prove the required expiry causal chain.
Same-Pi operational replacement, production principals/ACL/keystore and complete
S05/resource/soak coverage remain unresolved. The source subset is implemented;
its deployment and qualification are incomplete. **B stays OPEN / NO-GO.** No
full matrix, physical release, purchase, persistent configuration change,
commit or push follows. See the same record for the preserved concurrent safety
document change and unchanged E1 implementation/evidence hashes.

### R07 follow-up — authority timing diagnosis, 29 Dec 2026

The [timing diagnosis](../software/turtle-duo-e2-authority-integration.md#29-december-2026--authority-timing-diagnosis-after-v7)
identifies short challenge-anchored leases and candidate uncertainty failures.
The v10 write guards have native regression evidence only. Physical isolation
was reconfirmed, but host route, maintenance and container access were blocked
in this session. Current route and new integrated controls remain unverified.
No repeated normal control or causal required-RANGES veto is qualified.
**B remains OPEN / NO-GO.**

### R07 follow-up — v10 real-platform continuation, 29 Dec 2026 UTC

The [new timing continuation](../software/turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation)
resolves the access blocker and adds twelve disconnected controls on the existing
image: three Pi/Mac, three Pi-Pi, three Linux-Linux and a registered three-case
return to Pi/Mac. All admit and qualify 250 ms positive output. Correctly evaluated
distributed normal controls remain **0/6**; the two local conditions are **3/3
each** under their short predicates. One distributed case completes the offered
window but cuts numerically 7.169 ms before its planned stop. The original finite
PASS is retained; an E2-only analysis correction enforces the existing ordering
requirement and yields FAIL. Runtime measurements remain tied to v10; the
analysis-v11 correction passes 25/25 native and Linux regressions.

Every distributed cutoff follows a short permit-silence-bound lease. Valid
arrivals can precede that expiry without being able to rewrite the lease or
bypass sender pacing. No new map rejection or v10 write-guard denial occurred;
the guard changes have no demonstrated availability cure. Real Pi/Mac evidence
now covers v5/v6/v10, not v7–v9. F3 remains **NOT RUN / NOT ELIGIBLE** in this
continuation, with historical causal 0/3 unchanged. The beam-bound lease arithmetic
also explains why a preventive cutoff may precede the evidence veto; accepting
a different causal route still requires my decision, not an automatic criterion
replacement.

**B stays OPEN / NO-GO.** The next minimum work is readiness/callback tracing in
the existing distributed participant; no native Mac gateway, transport, QoS or
architecture replacement is selected. Production trust/recovery, resources and
long-window/soak gates remain open. Postflight confirms unchanged boot/router,
Wi-Fi routes and zero flags, all campaign resources removed and E1/historical
evidence preserved. No commit, push or physical release follows.

### R07 follow-up — three v10 readiness traces, 30 Dec 2026 UTC

The [three-case readiness diagnostic](../software/turtle-duo-e2-authority-integration.md#30-december-2026--three-v10-readiness-and-dispatch-traces)
adds exactly three sequential distributed **v10 + observer** cases, without
changing the runtime, QoS, executor or any original limit. The corrected finite
predicate yields **1/3 PASS, 2/3 FAIL**; all three admit, qualify 250 ms positive
output and retain terminal-once, old-context denial and no rearm during at least
1.5 s after cutoff. All observer counts reconcile without overflow or errors.

One failed case has a callback for every publication. The two failures retain
the short installed lease/next-command-release mechanism despite newer valid
permits arriving before expiry. The focal late callbacks enter about 1 ms after
the observed subscription readiness snapshot; the original take identifies the
sample only later. Readiness is not a sequence-specific arrival marker. RF,
kernel/Zenoh queue loss or overwrite, VM delivery and unobserved scheduling
remain unseparated. An auxiliary Mac hardware-port classification completed
after launch following a retained sandbox/preparation failure; before/after
selected routes and unchanged interfaces are recorded in the report.

**B remains OPEN / NO-GO.** Earlier distributed 0/6 results, historical FAILs,
local 3/3 controls and the corrected false PASS remain intact. F3 was not run;
E1/A and C/D are unchanged. No functional correction, architecture or gateway
replacement is selected. The next minimum work is to check availability of a
non-consuming arrival/enqueue/overwrite hook in the existing original RMW
subscription before separately registering any further trace. Postflight
removed only this campaign's temporary resources; concurrent documentation
changes were preserved. No commit, push or physical release follows.

### R07 follow-up — native gateway proposal, 31 Dec 2026

The [static native gateway / authenticated Pi ingress option](../software/turtle-duo-native-gateway-proposal.md)
is **PROPOSED / NOT APPROVED**; the current architecture is not replaced.
Hook instrumentation is paused and preserved. TLS identities/provisioning,
bounded transport, exact typed adaptation, credential custody and actual
lease continuity remain pending review/validation; any contract-preservation
failure blocks the variant. Owner decision is required before implementation
or measurements. B stays OPEN / NO-GO; F3 remains unqualified; E1/A and C/D
are unchanged. No activation or availability claim follows.

### R09 follow-up — temporary bench instrument access, 31 Dec 2026

Temporary access to an oscilloscope, bench supply and multimeter has been
reported; instrument specifications, accessories, condition, qualified
assistance and the available measurement window still need confirmation.
Prioritize Phase 0 inventory and passive checks, Phase 1 bench-fixture and
circuit/quote preparation, and separately authorized disconnected diagnostics
with no actuator path. A qualified instrument loan is not a circuit release,
E9/C/D acceptance, or a permanent cost saving; reserve later access for
integrated qualification and retests. Actual procurement remains blocked until
technical and complete delivered-cost gates pass and the owner authorizes it.
Do not advance physical traction tests to meet an instrument-return deadline.

### R07 follow-up — native prototype stop compatibility blocker, 31 Dec 2026

The separately authorized disconnected native gateway/ingress prototype has
[isolated endpoint results and an independent aggregate](../software/turtle-duo-e2-authority-integration.md#31-december-2026--authorized-native-prototype-isolated-checks-and-blocked-ab).
Its functional checks do not complete the mandatory isolation gate. The
canonical `motion/stop_request` contract requires reliable depth 4 with 250 ms
lifespan; frozen v10 uses reliable depth 8 without lifespan. Neither endpoint
requirement nor v10 was changed. A canonical-to-canonical synthetic test cannot
resolve that mismatch, and live activation is guarded. All six conditional A/B
positions remain NOT RUN; no Pi contact/preflight or continuity claim exists.

**Owner decision requested:** review how to reconcile the frozen comparison
fixture with the canonical stop contract in a separately scoped change, without
weakening the requirement or silently editing historical v10. Complete remaining
transport/memory, integrated fault-closure and service/secret-isolation evidence
before any later Pi confirmation/preflight and measurement registration. Do not
choose a replacement QoS or infer authorization to amend either baseline from
this blocker. B remains OPEN / NO-GO; F3 unqualified; E1/A and C/D unchanged.

### R09 follow-up — bench supply qualification, 1 Jan 2027

The reported oscilloscope and multimeter are candidate bench instruments;
functional checks, probe compensation and meter protection remain pending.
The available mains-connected supply is an exposed non-qualified assembly:
output, isolation, current limiting and protection are not established. Do
not energize or connect it to any test equipment or project circuit. A
qualified current-limited bench supply and competent assistance remain
required for applicable powered circuit tests. Instrument-only reference
checks and unpowered component checks may be planned independently; no
procurement, electrical release or gate acceptance follows.
