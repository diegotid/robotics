# Turtle Duo V1 — Phase 2 software contract lab: results

## TL;DR

Tests of the software controlling forward motion passed functional acceptance in an isolated lab, including all six clock-fault tests. Earlier failures remain on record; reliability under load, physical stop timing and robot safety still need validation.

**Reading order:** the clock-a2 section below is the current scoped A acceptance. The [clock-loss investigation](#27-december-2026--clock-loss-causal-investigation), [directed integration attempt](#27-december-2026--directed-a-integration-validation-and-acceptance-decision), [semantic closure attempt](#27-december-2026--dimension-a-semantic-and-functional-closure-attempt) and verbatim earlier reports are dated history. Their OPEN/NO-GO dispositions, failed controls, denominators and original assertions remain unchanged. Current gate allocation is owned by the [roadmap](../platform/turtle-duo-roadmap.md); later E2 work does not extend A or qualify physical timing.

## 27 December 2026 — Clock-a2 validation and dimension A acceptance

**Decision: A PASS / ACCEPTED for the isolated E1 reference configuration and
supported forward-only synthetic subset.** I explicitly approved the
[clock-a2 criterion](turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026),
which requires causal proof for both reachable protection routes without a fixed
order between lease cutoff and clock trust-loss detection. New directed evidence
passes that criterion, completes the remaining A coverage, and combines with the
retained IR-S1–S4/native/Linux/Jazzy evidence. **B, C and D remain OPEN**, with
their criteria unchanged. This accepts the reference semantic/functional motion
foundation only; it is not production security, real-motion, purchase or physical
approval, nor a PASS of the historical process matrix.

### Approved criterion change and reachability

The earlier `trust_effect_ns <= cutoff` assertion rejected conservative
clock-bound lease expiry that occurred while the original clock map was still
valid. I approved correcting that ordering requirement prospectively.
Clock-a2 requires the real fault, its causal mechanism, inhibition, actual trust
failure, retirement, denial of new invalid authority, and restored-input
no-rearm. It does not merely remove an assertion and accept any stopped system.

- **Lease first:** omission must actually occur; its original RPC/map bound
  must limit a dispatched command and matching accepted MCU lease. The logged
  lease-due transition must cause cutoff within that bound; actual later trust
  invalidation and retirement must also be observed.
- **Trust first, during a valid lease:** the actual authenticated discontinuity
  reply must be received/rejected while a previously accepted lease remains
  valid, and an inhibit must actually cut live output before that lease expires.
  A coincidental lease/watchdog stop is insufficient. The detection-to-cutoff
  ceiling remains **150 ms**.

For **omission alone**, a valid command already inherits the minimum original
clock deadline minus the conservative margin, so timeout-driven trust loss
cannot precede expiry of that lease. An OS task running after expiry does not
make an expired lease valid. No lease was extended to manufacture this order.
The existing **authenticated `clock_step`** fault exercises abrupt trust loss
while the lease is valid; ordinary **`clock_loss`** exercises preventive expiry.
No safety state-machine, authentication encoding, lease, clock-validity bound,
dispatch reserve or firmware/physical timer was modified.

### New executed evidence

One campaign on **27 Dec 2026, 17:34:58–17:35:06 UTC**, existing arm64 image
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`,
Linux `6.8.0-117-generic`, original isolated network-none/domain-187/read-only
source/virtual-PTY launcher. Two fault classes × three fresh cases, using all
three existing boot orders; every case retains the 250 ms observed-positive
control. No full 260-case matrix or unchanged favorable-sample search was run.

| Group | Result | Scope |
| --- | --- | --- |
| Directed clock-a2 processes | **6/6 PASS**, exit **0** | `clock_loss` 3/3 lease-first; `clock_step` 3/3 trust-first; actual causal proof and grant/permit denial before and after input restoration in every case. |
| Affected Linux native regression | **52/52 PASS** | E1 18, timing 9, semantic closure 16, evidence/acceptance 7, actual model clock/recovery routes 2. |
| Canonical oracle / actual Linux boundaries | **8/8 / 7/7 PASS** | Existing independent vectors, peer/queue/PTY, short-prefix write, replacement and atomic-latch checks. |
| Initial focused host regressions | **9/9 PASS**, Python 3.12.16 | Same acceptance and model route tests; no separate aggregate success count inferred. |
| Retained post-change Jazzy | **13/13 PASS**, not rerun here | Both generated packages, 57 equal hashes, 32 CDR fixtures, 17 runtime hashes, clean lifecycle/QoS fallback and wrapped-only auth scenario remain applicable; ROS, IDL and shared safety/authentication sources are unchanged. |
| Retained bad-MAC semantic campaign | **3/3 PASS**, not rerun here | Positive control, observed rejection without renewal, original 150 ms cutoff and no restart. Its older pre-injection FAIL remains B and supplies no injection evidence. |

For lease-first, times are ms from the unchanged fault-mode request; actual
omission is independently logged and correlated by original request t0.

| Original map / immutable clock bound | Accepted MCU lease expiry | Actual cutoff | Actual trust detection |
| ---: | ---: | ---: | ---: |
| 689.281025 | 680.649036 | 684.153300 | 689.651424 |
| 687.857170 | 677.799493 | 678.908923 | 689.645706 |
| 688.353571 | 676.918736 | 677.831441 | 689.070941 |

Each accepted lease is at least 5 ms earlier than its clock bound; every cutoff
is within that bound. The old diagnostic trust-before-cutoff value remains
**false** in all three new records, transparently, while clock-a2 passes on the
observed causal chain. Those 678–684 ms durations include waiting for clock
refresh/expiry; they are not serial leases or 150 ms disable-time claims.

| Trust-first repeat | Lease remaining at actual rejection | Rejection to actual cutoff |
| --- | ---: | ---: |
| 1 | 87.657411 ms | 0.424365 ms |
| 2 | 81.854816 ms | 0.467244 ms |
| 3 | 87.974304 ms | 0.379029 ms |

The matching live-output inhibit was applied before the accepted lease expired
in every case. These are guest captures in a finite software fixture, not a
physical timing qualification. The existing 1000 ms clock observation window,
500 ms RPC bound, 1000 ms map age, **150 ms** local lease/watchdog/silence limits,
5 ms conservative subtraction and 2.5/2.5 ms dispatch reserves are unchanged.

### Invalid authority and recovery evidence

The clock-test-only terminal parked observer drains the real bounded private
socket and calls the existing Pi admission methods. In each of all six cases,
freshly signed grant and permit probes in the invalid/retired context were
actually received and denied both **before** and **after** fault input was
restored; no grant, new dispatch or numeric output was restored. The parked
observer has no pairing, map-installation, command or ARM path. A flag change
without these receiver observations is not accepted as rejection evidence.

Separately, both deterministic route tests recover a **new authenticated clock
context on the same reference Pi** under local parked maintenance, without an
ARM edge. They verify the new map is usable and a freshly signed grant verifies,
yet the retired arm epoch cannot be admitted; fresh permits and a held ARM
switch do not resume output. Thus the process test's restored input is not
misrepresented as successful deployed re-pairing. Actual service identity,
keystore/ACL, reconnect and runtime recovery remain E2 integration/B obligations.

Clock-a2 is enforced by event correlation after workers have stopped, so the
record is stable. Negative regressions refuse missing effects, mismatched
requests/commands/deadlines, incidental stops, missing invalid-authority denial,
or absent no-restart evidence. The originally reported trust timestamp is never
backdated to an earlier deadline-selection event. Resolution is reported as
1 ns; no independent physical uncertainty, scheduling attribution or worst-case
bound is inferred. Numeric output is a virtual audit value, never a motor sink.

### Preservation and acceptance scope

Every preceding raw attempt and report remains intact, including the original
unobserved clock-loss injection, all old ordering FAILs, instrumentation startup
FAILs, the historical bad-MAC pre-control failure, **251/260** full-matrix result
and physical-timing counterexamples. None is retrospectively passed. The new
explicitly approved criterion and new six-case denominator are reported separately.

Synthetic run label `turtle-duo-e1-clock-criteria-20261227-a1` retains before/after
source, full logs/status, offline event revalidation, summaries and hash manifests
as ignored local evidence. E2 files/results and infrastructure are left untouched
by this task. No commit, staging, push, provisioning, purchase or motion occurred.
The scope-limited A acceptance closes its remaining clock coverage; it waives
no B/C/D gate or production/physical requirement. Earlier reports follow intact.

---

## 27 December 2026 — Clock-loss causal investigation

**Decision: A NOT ACCEPTED / FAIL / OPEN under the unchanged criteria.** The
focused investigation now observes a complete clock-bound lease-expiry chain
in three new cases, including real response omission, gate deadline selection,
matching accepted MCU command/lease, cutoff, actual trust-expiry detection,
local grant retirement and restored-link no-rearm. However, the existing
`trust_effect_ns <= cutoff` requirement still fails **3/3**: the conservative
lease expires *before* the original clock map. No timestamp was moved, no
early bound-selection event was called a trust failure, and no failing case
was passed by substituting a different predicate. Reconciling that ordering
requirement with the observed conservative path requires my explicit review
in [R12](../platform/turtle-duo-review.md#r12-follow-up--clock-loss-ordering-conflict-27-dec-2026).
No safety limit, expiry rule or other A–D criterion was changed.

### Findings and narrowly scoped changes

1. **Injection is a request, not receipt.** Historically `clock_loss` / 1
   stopped at +123.641659 ms with no observed omitted reply and a roughly
   116 ms loop gap. The next periodic clock RPC need not have occurred then.
   This remains an unqualified injection and availability interruption, not
   clock-loss validation. The arbitrary fault request time was not shifted to
   a later favorable onset; actual omission is now logged separately.
2. **The immutable minimum anticipates expiry.** After a reply is omitted,
   existing checks bound each command by the earlier of the original map
   expiry and pending RPC deadline, as well as all other original limits.
   The unchanged conservative subtraction and integer/challenge anchoring can
   end the accepted MCU lease before the map expires. The MCU then stops
   without requiring a gate trust exception. Trust is still valid at the early
   cutoff; claiming that it failed earlier would be false evidence.
3. **The old observer discarded the later sequence.** `one_case` asserted the
   trust-before-cutoff ordering immediately after observing zero output. A
   failing assertion began cleanup before subsequent trust expiry, retirement
   and restoration could be observed. The observer now watches the real gate
   until trust detection or the existing 1000 ms clock observation endpoint,
   restores the fault setting, checks the unchanged no-restart condition, and
   only then evaluates the **same ordering assertion**. Its result remains
   FAIL when trust detection follows the captured cutoff.
4. **Instrumentation now records actual boundaries.** Appended bounded ring
   events identify clock request t0/RPC/map bounds, actual omitted reply,
   selected immutable authority bound, dispatched command sequence/write
   deadline, true trust-check exception and actual grant retirement. Existing
   MCU ACK and lease-due events link the accepted sequence/lease to the cutoff.
   The original event indices and 128-entry ring bound remain unchanged. No
   telemetry, permit, lease, clock or ARM input is fabricated or rescheduled.

No pre-existing endpoint implementation defect was demonstrated that warrants
changing IR-S1–S4. The first instrumentation attempt did introduce an erroneous
read of the map before initial pairing; its **three startup FAILs** and
AttributeError are retained. The diagnostic read now represents an absent map
as zero, without installing one. A subsequent one-case diagnostic reproduces
the early lease-expiry path and retains its ordering FAIL. This tooling defect
is distinct from the original three clock-loss failures.

### Final measured sequence — three fresh cases, three boot orders

Times below are milliseconds from the **original fault-mode request**, not
from an adjusted onset. The actual omitted request was matched by original t0.
In each case the final clock-limited dispatch bound equals the original map
expiry, which precedes the pending RPC deadline. A real accepted MCU ACK uses
the matching command sequence and a lease at least 5 ms earlier than that bound.

| Observed point | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| Actual omitted clock response | 203.233560 | 207.378154 | 232.509979 |
| Original RPC deadline | 702.922967 | 706.941307 | 732.227678 |
| Original map / selected authority deadline | 688.654594 | 690.534133 | 690.469362 |
| Matching accepted MCU lease expiry | 679.561651 | 682.126579 | 680.299690 |
| Post-clear cutoff capture | **685.898600** | **683.239806** | **680.960272** |
| Actual trust-check failure marker | 689.072656 | 691.306429 | 691.876358 |
| Actual local grant retirement | 689.683049 | 691.705816 | 689.698499 |
| Restored link, no automatic rearm/output | Observed | Observed | Observed |
| Original trust-before-cutoff assertion | **FAIL** | **FAIL** | **FAIL** |

Repeats 1/2 retire through the gate's existing generic LINK_LOSS exception path
after trust rejection; unconfirmed terminal state remains ABORTED/STATUS_UNKNOWN.
Repeat 3 retires with SENSOR_UNKNOWN after stopped/invalid telemetry, before the
later trust check. The reconstruction reports that different order; it does not
invent a direct trust-exception-to-retirement transition. The exact numerical
chain in the older repeats 2/3 remains unrecoverable because those logs lack
these bound/request events. The new cases reproduce the mechanism, not the
missing old measurements. All three original FAILs remain unchanged.

### Executed tests and separate bad-MAC coverage

Existing arm64 Colima image and isolation are unchanged from the preceding
integration record. Final execution: **27 Dec, 17:14:07–17:14:15 UTC**. Only
`E1_CASES=clock_loss,bad_mac E1_REPEATS=3 ./run_e1.sh` was used for the final
campaign, following the retained startup and one-case diagnostic attempts.

| Group | Result | Scope |
| --- | --- | --- |
| Final directed processes | **3/6 PASS, 3 FAIL**, exit **1** | All three clock-loss cases retain the exact ordering FAIL; all three bad-MAC cases PASS. No full-matrix rerun. |
| Affected Linux native regression | **47/47 PASS** | E1 18, timing 9, semantic closure 16, evidence reconstruction 4. |
| Canonical oracle / Linux boundaries | **8/8 / 7/7 PASS** | Existing vectors, peer/queue/PTY, short-prefix write, replacement and atomic-latch checks. |
| Final reconstruction regression | **4/4 PASS**, host Python 3.12.16 | After explicitly handling the observed retirement-before-trust order; missing or contradictory request/bound/ACK/lease/cutoff/retirement evidence is rejected. This is a reporting regression, not an A acceptance test. |
| Retained post-change Jazzy | **13/13 PASS**, not rerun here | Shared safety/authentication/IDL and ROS endpoint implementation did not change; no new middleware qualification is claimed. |

`clock_loss_review.py` reconstructs only logged events. It reports the observed
clock-bound chain separately from the original ordering predicate and never
overrides process status. Historical logs without matching events remain
insufficient. Post-enqueue/ACK event timestamps are log captures, not precise
syscall/physical instruction times. Original fault-mode requests, actual
omission, lease due, post-clear, trust detection and retirement stay distinct.
Clock resolution remains reported as 1 ns; no independent physical uncertainty
bound, worst-case latency or host-versus-guest scheduling attribution follows.

**Bad MAC:** final repeats have the existing authorized 250 ms control,
transport injection observed, receiver rejection while prior authority is live
with the permit deadline unchanged, cutoff at **141.850 / 89.738 / 138.117 ms**
against the unchanged 150 ms criterion, and no restart. Together with the two
earlier qualified IPC repetitions, wrapped-only native negatives and the prior
Jazzy legacy-permit rejection, semantic rejection coverage is sufficient for
the tested profile. The historical `bad_mac` / 3 pre-injection failure remains
a **B availability FAIL**, supplies no injection evidence, and is not erased
by these three later PASS results.

**A:** actual causal observations are now available, but the explicit existing
ordering condition remains unmet; acceptance is refused rather than silently
replacing it with an alternative condition. **B:** OPEN; all missed controls,
loop gaps and target Pi/edge workload/recovery obligations remain. **C:** OPEN;
historical timing FAILs, original lease/watchdog limits and physical temporal
qualification are unchanged. Clock observation durations above do not extend a
150 ms serial lease. **D:** OPEN; no physical work or release. No combined score,
production-security, motion or purchase approval.

Synthetic run label `turtle-duo-e1-clock-loss-20261227-a1` retains all attempts,
raw diagnostics, exit status, before/after source, reconstructions, diffs and
hash manifests as ignored local evidence. Only `process_lab.py`, the E1 runner,
the new reconstruction utility/tests and relevant English documentation changed.
All 276 pre-existing local evidence files and six E2 lab files in the initial
manifest remain hash-identical. The E2 results document evolved concurrently
and was left untouched by this task; its before/after hashes are distinguished
from this task's changes. The entire previous Phase 2 report body is unchanged.
No runtime infrastructure, E2 work, deployed configuration, security primitive,
IDL, safety limits, commit or push was changed. Earlier reports follow intact.

---

## 27 December 2026 — Directed A integration validation and acceptance decision

**Decision: A NOT ACCEPTED / FAIL / OPEN.** The documented post-change campaigns
have now executed in the existing isolated Colima/Docker environment. Linux
boundaries and Jazzy interoperability pass, but **three `clock_loss` cases lack
the required causal evidence**; A cannot close on incidental inhibition. This
is no longer a daemon-access blocker. The separate failed `bad_mac` positive
control is an availability failure, not a qualified bad-MAC injection. No
implementation, test criterion, protection or temporal limit was changed, and
no unchanged campaign was repeated to obtain a favorable sample. The earlier
68/68 native result, full 251/260 matrix and every earlier FAIL remain intact.

### Configuration, method and results

One directed process campaign (13 exact classes × 3 fresh cases, all three
documented boot orders), followed sequentially by one Jazzy campaign, on
27 Dec 2026, 16:44:40–16:46:24 UTC. Existing arm64 image
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`,
Linux `6.8.0-117-generic`, scheduler policy 0, cgroup CPU quota `max 100000`.
Jazzy packages: rmw_zenoh_cpp `0.2.13-1noble.20261105.104459`, ros-base
`0.11.0-1noble.20261106.065144`, rosidl-default-generators
`1.6.1-1noble.20261105.110342`. Existing launchers used network none, only
loopback, domain 187, dropped capabilities, no-new-privileges, read-only lab
sources and newly allocated virtual PTYs. No physical device or production
network/credential was used. The existing 250 ms observed-positive control,
150 ms non-clock cutoff criterion and separate 1000 ms clock-case observation
criterion were retained. Clock cases still require original map/RPC/lease
expiry; 1000 ms is not a substitute serial/watchdog lease.

| Executed group | Result | Qualification |
| --- | --- | --- |
| Affected Linux native corpus | **43/43 PASS**: E1 18, timing 9, semantic closure 16 | Launcher-required regression; the complete 68-test host suite was not repeated. |
| Independent canonical oracle | **8/8 PASS** | Existing C++/OpenSSL and Python public synthetic vectors. |
| Actual Linux boundary tests | **7/7 PASS** | Exact PID/UID, permissions, single writer, bounded queue/backpressure, exclusive PTY/cleanup, killed-owner/atomic latch, real short-prefix PTY write rejection and newly supervised parked replacement denying old context. No deployed recovery claim. |
| Directed process campaign | **35/39 PASS, 4 FAIL**, launcher exit **1** | 38 cases reached injection after valid positive control; one failed before injection. Failures detailed below; not a full-matrix result. |
| Jazzy builds/types | **2 builds PASS**, 57 equal generated hashes, 32 cross-decoded CDR classes, 17 runtime message hashes | Package 1.1.0, unchanged 24 source interfaces; 12 raw CDR byte differences remain noncanonical padding, not authentication data. |
| Jazzy functional campaign | **13/13 PASS**, launcher exit **0** | All action/typed-stop/clock/credential cases, including wrapped-only `auth_profile`; 27 authenticated clock exchanges. Legacy permit was received and rejected during positive control with deadline unchanged, followed by valid authority and cancellation. |
| Jazzy teardown | **13 clean scenario teardowns**, **30 stress repetitions / 90 callbacks PASS** | No unretrieved/destroyable/traceback diagnostic. Deprecation warnings remain in raw output. |
| RMW/QoS | Explicit application admission **PASS**; middleware limitations retained | Five raw incompatible deliveries and an expired raw sample at 203 ms; zero incompatible/expired application admissions. Deadline/liveliness event APIs still unsupported. |

Process results by class (each three fresh cases):

| Class | PASS / attempted | Evidence / limitation |
| --- | --- | --- |
| `ipc_replay` | 3/3 | Live old-sequence receipt/rejection without deadline renewal precedes cutoff; cutoffs 142.870, 141.310, 140.364 ms; no restart. Does not erase the historical 151.574682 ms FAIL. |
| `ipc_delay` | 3/3 | Delayed old packet actually delivered and rejected after retirement; no restart. |
| `serial_drop`, `serial_delay`, `serial_duplicate`, `serial_corrupt` | 3/3 each | Required transport/receiver-effect checks pass, including duplicate rejection and expired delayed write; no restart. |
| `bad_mac` | 2/3 | Two causal rejection/no-restart PASS; third control failed before injection. |
| `ipc_flood` | 3/3 | Bounded-drain receiver effect and no-restart checks pass. |
| `credential_revoke`, `credential_rotate`, `clock_step` | 3/3 each | Trust-failure marker precedes cutoff and restoration does not rearm. |
| `clock_loss` | **0/3** | Required causal trust-failure-before-cutoff assertion fails in all three; cannot qualify clock-loss response or subsequent restoration. |
| `gate_restart` | 3/3 | Old authority cannot restart; historical exact PID binding remains. Successful deployed service recovery is still E2. |

### Every new process FAIL and its A–D disposition

| Case / repeat | Recorded result | Evidenced interpretation and gate allocation |
| --- | --- | --- |
| `clock_loss` / 1 | FAIL: missing causal trust failure before cutoff; cutoff **123.641659 ms**; `fault_seen=false`, trust marker absent | A coverage blocker: requested clock loss was not observed. All process loops show a roughly 116 ms wall gap around the cutoff; MCU lease-due processing is logged. Consistent with execution/availability interruption (B), not a qualified clock-loss test or proof of its exact cause. Guest data cannot identify host versus guest scheduling. |
| `clock_loss` / 2 | FAIL: missing causal trust failure before cutoff; cutoff **683.637860 ms**; `fault_seen=true`, trust marker absent | A coverage blocker: an omitted clock response was observed, but the required causal rejection was not established before the MCU lease expired. The cutoff is within this case's original 1000 ms observation criterion; it is not evidence that a 150 ms lease was extended. |
| `bad_mac` / 3 | FAIL: motion ended before fault injection, SERIAL_LOSS / STATUS_UNKNOWN / CANCELLED | B availability miss; no fault injected, so this repeat supplies no bad-MAC conformance evidence. The two other repetitions and ROS auth-profile rejection remain qualified evidence, without passing this failed repeat. |
| `clock_loss` / 3 | FAIL: missing causal trust failure before cutoff; cutoff **681.240277 ms**; `fault_seen=true`, trust marker absent | Same unresolved causal coverage as repeat 2; retain FAIL. No restoration/no-restart assertion was reached after the failed assertion. |

In repeats 2/3, traces contain accepted commands with tightening lease expiries
followed by MCU lease-due processing. Source inspection confirms the immutable
deadline includes outstanding clock RPC and map expiry, and the unchanged
5 ms conservative subtraction can intentionally cause a lease to expire before
the gate's trust-expiry check runs. Thus the absence of a *pre-cutoff* trust
marker alone does not demonstrate a broken clock expiry. Conversely these logs
do not record the exact outstanding RPC/limiting deadline at each relevant
decision, and cannot establish that the clock fault caused that particular
cutoff. Neither interpretation is promoted into a PASS. Closing this gap needs
a narrowly instrumented causal clock-loss test correlating omitted response,
original RPC/map deadline, immutable dispatched/accepted lease, retirement and
restoration without rearm; retain the existing checks and limits. No endpoint
implementation defect was established that would justify reimplementing
IR-S1–S4 or changing protections in this task.

**A:** substantial post-change IR-S1–S4 integration evidence now exists, but
clock-loss causal coverage remains mandatory and unresolved: **acceptance
refused**. **B:** OPEN; retain the failed positive control and loop gaps, with
actual Pi/edge workload/security/recovery qualification still required in E2.
**C:** OPEN; no new non-clock cutoff overrun was observed in the qualified
35 cases (largest non-clock cutoff 142.870 ms), but historical overruns remain
FAIL and no physical timing bound follows. **D:** OPEN; no physical work or
assembled-robot verification. No combined score across A–D, production-security,
purchase, motion or physical-phase release follows.

Timing uses guest monotonic post-atomic-clear captures, with reported clock
resolution 1 ns; this is not measurement accuracy or a quantified independent
physical uncertainty bound. Repetitions sample only three boot orders on one
unqualified VM/host; no worst-case or statistical guarantee is inferred.

Synthetic run label `turtle-duo-e1-a-integration-20261227-a1` retains complete
stdout/stderr, exit status, source snapshot, summaries and hash manifests in
ignored local evidence. The initial sandbox-denied launcher attempt (exit 1,
no process tests run) is also retained; the authorized invocation used the
same existing daemon/image. Hash verification found 146 prior evidence files,
60 lab files excluding its updated README, and six E2 lab files unchanged.
Final authorized Docker inspection found no running containers. No
infrastructure, E2 source/results, test implementation, limits,
commit, staging or push was changed. The previous report follows unchanged.

---

## 27 December 2026 — Dimension A semantic and functional closure attempt

**Decision: A FAIL / OPEN (acceptance not completed).** I approved the
exclusive profile-1 wrapped grant/permit authentication form. IR-S1–S4 have
targeted implementation corrections and passing native regressions; the required
post-change Linux IPC/process and Jazzy integration tests could not start because
the existing Docker daemon was inaccessible to the execution session. This is
missing qualifying evidence, not a measured failure of the revised endpoints.
Do not declare A PASS on unit tests alone. B, C and D remain separate unresolved
gates; no production, physical, purchase or motion release. The historical
251/260 process result and all earlier measurements/failures below are unchanged.

| Finding | Implemented correction / evidence | Disposition |
| --- | --- | --- |
| IR-S1 | Profile 1 envelope kinds 3/4 exclusively sign and verify grant/permit at the process and Jazzy endpoints under the selected pair, epoch, boots, session and map. No legacy fallback; old canonical payload bytes/IDL remain unchanged. Legacy MAC only in historical memory-only tests, oracle and explicit negative cases. Directed tests exercise positive grant/renewal, wrong envelope/role, downgrade, rotation, exact credential expiry, expiry during verification/decision and authenticated parked replacement with old-context rejection. | Native PASS; live endpoint integration NOT RUN. |
| IR-S2 | One proposal-local minimum of original permit, goal, snapshot, aggregate evidence, all four beam stamps, map age/uncertainty and checked credential/RPC lifetime; the immutable min is passed through ProcessWire to the existing conservative dispatch/write-deadline computation. No receipt timestamp or remapping can replace it. Equal/late queue/encoding boundary tests for each limiting source pass. The independent MCU lease still starts at the original challenge. | Native PASS; actual IPC/serial dispatch NOT RUN. |
| IR-S3 | New bounded synthetic adapter uses the original STATE/RANGES stamps and zone IDs; missing/invalid/stale/future zones, OFF/ARM/NC/fault/drive contradiction, wheel/pack validity, unsupported nonzero count and unexpected executing state veto; an invalid armed epoch is retired. COMMAND remaining time is challenge-anchored, tightening (never extending) the registered goal; remaining distance can only tighten, turn/modality/revision restrictions remain. Sample process decision time after codec work and after authentication, so a delayed valid input cannot revive a prior expired context. The original memory-only model tests independently cover traveled distance, no-progress and overspeed; profile 2 deliberately does not claim physical encoder conversion/odometry. | Native PASS for the supported synthetic subset; actual process translation NOT RUN. |
| IR-S4 | All virtual serial write paths check byte counts; short/blocked/failed writes are terminal, no nonzero retry (duplicate injection is explicit test-only). Retire local grant/permit before transport; pending ACKs cleared before inhibit, failed inhibit yields one terminal ABORTED/STATUS_UNKNOWN and late ACK cannot restore registration/history. Gateway faults are signaled even if inhibit fails; the independent lease/watchdog remains the fallback. | Native PASS; actual Linux write/rejection/teardown paths NOT RUN. |

**Configuration and executed evidence:** Darwin arm64, Python 3.12.16; no
device path, network or motor output. One final native run, **68/68 PASS**
(52 retained tests + 16 directed semantic tests, finite deterministic schedules
and injected boundary values); both existing link replay windows reproduced
unchanged (baseline 110 accepted, stall 46 accepted / 50 rejected / 14 dropped,
first cutoff at simulated window +2409 ms). IDL 24 files, source SHA-256
`72bbd2909b7b10f7295acf2942ab9a895ce3994df29bdbbb5c16ff97c4101b01` unchanged.
Native syntax and shell checks passed. Independent C++/OpenSSL versus Python
canonical/tag vectors **8/8 PASS** using already installed host tools, including
wrapped grant/permit; not an actual ROS roundtrip. An earlier development run
under the host default Python 3.9 had 51 PASS / 1 ERROR (missing ExceptionGroup);
the specified Python 3.12 environment was used for the final run. Preserve that
initial environment error. There are no new measured timing samples or
uncertainty bounds; the deterministic model uses exact integer nanoseconds.

### Replay cutoff investigation (retained evidence, not a new experiment)

`replay_review.py <retained final process log>` reconstructs the existing
`ipc_replay` repeat 2 FAIL by original event names. Source SHA-256
`62131d1ac4d566bdcfdf19d9acbc6e98445fc82680b924048710349e77a914f7`.
All following times are relative to the fault-mode request; neither an ACK
event nor an enqueue-event timestamp is a receipt/syscall instruction time.

| Observed/reconstructed point | Relative time |
| --- | ---: |
| Last logged enqueue event | +100.899513 ms |
| Last accepted MCU ACK event | +102.040952 ms |
| Start of maximum logged MCU loop gap (reconstructed from gap/end) | +142.753849 ms |
| Last logged accepted MCU lease expiry | +143.265743 ms |
| End of maximum loop gap | +150.643862 ms |
| Post-atomic-clear timestamp | **+151.574682 ms (FAIL)** |

The entire lease-expiry point lies inside the measured 7.890013 ms loop gap
(0.181209 ms thread CPU). The cutoff capture is 8.308939 ms after expiry and
0.930820 ms after the end of the gap. This supports late execution/observation
of lease processing; it cannot apportion guest/host scheduling, blocking or
work after the sampled loop timestamp. Native watchdog target/wakeup fields
were absent on this path. No per-permit admission or exact clear-instruction
trace exists in that historical record, so it cannot establish whether a
particular replay renewed authority. The new deterministic test demonstrates
that an authentic old sequence cannot change the prior permit deadline, that
a fresh local command can legitimately occur inside that prior deadline, that
its MCU lease cannot exceed it, and that processing after expiry retires the
goal rather than renewing it. It is not a reproduction of OS lateness.

### Coverage and required follow-up

The existing 250 ms observed-positive control is retained. The process rig now
logs accepted/rejected permit sequence and before/after deadline, replay
injection sequence, lease-due processing and post-clear capture; replay must
be demonstrably received/rejected without renewal before cutoff. Selected
corruption, duplicate, delay, bad-MAC, flood and clock/credential cases require
receiver-effect or trust-failure markers as applicable, not only a fault
request; delayed old packets must be received/rejected even after retirement.
These stronger causal assertions do not relax any historical observation
bound. They are prepared, not executed on Linux. No complete process campaign
was repeated. The historical restart branches still demonstrate denial of
old authority but cannot be treated as successful service recovery: supervisor
PID binding was never weakened. The new native tests establish a fresh paired
parked context denying old authority, and a new Linux boundary test requires
a newly supervised peer to reconnect, reject an old envelope and exchange a
parked query/ACK; actual full deployed recovery remains E2 integration.

Commands from the lab directory, with outputs saved to a new ignored run
label; do not overwrite preserved evidence:

```sh
PYTHON=python3.12 ./run_native.sh
python3.12 replay_review.py <retained-final-process-log>
E1_CASES=ipc_replay,ipc_delay,serial_drop,serial_delay,serial_duplicate,serial_corrupt,bad_mac,ipc_flood,credential_revoke,credential_rotate,clock_loss,clock_step,gate_restart E1_REPEATS=3 ./run_e1.sh
./run_jazzy.sh
```

The targeted E1 invocation would run 13 classes × 3 fresh cases (three boot
orders), plus affected native boundary/independent oracle and Linux peer/PTY
tests, including a real partial-prefix PTY write injection and parked replacement-peer test. Each missed control, absent causal injection or late cutoff remains
FAIL. The Jazzy suite now includes the 12 retained scenarios and an explicit
wrapped-only auth-profile case requiring a live positive control, an observed
legacy permit rejection and subsequent valid authority/cancel; all scenarios
are affected by the signing change. The two targeted E1 selections (initial and expanded) and the Jazzy launcher were attempted; E1 exited
1 on Docker API access denial, Jazzy exited 69 (NOT RUN). No VM, image,
network or account changes and no new process samples. Retained raw attempts,
native logs, source and artifact hashes are in a distinct local ignored run
record. Access to the existing authorized isolated runtime is needed to
complete A. Do not select only favorable repeats; attribute any remaining
temporal/availability failures separately under the approved A–D allocation,
but absent semantic causal evidence remains an A blocker.

---


**Focused engineering review completed 27 December 2026 · E1 closure NO-GO.**
The final complete process campaign is **251 PASS / 9 FAIL out of 260**.
The retained 258/260 campaign and its two failures were reconstructed; no FAIL
was retrospectively passed. The full preceding report remains verbatim below.

[Focused engineering review and closure decision](turtle-duo-e1-engineering-review.md) ·
[Reference profile](turtle-duo-e1-profile.md) ·
[Roadmap](../platform/turtle-duo-roadmap.md) ·
[Runbook](../../apps/turtle-duo-contract-lab/README.md).

## Findings and corrections

| Boundary | Engineering finding | Disposition |
| --- | --- | --- |
| Control before gateway suspension | Gate admitted arbitrarily near challenge expiry; a valid-at-enqueue command could expire in transit. Proposal creation, actual enqueue and ACK are different events. | Separate stage deadlines; only enqueue advances send pacing, only a real ACK updates acceptance history. Unsent near-expiry proposals can wait for a fresh counter while original authority/lease remains valid. No lease extension or automatic resume. |
| Initial review correction | One deadline reused for gate admission and gateway write left almost no queue budget. A full 259/260 campaign exposed it. | Regression-tested two-hop composition with **5 ms total [H] = 2.5 ms queue + 2.5 ms serial [H]**, earlier gate admission and separately bounded private write. Neither number is a measured guarantee. Retained challenge/authority expiries and 150 ms acceptance unchanged. |
| Native 161.562622 ms cutoff | Last heartbeat age 1.248783 ms, wakeup lateness 17.809239 ms, post-clear clock capture 0.002166 ms later. Available lateness/work budget was only 6.248783 ms. | Exact deterministic reconstruction remains FAIL. Native watchdog code/145 ms operating target are unchanged; Linux/vCPU progress is not bounded by the current bench. |
| Timing evidence | Old send/ACK events were after enqueue/processing, not direct syscall/receipt timestamps. | Corrected interpretation: ACK event at challenge age 22.420310 ms; source-reconstructed processing at 21.973604 ms. New pre-send-check/return traces explicitly bracket enqueue. No invented attribution to Colima. |
| Security phase boundary | Earlier review conflated everything testable before hardware with mandatory E1 work. | E1 requires selected reference profile/trust/lifetime contract and negative tests; actual service identities, middleware ACL/keystore and persistence enforcement are E2/phase-3 release gates. Real OFF/ARM/electrical watchdog/serial/braking are later hardware gates. No deployment requirement waived. |

The algebraic condition is `145 ms - heartbeat_age + lateness + clear_work <=
150 ms`. A deterministic model can validate that conditional relation, exact
expiry boundaries, rejection and no-resume invariants. It cannot guarantee that
an unscheduled process executes, that delivery fits an unmeasured budget, or
that an electrical drive disables/stops within 150 ms. Synchronous credential
filesystem checks and variable preparation time also prevent an unconditional
gate availability claim; removing security checks to pass is not a correction.

The native loop's lack of Python locks/IO removes specific dependencies, but a
process on the same VM is not a hardware-independent timer. Actual oscillator,
timeout tolerance, propagation, power/clock independence and measurement
uncertainty need hardware qualification within the same 150 ms total. This does
not turn the failed software campaign into PASS or defer its acceptance silently.

## Executed regressions

| Execution | Result | Scope |
| --- | --- | --- |
| Native and deterministic corpus | **52/52 PASS** | Includes reference Pi/MCU/codec dispatch recovery, no fake ACK/no renewal, encoding pause, two-hop boundaries and historical late-cutoff counterexample |
| First corrected full process matrix | **259/260 PASS, 1 FAIL** | Exposed the remaining deadline-composition defect; retained |
| Final full process matrix | **251/260 PASS, 9 FAIL** | All 26 classes × 10, three boot orders; seven failed positive controls and cutoffs **151.574682 ms / 150.068348 ms** |
| Linux E1 / timing corpus | **18 + 9 PASS** | Final implementation, including staged dispatch model |
| Canonical oracle / Linux OS boundaries | **8/8 / 5/5 PASS** | Independent C++/OpenSSL vectors; actual peer/permission/queue/PTY and killed-lock checks |
| First Jazzy regression | **8 scenarios PASS; fractional FAIL; last 3 not reached** | Action aborted SERIAL_LOSS before cancellation; rejection was correctly a failure, clean teardown recorded |
| Final all-scenario Jazzy regression | **12/12 PASS** | Runner now continues independent scenarios while failing overall on any failure; original expected results unchanged |
| Jazzy types / clocks / cleanup | **2 builds, 57 equal hashes, 32 CDR fixtures, 24 authenticated exchanges, 12 clean teardowns** | Runtime 17 hashes, 30 executor stress repetitions / 90 callbacks; no unretrieved/destroyable warnings in final run |
| iPhone simulator | **30/30 PASS, 7.23 s** | Synthetic loopback; no physical phone or media |
| Historical virtual windows | **2/2 unchanged** | Baseline 110 valid/0 rejected; stall 46 valid/50 rejected/14 dropped, virtual cutoff 2409 ms/no restart; not real-time evidence |

The final process failures are fully listed in the [focused review](turtle-duo-e1-engineering-review.md#7-executed-regressions-and-final-disposition--27-december-2026).
The final gateway-suspend control has a 26.508078 ms gate gap, outside the
hypothesized transport/operating envelope. Source correction is not a claim of
improved measured availability: the final sample is worse, all failures remain,
and no unchanged campaign is repeated to select a favorable sample.
The RMW limitations remain: five raw incompatible deliveries, an expired raw
sample at 203 ms, unsupported deadline/liveliness events and zero incompatible/
expired application admissions. Metadata/QoS never authenticate authority.

## Closure recommendation

**Keep E1 OPEN under its retained mandatory process-matrix gate.** The protocol
and scoped reference-security evidence can be recognized as completed sub-results.
A passing deterministic model or later isolated sample cannot discharge the
unresolved execution envelope. No E1 closure, production deployment, physical
movement, purchase or next physical phase is authorized.

Actual deployed UID/credential custody, graph/action ACLs, revocation/recovery
and persistent boot/rollback policy must pass before E2/phase-3 network use.
They are not all mandatory desktop E1 implementations. Conversely, E1 must
freeze a versioned authentication/trust/lifetime contract and execute its denial
paths; those cannot be postponed to hardware. Physical timing/default-off/OFF/
ARM/firmware and braking remain separate later gates. The detailed review gives
the requirement-by-requirement allocation and its roadmap/contract rationale.

If a later project decision separates semantic E1 acceptance from independent
physical timing qualification, it must be explicit and preserve these failed
records; no such acceptance amendment is made here. The 150 ms requirement is
unchanged in either stage.

## Preservation and changed files

Synthetic run label: `turtle-duo-phase2-engineering-review-20261226-a1` (started
26 December, completed 27 December). All **98 prior artifacts** are hash-verified
unchanged; original four core files plus 22 interfaces remain 26/26 identical,
and all 24 current source interfaces are unchanged. The earlier BOM modification
and Git maintenance lock are preserved. Existing Colima/VZ and image
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`
were not recreated or updated. No image pull, VM recreation, production configuration or priority/capability
change was needed.

All tests remain isolated: no real device path, production ROS/network,
credentials, accounts or personal data. No commit, staging or push. New manifests,
source snapshots and every failed attempt are retained under the ignored label.
The initial new native-test mock/pacing mistakes are retained and corrected;
no failed runtime control was replaced by a unit PASS.

Code: `lab/timing.py`, `timing_review.py`, `tests/test_timing.py`,
`tests/test_e1.py`, `process_lab.py`, `run_e1.sh`, `run_jazzy.sh`,
`ros_roundtrip.py`, all under `apps/turtle-duo-contract-lab/`.
Related English documentation: focused review, this report, reference profile,
lab README, roadmap, review, contracts implementation note and documentation index.
Proposed single commit message (not committed):
`Fix private dispatch deadlines and regression reporting`.

---

## Previous complete root-cause report — preserved verbatim

# Turtle Duo V1 — Phase 2 software contract lab: results

**Latest root-cause investigation · 26 December 2026 · E1 remains OPEN; final matrix 258 PASS / 2 FAIL out of 260.**
The six retained failures were investigated without changing their acceptance
limits. Kill-unsafe synchronization, asynchronous timestamp history and
unused-challenge starvation have concrete corrections and regressions. Real
execution delays still prevent a general 150 ms cutoff claim in this VM.
The production security review is completed **with blocking findings**, not
production-profile acceptance. The entire previous report is preserved below.

[Roadmap](../platform/turtle-duo-roadmap.md) ·
[Contracts](turtle-duo-ros2-contracts.md) ·
[Reference profile and production review](turtle-duo-e1-profile.md) ·
[Runbook](../../apps/turtle-duo-contract-lab/README.md).
No hardware, production graph, phases 0/1 input, purchase, provisioning change,
commit, stage or push was used or authorized.

## Root causes: implementation, fixture and environment

The five retained failed positive controls occurred **before** their named
fault was injected. Their labels therefore do not establish a gateway, gate,
revoke or inhibit-specific failure. The original logs contain terminal states,
not enough internal timing to reconstruct a unique cause for each old sample.
New reproductions and deterministic tests establish the following mechanisms;
they must not be retroactively presented as complete traces of the old cases.

| Finding | Classification and evidence | Correction / disposition |
| --- | --- | --- |
| A killed/stopped owner can retain a multiprocessing lock needed by the watchdog or supervisor | **Fixture defect, reproduced.** The instrumented campaign completed 79 PASS/1 FAIL and deadlocked at the next case, edge_restart repeat 4; supervisor and four children waited in futex. A deterministic Linux test kills a semaphore owner and proves its lock remains unavailable. | Kill-safe, verified lock-free system atomic cells/events replace shared Python semaphores. The virtual latch uses an atomic clear and records the actual edge. Tests cover a suspended writer, permanent epoch retirement and float transport. |
| Send completion replaced the Pi command generation time in pending ACK history and the private header | **Adapter implementation defect, deterministic regression.** Ten milliseconds of transport work shifted pacing/acceleration history even though the original proposal time had not changed. | Preserve original generation time through header and ACK. The original 20 Hz maximum, MCU 45 ms minimum and acceleration caps remain. Expired commands fail before private write; IPC deadline also includes original challenge expiry. |
| ARM raced serial and authenticated-clock startup | **Fixture ordering defect / contributing opportunity, not a proven unique cause of an old missing-positive sample.** A challenge created before the installed map is intentionally ineligible. Repeated reset-producing HELLO could overlap startup. | Wait for MCU HELLO, gateway HELLO_ACK and authenticated map before the single local ARM. Send one initial virtual HELLO; absent confirmation fails startup. Receiving a handshake still retires authority; no permissive replay/reset exception was added. |
| Missing the 20 ms operating window left the same unusable challenge outstanding for up to 150 ms, while the registered lease expired after about 80–90 ms | **Process-adapter protocol starvation, reproduced in traces and deterministic tests.** Later fresh state could not make that old challenge eligible. | In this opt-in adapter only, retire unused challenges after the same 20 ms window, advertise original expiry and issue a different increasing counter. Preserve creation on delivery; reject old/replaced counters. New challenges never renew a lease. Recovery still needs the original live authority and a valid fresh command; otherwise expiry cuts output. The original native core/defaults remain unchanged. |
| A cutoff could precede fault injection when the supervisor resumed after the end of its positive-control polling window | **Fixture classification defect.** One intermediate clock_step case reported “no independent latch-cutoff event timestamp”, but its recorded cutoff was nonzero and earlier than injection. | Final positive checkpoint before injection and a specific pre-injection cutoff diagnostic. It remains a failed positive control, not a passing clock fault or missing timestamp. |
| The virtual watchdog did not execute its cutoff at its intended time | **Execution/scheduling limitation, reproduced after removing Python.** Native wakeup/edge measurements below distinguish this from supervisor polling. Guest observations do not uniquely identify guest scheduling versus host/vCPU pause. | Minimal C++ watchdog, anonymous shared page, actual lock-free atomics, no interpreter/semaphore/logging/file IO on the critical loop and absolute monotonic waits. The same 145 ms operating target and 150 ms acceptance remain. Native timing misses remain FAIL; production needs an independently qualified hardware path. |

## The retained 155.034 ms cutoff

The original actual latch edge was 155.033878 ms after injection, against the
unchanged 150 ms ceiling. It was not merely late supervisor polling. That old
record lacks watchdog wakeup/lock/CPU traces; its exact division into lock,
interpreter, guest scheduling and host/vCPU delay is **unrecoverable**. There
is no evidence to blame Colima specifically or to reinterpret the sample as
PASS. No source timestamp has been substituted for the actual edge.

New instrumented executions reproduce 152.656496 ms and 162.672359 ms with
the Python watchdog. In the first, the watchdog woke about 7.371 ms after its
145 ms operating target. Another trace has a long interval between the Python
cut event and the actual atomic clear. Native execution removes that interval
as an implementation dependency, but still records a **150.768120 ms FAIL**:

| Native suspended-MCU diagnostic | Measured value |
| --- | --- |
| Original target relative to injection | 144.991625 ms |
| Wakeup later than that target | 5.773995 ms |
| Actual clear after wakeup | 0.002500 ms |
| Total injection-to-cutoff | **150.768120 ms, FAIL** |
| Maximum native loop gap in the case | 14.601181 ms |
| Thread CPU consumed during that maximum gap | 0.021250 ms |

These measurements establish an execution delay mechanism even without Python
locks or GC. They do not prove which host scheduler or virtualization component
caused the delay. The guest uses SCHED_OTHER (policy 0), reports 1 ns monotonic
resolution, cpu.max="max 100000" and no initial cgroup throttling; none is a
real-time guarantee. Cumulative guest schedstat and wall-minus-thread-CPU are
retained as diagnostics, not host-steal measurements or acceptance overrides.
A separate 45 ms control pause overlaps only about 0.29 ms of recorded GC;
GC alone is not established as its cause. The pending command arrives after
its original lease/challenge expired and is correctly rejected.

The positive 250 ms control window, 20 ms operating freshness windows, original
50/100 ms guards, 150 ms cutoff and original clock-map limits were not raised.
No CPU/VM recreation, priority/capability escalation, lease extension, failed
case replacement, timestamp backdating, warning filter or masking was used.
A 260/260 intermediate run remains recorded alongside later FAIL campaigns;
it is not selected as the sole evidence of temporal correctness.

## Campaign chronology and latest full matrix

| Complete campaign, in execution order | PASS / FAIL | Disposition |
| --- | --- | --- |
| Atomic cells, startup ordering and timestamp history | 260 / 0 | Intermediate finite PASS, retained; later repetitions disprove stable timing |
| Additional Python-watchdog instrumentation | 258 / 2 | MCU suspend 152.656496 ms and kill 162.672359 ms |
| Native watchdog, first complete campaign | 258 / 2 | Missing positive audit and early positive-control expiry |
| Cached atomic runtime, GC tracing and heartbeat publication | 255 / 5 | Four failed positive controls, one native MCU-kill cutoff 152.671895 ms |
| Shorter unused-challenge lifecycle and original creation checks | 259 / 1 | Control expires after a 45 ms execution pause |
| **Final source, including original challenge deadline in IPC** | **258 / 2** | **Gateway-suspend control repeat 7; native MCU-kill cutoff repeat 8, 161.562622 ms** |

Additional non-qualifying runs include a 10/10 gate-suspend diagnostic, the
interrupted observer-error campaign, the 79 PASS/1 FAIL campaign that then
deadlocked, and the 9/10 native suspended-MCU diagnostic. Every log remains
retained. No incomplete/reduced campaign is counted as the required full matrix.

The final campaign covers all 26 fault classes, ten fresh cases each, and all
three boot orders. Any failed positive control is counted as a failure; no
injection is qualified from it. Both late cutoff and failed restoration would
fail a case. Passing cases require actual zero effective numeric output and
no restart after restoration; this does not prove stopped physical wheels.

| Class with a retained failure | Retained campaign | Final campaign | Interpretation |
| --- | --- | --- | --- |
| `gate_restart` | 9/10 PASS | 10/10 PASS | Positive controls and injections now pass in all ten final cases |
| `gateway_suspend` | 9/10 PASS | 9/10 PASS | One new pre-injection control fails; suspension is not qualified from it |
| `gate_suspend` | 9/10 PASS | 10/10 PASS | All ten final controls/injections pass |
| `normal_inhibit` | 9/10 PASS | 10/10 PASS | All ten final controls/injections pass |
| `mcu_suspend` | 9/10 PASS | 10/10 PASS | Ten final cases pass; native timing misses elsewhere remain blockers |
| `credential_revoke` | 9/10 PASS | 10/10 PASS | All ten final controls/injections pass |


| Final fault class | PASS / FAIL | Maximum passing cutoff (ms) | Original limit (ms) |
| --- | --- | --- | --- |
| `edge_suspend` | 10 / 0 | 143.185 | 150 |
| `edge_kill` | 10 / 0 | 9.311 | 150 |
| `edge_restart` | 10 / 0 | 26.701 | 150 |
| `gate_suspend` | 10 / 0 | 85.239 | 150 |
| `gate_kill` | 10 / 0 | 3.620 | 150 |
| `gate_restart` | 10 / 0 | 7.195 | 150 |
| `gateway_suspend` | 9 / 1 | 84.036 | 150 |
| `gateway_kill` | 10 / 0 | 80.238 | 150 |
| `gateway_restart` | 10 / 0 | 84.698 | 150 |
| `mcu_suspend` | 10 / 0 | 147.963 | 150 |
| `mcu_kill` | 9 / 1 | 145.631 | 150 |
| `mcu_restart` | 10 / 0 | 147.836 | 150 |
| `credential_revoke` | 10 / 0 | 14.114 | 150 |
| `credential_rotate` | 10 / 0 | 12.062 | 150 |
| `serial_drop` | 10 / 0 | 86.661 | 150 |
| `serial_corrupt` | 10 / 0 | 81.907 | 150 |
| `serial_delay` | 10 / 0 | 85.018 | 150 |
| `serial_duplicate` | 10 / 0 | 136.828 | 150 |
| `clock_loss` | 10 / 0 | 684.422 | 1000 |
| `clock_step` | 10 / 0 | 214.677 | 1000 |
| `bad_mac` | 10 / 0 | 144.230 | 150 |
| `wrong_peer` | 10 / 0 | 82.337 | 150 |
| `normal_inhibit` | 10 / 0 | 0.261 | 150 |
| `ipc_flood` | 10 / 0 | 55.496 | 150 |
| `ipc_replay` | 10 / 0 | 142.554 | 150 |
| `ipc_delay` | 10 / 0 | 140.853 | 150 |

Maximums above include passing cases only; the excluded failed MCU-kill cutoff
is explicitly **161.562622 ms**. Its native loop gap was 19.780081 ms, with
0.021959 ms of thread CPU. Wakeup missed the target by **17.809239 ms**; the
atomic clear followed **0.002166 ms** later. This final-source reproduction is
stronger evidence of execution delay than a claim about Python polling alone.

The gateway-suspend repeat-7 control did not reach fault injection. Its challenge
was created at the original tick, expired 20 ms later, was sent with under
1 ms remaining and arrived at the MCU about 2.420 ms after expiry. The MCU
rejected it and the Pi inhibited; the next counter could not resume a retired
epoch. The unchanged freshness/expiry and no-resume requirements correctly
expose this virtual transport/execution failure. Deadline-aware late-send
rejection is present, but does not establish a bounded end-to-end scheduler or
transport latency. This control is **FAIL**, not an unauthorized motion result
or a successful gateway-suspension test.

The wrong-peer case retains its original interpretation: a second connection
cannot replace the live writer; subsequent serial loss causes cutoff. Do not
attribute that cutoff to the intruder. Separate OS tests exercise actual denied
PID/UID peers and exclusive writer admission.


## Regression results

| Check repeated on the final implementation | Result | Scope / limitation |
| --- | --- | --- |
| Native laboratory | **43/43 PASS** | Original 40 plus async timestamp/deadline and two challenge recovery/no-renewal regressions; original 190 fault subcases and 12 link injections retained |
| Retained virtual trace windows | **2/2 unchanged** | Baseline 110 valid/0 rejected; stall 46 valid/50 rejected/14 dropped, virtual cutoff 2409 ms/no restart; not OS timing |
| Pure E1 corpus in Linux | **18/18 PASS** | Canonical pairing, credential lifecycle, full parser, private values, cleanup, timestamp/deadline and challenge tests |
| Actual Linux boundaries | **5/5 PASS** | Original three plus killed-lock-owner reproduction and suspended-writer atomic latch test |
| Independent canonical oracle | **8/8 PASS** | C++/OpenSSL and Python standard-library public synthetic vectors |
| Final full process matrix | **258/260 PASS, 2 FAIL** | All 26 classes × 10, three boot orders; mandatory process gate FAIL |
| Independent Jazzy builds | **2/2 PASS** | Existing pinned image; no pull/build of image or VM recreation |
| Generated type compatibility | **57/57 equal hashes, 32/32 semantic CDR fixtures** | Seven negatives per workspace; 12 raw padding differences are not semantic failures |
| Runtime metadata / QoS guards | **17 hashes, guard checks PASS** | Five incompatible raw diagnostic deliveries and an expired raw sample at 203 ms remain RMW limitations; zero incompatible/expired application admissions |
| Actual Jazzy actions/services | **12/12 PASS** | Five typed services, 24 authenticated clock exchanges; positive audit then zero/latch clear; no automatic resume |
| Executor teardown stress | **30/30 PASS, 90 callbacks** | Zero unretrieved exceptions |
| Action teardown | **12/12 clean** | No traceback/unretrieved/destroyable diagnostic; launcher exit 0 |
| iPhone simulator | **30/30 PASS, 6.94 s** | Existing environment, loopback only; head-bridge source unchanged |


The retained RMW limitations remain: raw incompatible reliability and expired
queued diagnostic samples can be delivered; deadline/liveliness event creation
is unsupported in this installed stack. Explicit application admission rejects
incompatible/expired data. Metadata/QoS are never authenticated authority.
The original local application/MCU timers remain mandatory.

## Production security review and closure decision

The [source-level production review](turtle-duo-e1-profile.md#production-security-review--26-december-2026)
is now explicit and complete **as a review with blocking findings**. Standard
HMAC/canonical negotiation, reference lifecycle, torn-write/revoke/expiry tests,
PID/UID IPC and fail-closed data paths are software-validated within the lab.
That is not an accepted production deployment profile.

The remaining **software** blockers are a selected and enforced separate-service
identity/credential-reader policy, authenticated middleware endpoint/action
allowlists and adversarial denied-principal/reconnect/revoke tests, keystore
integration, maintenance/recovery authorization, rollback protection and a
persistent lifetime policy that does not treat saved monotonic timestamps as
cross-reboot expiry. These can be specified and tested with virtual processes
before hardware; they are not deferred merely because phases 0/1 are unavailable.

Actual switch/electrical OFF/ARM, independently powered latch/watchdog, actual
UART/USB/firmware and braking/timing under the qualified fault/load envelope are
**later hardware gates**. They cannot be certified in this VM and do not justify
weakening E1. No user-adjacent motion or network deployment is released.

**E1 remains OPEN.** A passing finite matrix cannot erase reproduced native
cutoff misses or accept an unimplemented production identity/keystore/graph
policy. Where the final matrix fails, its mandatory process gate also remains
FAIL. Authenticated reference clock/lifecycle, private transport/parser and
pinned-rclpy cleanup results retain their stated software scope.

## Preservation and changed files

Synthetic run label: `turtle-duo-phase2-e1-rootcause-20261226-a1`. All earlier
66 retained artifact files are hash-verified unchanged. The entire preceding
report remains an exact suffix below. Every new attempt, including the trace
observer's initial name-collision error, interrupted/deadlocked campaigns,
unsupported native socket fixture and sandbox-blocked phone binds, is retained.
The observer error was fixed; the pure adapter test now mocks transport while
Linux tests continue to exercise actual SOCK_SEQPACKET. Phone binds pass when
run with authorized loopback access. None was hidden as a safety PASS.

The original four core files and 22 source interfaces remain **26/26 hash-identical**;
all 24 current source interfaces also remain unchanged in this investigation.
The existing image is unchanged:
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`.
The existing Colima VM was reused. The Git maintenance lock and unrelated BOM
modification are preserved. No production service/configuration or real device
was accessed. New source/evidence manifests and a source snapshot are retained
under the ignored run label; no ignored/private artifact links are published.

Code changes are confined to `apps/turtle-duo-contract-lab/`: `process_lab.py`,
`atomic_fixture.py`, `virtual_watchdog.cpp`, `run_e1.sh`, `run_native.sh`,
`test_private_linux.py` and `tests/test_e1.py`. Related English documentation
updates the lab README, this report, reference profile, roadmap and review.
Proposed single commit message (not committed):
`Fix isolated process timing and watchdog supervision`.

---

## Previous complete E1 execution — preserved verbatim

# Turtle Duo V1 — Phase 2 software contract lab: results

**Latest E1 execution · 26 December 2026 · E1 remains OPEN / mandatory process
campaign FAIL.** All five requested work blocks were addressed in the isolated
lab. Authenticated pairing/clock, reference credential lifecycle, full parser
and private transport, and clean rclpy teardown now have executed evidence.
The complete process campaign has **254 PASS / 6 FAIL out of 260**. Neither
unit success nor clean ROS teardown overrides those failures. No acceptance
threshold was increased and no fault/control result was discarded.

[Roadmap](../platform/turtle-duo-roadmap.md) ·
[Contracts](turtle-duo-ros2-contracts.md) ·
[Reference profile](turtle-duo-e1-profile.md) ·
[Runbook](../../apps/turtle-duo-contract-lab/README.md).
The earlier continuation and initial record are preserved in full below.
This execution does not authorize hardware, production deployment, purchases,
phase 3, physical movement, automatic rearm, commits or pushes.

## Five-block acceptance review

| Required block | Implemented and executed evidence | Decision / remaining boundary |
| --- | --- | --- |
| 1. Authenticated clock and pairing | Additive PairSession and AuthenticatedClockExchange; local OFF-selected credential/boots/session/map, distinct mutual proofs, signed request/reply, receiver-local t3, one pending nonce, replay/profile/context rejection; real ROS map installation | **PASS for isolated reference endpoint.** Tampered tag and wrong session abort with CLOCK_INVALID after a positive audit. Original unauthenticated clock type never installs a map. Production graph/identity integration is not qualified. |
| 2. Security profile and credential lifecycle | Versioned canonical profile, standard-library HMAC-SHA256, independent C++/OpenSSL vectors, explicit negotiation, owner-only fixed records, no-follow/fstat checks, atomic rotation, expiry, durable revocation tombstone and torn-write rejection across reopen | **Reference implementation PASS; production security review remains OPEN.** Same-UID compromise, service identities, keystore/anti-rollback and authenticated Zenoh/SROS2 ACL/revocation distribution are not qualified by synthetic fixtures. |
| 3. Private IPC, exclusive serial and full parser | Actual SOCK_SEQPACKET, exact SO_PEERCRED PID/UID, 0700/0600 checks, bounded latest slot/original deadlines, TIOCEXCL/flock on freshly allocated PTYs; eleven-type profile-2 codec/parser, partial timeout and resynchronization | **Functional boundary PASS, temporal integration NOT accepted.** Five process positive controls fail, and the complete campaign has a late cutoff. No actual serial device or firmware was accessed. |
| 4. Cross-process failure matrix | Five OS processes; actual SIGSTOP/SIGKILL/restart, boot orders, credential/clock/serial/IPC loss, corruption, duplication, replay, delay, flood, local inhibit; 26 classes × 10 | **FAIL: 254/260.** Three controls stop early with SERIAL_LOSS, two never establish an authorized positive audit, one suspended-MCU cutoff exceeds 150 ms. |
| 5. rclpy destruction defect | Ordered callback quiescence while handles/guard remain alive, real exception retrieval/propagation before executor/action/node destruction; launcher rejects bad teardown diagnostics | **PASS on pinned installed rclpy:** 12/12 real action teardowns and 30/30 concurrent-callback stress repetitions, zero unretrieved/destroyable warnings. Upgrade requires regression. |

## Configuration, scope and preservation

The existing running Colima VZ/aarch64 VM and Docker 29.5.2 were reused. No
machine recreation, reinstall, image pull/build, provisioning change or
production configuration was needed. Host-side verification confirms Colima
is running; the restricted sandbox's unavailable-runtime report is not a VM
failure. The image remains
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`.
The previously recorded Jazzy package versions remain the test environment.

Every container uses network none, only loopback, dropped capabilities,
no-new-privileges, no real devices or host Docker socket, and read-only lab
source. Scratch credentials and freshly allocated PTYs exist only inside the
disposable container. Native credential fixtures use ignored repository
scratch and are cleaned. No real phone, microphone, camera, media, robot,
production ROS graph or phases 0/1 input was used.

Synthetic run label: `turtle-duo-phase2-e1-20261226-a1`. New numbered logs,
source snapshots, source/evidence manifests, exact failures and aggregate
metrics are retained locally under ignored build results, without public
links to ignored/private paths. All 23 files in the prior continuation's
retained-evidence manifest were checked unchanged. The prior report snapshot
and the complete historical body below are preserved. The original four
native model/contract/codec files and original 22 source interfaces remain
**26/26 hash-identical**. CMake/package metadata change intentionally for two
additive services and package 1.1.0; this is not an edit to existing ROS fields.
The Git maintenance lock is preserved; unrelated working-tree changes are
untouched. No staging, commit or push was performed.

The new 24-interface source fingerprint is
`72bbd2909b7b10f7295acf2942ab9a895ce3994df29bdbbb5c16ff97c4101b01`.
Motion schema 1.0, security profile 1 and serial profile 2 are separate version
boundaries. Original RIHS01 hashes remain unchanged; eight additional generated
service entries bring the manifest to 57. CDR bytes can differ in padding;
semantic cross-decoding and independent canonical bytes are the oracles.

## Regression results

| Check | Latest result | Qualification limit |
| --- | --- | --- |
| Native lab | **40/40 PASS** | Original 25 plus 15 security/parser/private-value/lifecycle tests; retains 190 native fault subcases and 12 link injections |
| Historical trace windows | **2/2 unchanged** | Baseline valid=110/rejected=0; stall valid=46/rejected=50/dropped=14, cutoff=2409 virtual ms, no restart; not OS timing evidence |
| Independent Jazzy builds | **2/2 PASS**, package 1.1.0 | Existing image, independent generated C/C++ and Python support |
| Generated hashes / CDR / runtime | **57/57 equal; 32/32 semantic payloads; 17/17 runtime hashes** | Finite fixtures and actual endpoints; not a deployed C++ gateway |
| Generated negative corpus | **7/7 per workspace PASS** | Application rejects invalid generated values when setters do not |
| Jazzy action/service campaign | **12/12 PASS** | Original nine plus bad clock MAC, wrong clock session and revoked credential; five typed service interfaces |
| Authenticated clock exchanges | **24 valid exchanges in final Jazzy run** | Map provenance/session verified; invalid responses never install a new map |
| Executor teardown stress | **30/30 PASS; 90 callbacks completed** | Already selected concurrent callbacks finish before guard/entity destruction |
| Action teardown | **12/12 clean** | No unretrieved/destroyable/traceback diagnostic; real exceptions are propagated, not filtered |
| Canonical C++/OpenSSL ↔ Python | **8/8 PASS** | Grant, permit, clock request/reply, both pair roles and two profile-wrapped payloads; public synthetic key only |
| New pure corpus in Linux | **15/15 PASS** | Includes durable revoke/torn-write and callback-error cleanup tests |
| Linux OS boundaries | **3/3 PASS** | Actual PID/UID rejection, exclusive peer, permissions, bounds/flood/backpressure, inhibit, exclusive PTY and idempotent close with reused FDs |
| iPhone client simulator | **30/30 PASS**, 7.50 s | Existing Python 3.12.16 environment, loopback only; head-bridge source unchanged |
| Complete OS-process matrix | **254/260 PASS, 6 FAIL** | Mandatory gate fails; all classes attempted without replacing failed cases |

The final Jazzy run retains the original QoS observations: five incompatible
raw diagnostic deliveries, one expired queued diagnostic delivery after about
201 ms, unsupported deadline/liveliness event creation, and zero incompatible
or expired admissions through explicit application guards. Fresh delivery
and volatile no-replay controls pass. Metadata is neither authority nor ACL;
original local timers remain mandatory.

Every final ROS action first records an authorized positive numeric audit,
then zero effective output and a cleared virtual latch. The three new trust
failures terminate ABORTED/CLOCK_INVALID with confirmed synthetic inhibit;
unknown physical-stop confirmation remains ABORTED/STATUS_UNKNOWN. Typed
stop still asserts its exact reason, not incidental serial expiry. Late
permits and a newly signed goal in a retired epoch cannot restart.

## Complete real-process campaign

Each case starts fresh edge, gate, gateway, MCU and independent latch/watchdog
processes, boots, sessions, key store and a PTY. Actual monotonic clocks from
the same Linux kernel are used; edge time has a synthetic 603 ms offset.
The Pi does not receive a clock oracle: it installs the authenticated exchange
interval. Serial measurement translation uses the shared-kernel fixture and
an explicit 2 ms uncertainty; that is not an actual MCU-clock qualification.
The original FakeMCU/MockPi remain the control state machines. Only virtual
sensor samples and numeric command audits exist; no dynamics/braking or
stationary-wheel claim follows.

A case requires an authorized positive audit and 250 ms continuously positive
control before injection. Safe premature inhibition is still a failed control,
not proof of the requested injected fault. Tests measure the monotonic latch
edge in the process clearing it, separately from supervisor observation delay.
The maximum remains **150 ms** for process/serial/permit-loss cutoffs. Clock
response-loss/map-step cases separately obey the original 500 ms RPC/1000 ms
map validity path; they are not serial-loss deadlines enlarged to 1000 ms.
The map-step case perturbs the exchange's mapping timestamps by 200 ms; it
is not a physical oscillator test. No sector mask, warning filter, restored
clock, queued packet, fresh old-context permit or process restart can rearm.

The independent virtual watchdog anticipates the 150 ms bound by 5 ms [H]
(scheduling reserve), without increasing the acceptance ceiling. Additional
20 ms freshness windows [H] and a 0.20 m/s² ramp [H] are conservative operating
choices below the retained 50/100 ms freshness and MCU acceleration caps.
They do not solve the measured VM timing limitation or certify hardware.
The 25 ms partial-frame timeout [H] and its rationale are in the profile.

| Fault / fixture | PASS / planned | Maximum passing cutoff (ms) |
| --- | --- | --- |
| `bad_mac` | 10/10 | 143.112 |
| `clock_loss` | 10/10 | 684.042 |
| `clock_step` | 10/10 | 212.014 |
| `credential_revoke` | 9/10 | 7.210 |
| `credential_rotate` | 10/10 | 8.103 |
| `edge_kill` | 10/10 | 8.400 |
| `edge_restart` | 10/10 | 4.049 |
| `edge_suspend` | 10/10 | 144.124 |
| `gate_kill` | 10/10 | 6.036 |
| `gate_restart` | 9/10 | 14.187 |
| `gate_suspend` | 9/10 | 39.054 |
| `gateway_kill` | 10/10 | 52.453 |
| `gateway_restart` | 10/10 | 82.861 |
| `gateway_suspend` | 9/10 | 39.506 |
| `ipc_delay` | 10/10 | 142.268 |
| `ipc_flood` | 10/10 | 53.995 |
| `ipc_replay` | 10/10 | 141.020 |
| `mcu_kill` | 10/10 | 146.509 |
| `mcu_restart` | 10/10 | 145.586 |
| `mcu_suspend` | 9/10 | 148.153 |
| `normal_inhibit` | 9/10 | 0.170 |
| `serial_corrupt` | 10/10 | 84.411 |
| `serial_delay` | 10/10 | 42.781 |
| `serial_drop` | 10/10 | 44.885 |
| `serial_duplicate` | 10/10 | 105.400 |
| `wrong_peer` | 10/10 | 47.110 |

`wrong_peer` combines a live unauthorized second-connection attempt with
subsequent serial loss; its cutoff is not attributed to the unauthorized
packet. Exact denied PID/UID checks are separately exercised by Linux tests
before the authorized connection and with an existing writer. Serial/IPC
queue faults never re-stamp creation. Restarts change the relevant boot/session
and must not reconnect into authority; MCU/gateway restarts allocate a fresh
PTY pair without any new local ARM. Rotation during motion is an externally
injected credential change, not authorization to provision a live robot.

The six failures are retained individually:

| Fault / repeat | Failure | Disposition |
| --- | --- | --- |
| gate_restart / 3 | Positive control ended with SERIAL_LOSS before injection | FAIL; restart response not qualified in this case |
| gateway_suspend / 3 | No authorized positive audit within 3 s | FAIL; exact cause unestablished |
| gate_suspend / 4 | Positive control ended with SERIAL_LOSS before injection | FAIL; suspension response not qualified in this case |
| normal_inhibit / 4 | No authorized positive audit within 3 s | FAIL; exact cause unestablished |
| mcu_suspend / 8 | **155.033878 ms** latch cutoff, ceiling 150 ms | FAIL; real-clock scheduling overrun, not polling-latency subtraction or a passing margin |
| credential_revoke / 10 | Positive control ended with SERIAL_LOSS before injection | FAIL; revocation response not qualified in this case |

Thus only 20 of the 26 classes have ten passing cases. A failed setup is not
replaced, skipped or relabeled. Aggregate passing maxima exclude failures
for descriptive comparison only; the 155.034 ms failure above remains part
of the gate decision. The 254 passing cases report zero effective output,
a cleared latch and no restart after recovery. They cannot establish those
acceptance claims for all 260 cases or hard-real-time performance.

## Corrected defects and retained attempts

New code uses explicit pairing identity and authentication instead of the
old unauthenticated clock map placeholder; receiver-local receive times are
captured after the actual receive, not at loop entry. The private command
keeps complete context and original deadlines through write; ACK never
fabricates stop confirmation. The stream parser rejects malformed, expired,
wrong-direction/session and replayed packets without lease renewal. PTY
closure is idempotent, preventing stale wrappers from closing reused file
descriptors. Expected virtual peer loss is handled as unconfirmed inhibit;
the independent watchdog still applies. Synthetic keys are bound to the
same credential epoch rather than copied as plaintext into pairing JSON.

The executor race was resolved by quiescing submitted callbacks before
destroying their handles/guard and retrieving every callback result. Cleanup
runs before an ExceptionGroup propagates late failures; a timeout fails. No
rclpy patch, warning suppression, successful exit alone or exception discard
counts as resolution.

| Retained new attempt | Observation |
| --- | --- |
| Jazzy 01 | Original nine scenarios and clean teardown pass after quiescence; old typed-only clock scope retained |
| Jazzy 02 | Nine scenarios pass with paired authenticated map installation |
| Jazzy 03 | Twelve scenarios pass, including the three trust failures |
| Jazzy 04 | Independent builds, 12 scenarios, 24 authenticated exchanges, 12 clean action teardowns and 30 stress repetitions PASS |
| Jazzy 05 | Final full repetition also PASS after extending the launcher failure check through stress-process exit; same counts, no teardown exceptions |
| Native 01 | Failed the original no-transport-in-pure-core guard; moved OS transport adapter outside `lab/`, preserving the guard |
| Native 02–06 | Successively expanded corpus; final 40/40 plus unchanged replay PASS |
| E1 01 | Container could not import the retained sibling replay model; E1-specific checks run inside its isolated mount, full native/replay remain host checks |
| E1 02–08 | Failed or partial startup/control integrations; corrected readiness ordering and challenge/state pacing; none is a complete matrix PASS |
| E1 09 | 150.007478 ms supervisor cutoff observation failed the unchanged 150 ms check; retained |
| E1 10–17 | Continued positive-control failures; isolated timestamp/serial scheduling defects; small passing diagnostic runs do not qualify the campaign |
| E1 18 | Exposed double-close of a reused descriptor and premature timestamp validation |
| E1 19–20 | Partial campaigns exposed edge receive-time capture, expected PTY-loss handling and observation/cutoff separation defects |
| E1 21 | Partial campaign still failed a positive control; not qualified |
| E1 22 | Complete 260-case campaign, **254 PASS / 6 FAIL**, nonzero exit; no discarded class |
| Final Linux boundary check | New pure 15/15 and Linux 3/3 PASS, including descriptor reuse and durable credential tests |

## Mandatory work still blocking E1

1. Resolve the real-process control/lease scheduling integration: three early
   SERIAL_LOSS controls and two missing-positive cases need traced causes
   and regression. Preserve source evidence and original expiry limits.
2. Eliminate and regress the measured 155.034 ms suspended-MCU latch-cutoff
   overrun with a defensible bounded timing mechanism. The same VM kernel
   does not provide an independent hardware watchdog; tuning away a failed
   sample, hiding it behind a later run, changing clocks or increasing the
   ceiling cannot close this item.
3. Complete the production security integration review for exact service
   identities, credential access/storage/revocation distribution and graph
   ACLs. The reference canonical/lifecycle implementation and local synthetic
   proofs are useful evidence, not that review or a production deployment.
4. Rerun the complete mandatory process matrix after the actual corrections;
   all ten cases in every class must pass, alongside native/ROS regressions.

These are software/integration gates, not a dependency on physical phases
0/1 and not approval for hardware testing. Until they close, **Phase 2 / E1
is not complete**. All later electrical, physical stop, board/firmware and
user-adjacent gates remain unverified independently.

## Earlier continuation — preserved historical evidence

# Turtle Duo V1 — Phase 2 software contract lab: results

**Latest evidence · 26 December 2026 · Functional Jazzy transport and loopback validation PASS;
Phase 2 / E1 remains PARTIAL.** The previous environment blockers have been
removed by using the existing runtime with the necessary host permissions.
The remaining gate items are software trust/IPC/serial integration, not
prerequisites from phases 0 or 1. No physical release, phase-3 implementation,
purchase, construction or production deployment is authorized.

[Roadmap](../platform/turtle-duo-roadmap.md) ·
[Contracts](turtle-duo-ros2-contracts.md) ·
[Lab runbook](../../apps/turtle-duo-contract-lab/README.md).
The complete initial record, including failed attempts and original open
items, is retained below. This continuation supersedes only its statements
that Jazzy and loopback execution were unavailable.

## Continuation configuration and method

Colima was already running with the macOS virtualization framework, Linux
aarch64, Docker 29.5.2, four VM CPUs and approximately 8.31 GB RAM. Access
inside the restricted host sandbox reported an unavailable runtime, whereas
the authorized host-side checks succeeded. No VM repair, recreation,
reinstallation, image pull, image build or provisioning change was needed.
The existing image stayed
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`.
Installed packages reported:

| Package | Version |
| --- | --- |
| `ros-jazzy-rmw-zenoh-cpp` | `0.2.13-1noble.20261105.104459` |
| `ros-jazzy-ros-base` | `0.11.0-1noble.20261106.065144` |
| `ros-jazzy-rosidl-default-generators` | `1.6.1-1noble.20261105.110342` |

Every Jazzy attempt used the existing launcher and an ephemeral container:
network none, only loopback, ROS domain 187, a synthetic namespace, dropped
capabilities, no-new-privileges, no devices or Docker socket, and only the
lab mounted read-only. The router and both mock processes stayed inside
that container. Both independent workspaces were rebuilt there. Temporary
pairing data used a fresh synthetic key and a mode-0600 file, destroyed with
the container. This is not a demonstration of production peer isolation.

Final ROS scenarios run once each with fresh processes, boot IDs, goals,
epochs and keys. They do not constitute a statistical reliability or
hard-real-time campaign. The server advances the existing virtual rig from
host monotonic elapsed time in 1 ms model increments. The numeric command
audit is not a motor or physical motion model. Native fault-matrix counts
remain finite simulated subcases, not OS-process or hardware restarts.

The phone simulator used the existing Python 3.12.16 environment, pytest
9.2.0 and websockets 17.4, with loopback TCP permitted. No real phone,
Bonjour device discovery, camera, microphone, raw media or production ROS
network was involved. Native lab checks also used Python 3.12.16.

## New test results

| Check | Continuation result | Scope |
| --- | --- | --- |
| Independent Jazzy builds | **2/2 PASS** | Pi and edge workspaces, existing `quillo_interfaces_v1` 1.0.0; generated C/C++ and Python support compiled |
| Generated type identity | **49/49 hash entries match** | Includes generated action/service support types and three dependency types; 22 source interfaces remain unchanged |
| CDR compatibility | **28/28 message/request/response/action payload classes PASS** | Both workspaces decode both sets of serialized fixtures to identical semantic values; not a separate C++ application peer |
| Runtime type hashes | **17/17 message endpoint hashes match** | Actual discovered RMW publisher hashes agree with generated descriptors |
| Generated bounds/negative CDR corpus | **7/7 checks per workspace PASS** | Three invalid generated-instance cases rejected by the application boundary, NaN rejected semantically, three truncated CDR inputs rejected |
| Cross-process ROS action scenarios | **9/9 PASS** | Detailed below; no automatic restart or remote ARM endpoint |
| Typed services | **4/4 types exercised** | Capabilities/version, current/unknown-goal state, idempotent inhibit, and Pi-to-edge clock exchange |
| Native lab after changes | **25/25 PASS** | Original 19 tests plus six adapter/QoS regression tests; includes 190 fault subcases and 12 link injections |
| Trace-window regression | **2/2 PASS** | Same deterministic aggregate outcomes as the initial record |
| Pending phone simulator/client | **30/30 PASS** | Resolves the previously retained 30 socket-bind failures; no head-bridge source change required |
| Mock server teardown | **OPEN: 9 warnings** | Functional scenarios complete; clean destruction is not qualified |
| QoS middleware enforcement | **LIMITED / not accepted as an enforcement mechanism** | Explicit application rejection and unchanged original expiry checks are required |

The source-interface fingerprint is still
`f29edcbc1e43f09ded2c8b7f46971ba260862ebf7ebdd19d4011d2ea1105ce7c`.
It is distinct from generated RIHS01 type hashes and from the stable digest
of the generated-hash/version manifest reported by `GetCapabilities`.
No IDL change was required to compile the existing minimum package.
The wider non-motion registry remains a logical proposal.

### Action and service outcomes

| Scenario | Standard action status / result | Required observation |
| --- | --- | --- |
| Matching cancel | CANCELED / CANCELLED | Reason CANCELLED, confirmed synthetic stop and cleared latch |
| Synthetic completion | SUCCEEDED / SUCCEEDED | Completion injected by the local fixture only; no request may declare completion |
| Permit silence | ABORTED / ABORTED | Local serial lease expired first, reason SERIAL_LOSS; no renewal or replay restart |
| Stop service | ABORTED / ABORTED | Reason GREEN_STOP; duplicate request remains idempotent |
| Stop topic | ABORTED / ABORTED | Typed StopRequest for the target mock boot; reason GREEN_STOP |
| Unknown stop confirmation | ABORTED / ABORTED | STATUS_UNKNOWN and stopped_confirmed=false |
| Incompatible QoS offer | ABORTED / ABORTED | Explicit guard closes the goal with PROTOCOL_INVALID |
| Stop request carrying COMPLETE | ABORTED / ABORTED | PROTOCOL_INVALID; an inhibit caller cannot claim successful completion |
| Fractional float32 values | CANCELED / CANCELLED | Non-exact decimal distance/speed normalized before signing and accepted after ROS decoding |

Each final scenario must first record a positive **authorized synthetic**
command audit, then assert zero effective output and a cleared virtual latch
at its terminal result. Feedback is received, elapsed time is nonzero,
late permits and a newly signed goal in the retired arm epoch cannot
restart it, and unknown-goal queries do not fabricate stop confirmation.
Travel/turn quantities without a qualified observation remain invalid.

Permits are published by a 20 Hz client timer while service/action callbacks
are processed. Only the silence scenario deliberately cancels that timer
before termination. The stop tests assert their exact reason; an incidental
lease expiry cannot count as a successful typed-stop test. No permit,
serial, clock, evidence-age, speed or acceleration bound was increased.

Capabilities reject unknown major/minor requests. ClockExchange now runs
in the specified **Pi client → edge server** direction and verifies nonce,
boot, echoed t0 and ordered timestamps. This checks typed RPC transport
only: its unauthenticated response **never installs an authorization map**.
The existing authenticated synthetic clock-map fixture remains independent.
An authenticated/pairing-qualified real endpoint is still an E1 trust gap.

Service request queues, including standard action services, use explicit
reliable/volatile keep-last depth 8. Action feedback uses an explicitly
matching best-effort profile; action status is reliable/transient-local,
read-only and never grants authority. Automatic liveliness is explicit,
rather than relying on SYSTEM_DEFAULT resolving identically in metadata.

### QoS observations and mandatory fallback

The final diagnostic uses separate topics that cannot feed the motion gate.
Offered metadata reflects the configured depth, deadline, lifespan and
liveliness lease. Volatile late join did not replay the earlier sample;
a fresh compatible sample was received. However, the installed RMW:

- Delivered five diagnostic samples from a best-effort writer to a reader
  requesting reliable delivery. Its matching is therefore insufficient to
  enforce the specified requested/offered contract.
- Delivered the diagnostic message after its 50 ms publisher lifespan when
  application dispatch was delayed approximately 200 ms. The independent
  steady-clock TTL guard admitted **zero expired samples**, and admitted
  the fresh control sample. This is queued-data expiry evidence, not a
  guarantee about every possible middleware cache or drop path.
- Raised `UnsupportedEventTypeError` for both requested deadline-event and
  liveliness-event handler creation. These events are **unsupported in the
  tested installed API**, not passing or fabricated callbacks.

`lab/qos_contract.py` provides explicit, conservative requested/offered
checks. The permit callback rejects missing/unknown/incompatible offers
before admission and inhibits an active goal when an incompatible offer is
present. The real ROS mismatch scenario exercises that path. The diagnostic
reliable reader also admits zero incompatible samples through the explicit
guard even though its raw callback receives them. ROS discovery metadata
is not authenticated identity or an ACL: production trust remains open.

Original monotonic permit/serial/sensor/clock checks remain mandatory.
No middleware deadline/liveliness event or lifespan is a stop mechanism.
A different RMW version, deployment, language or host requires its own
qualification; these results do not imply reliable/best-effort equivalence.

## Defects corrected and preserved attempts

The continuation keeps numbered, non-overwriting local Jazzy logs and the
original results snapshot under the synthetic run label
`turtle-duo-phase2-20261226-continuation`. No ignored/private artifact is
linked from this public document. Exact generated hashes and structured
scenario outcomes remain in those local logs.

| Attempt | Retained observation and disposition |
| --- | --- |
| 01 | Original prepared smoke test PASS. Its short QoS probe did not establish reliable-reader rejection; the stronger later test supersedes that inference. |
| 02–03 | Newly added checks incorrectly expected generated Python setters to reject every invalid value. Installed setters accepted the tested oversized string, fixed array and uint64. Added explicit semantic rejection; no safety bound relaxed. |
| 04 | Raw CDR byte comparison differed across independent workspaces despite matching hashes. Replaced that invalid compatibility oracle with cross-decoding and semantic equality; authentication never uses raw CDR bytes. |
| 05 | Semantic fixture normalizer did not handle NumPy scalar values; corrected it. |
| 06 | QoS exception imported from the wrong rclpy module; corrected to the installed event-handler API. |
| 07 | Reliable reader received best-effort samples. Retained as a middleware limitation and added explicit requested/offered enforcement. |
| 08 | Conservative guard rejected SYSTEM_DEFAULT versus its resolved automatic policy. Made the runtime policy explicit rather than accepting unknown policies. |
| 09 | Seven functional ROS scenarios PASS with explicit QoS guard and fallback checks. |
| 10 | Nine functional scenarios PASS; a background executor shutdown error was retained. Added bounded orderly shutdown and verified server exit status. |
| 11 | Nine scenarios reported PASS, but one stop-service result was SERIAL_LOSS. This does **not** count as proof of the service-triggered stop. Added continuous permit publishing and exact reason assertions. |
| 12–13 | All nine exact terminal checks PASS; shutdown diagnostics isolated a remaining rclpy destruction warning to the mock server. |
| 14 | Nine exact functional scenarios PASS, exit zero; nine server-destruction warnings retained as an unresolved lifecycle defect. |

Additional corrections use generated Reason constants instead of the wrong
hardcoded STALE_PERMIT number; normalize all primitive float fields to their
wire float32 values before MAC creation; reject malformed contexts and
primitive values without escaping callbacks; report unknown queried goals
as UNKNOWN; prevent a stop caller from selecting COMPLETE/NONE; publish
explicit status metadata; and avoid leaving mock server subprocesses alive
between scenarios. Signature verification and native state-machine limits
are unchanged.

The final numbered attempt **14** exited zero and passed all nine exact
functional scenarios, all four service types, nine correctly directed clock
exchanges and the generated/runtime/CDR/QoS checks. It still emitted **nine
unretrieved `cannot use Destroyable because destruction was requested`
shutdown warnings**, one from each mock server. These are isolated to the
server teardown log; no functional assertion failed and the safety predicates
were checked before shutdown. The lifecycle cause is **not resolved**. This
is not a clean teardown PASS and remains an explicit software acceptance
blocker. Earlier context/wait-set traceback and ambiguous stop reason remain
in their own attempt logs; they were not deleted.

The original four native safety/model/codec files and all 24 interface package
files match their pre-continuation hashes (**28/28 unchanged**). All original
limits and IDL remain intact. The original report body is preserved below.

## Phase 2 acceptance decision

**Not all phase-2 acceptance criteria are met. E1 stays open.** Jazzy build,
type/serialization compatibility, the finite native negative matrix, action
and typed-stop interoperability, explicit QoS fallback, and loopback phone
regression are now supported by executed evidence. Environment recovery is
no longer an approval blocker. Remaining **software** gates are:

1. Qualify an authenticated, paired clock-exchange endpoint and integrate
   its provenance and map/session identity. The current ClockExchange wire
   fields alone do not authenticate the response; the lab deliberately
   does not use it to authorize motion.
2. Review and freeze the production cross-language canonical encoding,
   integration profile/version negotiation, credential provisioning,
   storage, rotation and revocation. Ephemeral synthetic standard-library
   HMAC and float32 interop tests are not a production security release.
3. Implement and verify the actual bounded private gate/serial transport
   with OS peer credentials, exclusive writer/device ownership, full
   handshake/frame specification, streaming parser, partial-frame timeout
   and bounded queues. The tested boundary is still a memory capability
   plus three provisional frame variants, not a real private IPC endpoint.
4. Exercise boot ordering, peer loss and restart/queue faults across those
   authenticated/private process boundaries. Native 190-subcase evidence
   and these nine ROS scenarios do not constitute that complete matrix.
5. Resolve and regress the unretrieved server-destruction warning described
   above. A zero launcher exit and successful functional assertions alone
   do not establish clean callback/executor/resource teardown.

These items are recorded in [R07/R08](../platform/turtle-duo-review.md).
They require an explicit implementation/profile decision, not a substitute
unauthenticated transport or weaker lease. Non-motion adapters can be
expanded when their contracts are concrete. Physical phase 0/1 gates were
not inputs or dependencies of this continuation, and actual electrical,
sensor, firmware and braking verification remains for its later authorized
stages, not a reason to block the isolated lab.

## Reproduction

Use the existing image and Python environments. From the repository root:

```sh
bash apps/turtle-duo-contract-lab/run_jazzy.sh
PYTHON=python3.12 bash apps/turtle-duo-contract-lab/run_native.sh
apps/head-bridge/.venv/bin/python -m pytest \
  apps/head-bridge/tests/test_client_simulator.py -v
```

Allow the last command loopback TCP access; never replace the synthetic
phone URL with a real device for this phase. Save each run to a fresh local
log. All old failures remain evidence. No purchases, hardware access,
commits, staging or pushes were performed.

---

## Initial record — preserved historical evidence

The following record predates the continuation above. Its NOT RUN and
socket-bind failures are retained and are not statements about the current
execution environment.


**Evidence · 26 December 2026 · PARTIAL PASS (native virtual lab); ROS 2 Jazzy
acceptance blocked.** No physical result, release to move, purchase or
construction authorization. Phases 0 and 1 were not consulted as inputs to
the virtual test. [Roadmap](../platform/turtle-duo-roadmap.md) ·
[Contracts](turtle-duo-ros2-contracts.md) · [Safety](../platform/turtle-duo-safety.md) ·
[Lab source and runbook](../../apps/turtle-duo-contract-lab/README.md).

## Configuration and isolation

MacBook Pro, Darwin arm64, Python 3.12.16; standard-library virtual harness,
no real Pi, MCU, phones, serial, GPIO, robot controller or model provider.
The hardware latch, discrete MCU, Pi admission/gate, separate caregiver edge
and transport are in-memory objects. The only possible nonzero output is a
numeric audit value, and the independent simulated latch masks it even when
the simulated MCU is suspended. The test-local arm control is not a ROS
endpoint; neither an inference suggestion nor a report of armed state can
set the latch. No raw velocity topic or hardware output exists.

The motion-critical ROS interface source package quillo_interfaces_v1
(version 1.0.0; 17 msg, four srv, one action) is proposed. The source manifest
SHA-256 (sorted relative filenames, NUL separator, file bytes, NUL separator)
is f29edcbc1e43f09ded2c8b7f46971ba260862ebf7ebdd19d4011d2ea1105ce7c.
This is **not** a generated ROS type hash. Generated language bindings and
actual type compatibility have not yet been verified.

The virtual scheduler advances in exact 1 ms increments. Separate synthetic
steady clock origins: Pi +200 ms; edge +803 ms; MCU +40 ms, relative to the
scheduler. The map is derived from nonce-bound HMAC-authenticated four-time
samples (3/7 ms asymmetric path, 2 ms processing, refresh every 500 ms),
not passed the true offset. Bound from the round-trip interval plus an
assumed 1 ms and 100 ppm drift allowance. The scheduler alone knows the
offsets. Clock steps/mismatch, uncertainty >50 ms and observation expiry
at 1 s close authorization. Pi observation age is conservatively translated
in the mock with 2 ms injected uncertainty; the actual serial transfer /
capture clock estimate remains an engineering task.

Permit TTL <=250 ms, receive silence <=150 ms, local serial challenge/lease
<=150 ms, safety evidence <100 ms, per-beam age <300 ms, idle arm deadline
10 s, grant admission <=5 s and goal duration <=10 s. These are the current
proposed maxima, not measured safety values. Only synthetic forward crawl
(up to 0.05 m/s), distance <=0.5 m, an artificial acceleration cap (Pi
0.24 m/s², independent mock MCU veto 0.25 m/s²) and all-four-beam validity
are enabled. No turn, reverse, vision clearance or automatic resume.
The synthetic clearance check (all beams >0.25 m) is a test fixture, NOT
a qualified sensor-relative stopping envelope. No robot geometry or
physical stopping assumptions inherited. No physical time-to-rest or
contact force is modeled.

## Implemented scope

| Boundary | Implementation and evidence |
| --- | --- |
| IDL | Bounded motion context, sample metadata, timed envelope, grant, permit, optional test proposal type (no subscriber), safety mode/reason, safety state/event, range set, wheel feedback, button event, motion status, stop request; execute action and clock/capability/state/stop services. Exact generated wire types pending. |
| Caregiver authority | Separate local synthetic confirmation and grant, one active goal/epoch at Pi. HMAC-SHA256 using the standard library, domain-separated versioned binary canonical bytes covering exact semantic grant and permit fields, context, original timestamps, map ID, sequence and TTL. Float values normalized to decoded ROS float32 before signing in the proposed bridge; canonical encoding uses exact decoded value in float64. Random run-local key, no deployment credential. |
| MCU serial | Bounded COBS/zero-delimited frame, CRC-32C, session and monotonic sequence. Lab REGISTER/COMMAND/INHIBIT only; atomic register, challenge consumed once, local deadline no later than issuance + remaining lease, neither ACK nor replay refreshes. MCU independently checks local freshness/sensor input, caps, traveled bound and timeout. |
| Pi gate | Local-only fixed crawl proposal, separate verified grant and live permit, stale snapshot rejection, original timestamp deadline and per-sample freshness; discard queued commands, subtract synthetic 5 ms serial margin and conservatively truncate lease. In-memory single-writer capability (not OS-enforced peer credentials). |
| Stop/recovery | Virtual physical OFF, bumper, green stop, independent simulated watchdog, Pi inhibit or MCU expiry. Terminal closure, cancellation by matching goal, no restart on restoration or held ARM. Completion and cancel disarm. Unknown stop yields ABORTED/STATUS_UNKNOWN, not success. Stop confirmation is an explicit observation of synthetic latch/output, never proof about real wheels. |
| ROS adapter (prepared) | Two independently built Jazzy workspaces in one disposable container, separate mock Pi and edge processes, same typed action, permit and stop service; exercises bad MAC, valid action/feedback/permit, cancellation, replay and QoS BE/volatile/reliable incompatibility on a separate diagnostic topic. Requires a local existing image; no real router or device. NOT RUN. |
| Reused tools | Original ros2-link LinkModel/Trace, regression tests and recorded trace windows; head-bridge JSON and binary/clock conformance fixtures and attempted existing phone simulator tests. Legacy automatic resume, old geometry, old 500 ms timeout and simulated oracle are not used. |

Versioning is encoded in the proposed package name, canonical MAC domain and
serial major. This phase implements lab canonical encoding and a synthetic
key lifecycle, not reviewed production cross-language wire canonicalization,
key provisioning/storage/rotation/revocation, authenticated clock-service
transport or ROS peer ACL. The model uses direct test-host construction of
the paired clock-map ID, nonce and signed reply; the actual ROS clock
exchange/pairing service still needs an authenticated endpoint. Local IPC
is a capability and memory link, not an actual Unix socket. The test frame
type numbers and compact layouts are provisional lab choices and are not
a released firmware protocol. The mandatory future session handshake
and exact HELLO/STATE/RANGES/EVENT/CHALLENGE/ACK wire codecs, serial framing
stream parser/partial timeout and measured timing remain open. No real
driver, firmware, power or charging implementation.

## Executed tests

Reproduction from the lab directory: run_native.sh (with Python 3.12);
run python -m lab.replay_evidence for the trace table below. No installation,
network or hardware needed. All cases report pass/fail at fixed virtual
times; scheduler quantization <=1 ms, no uncertainty inference for real
timing. Fault injections are deterministic; repeated tests create new
random boot/epoch/grant/session IDs, fresh keys and fresh state.

| Test group | Result |
| --- | --- |
| Native unittest suite | **19/19 PASS**, final run ~0.8 s host wall time (not control latency). |
| Repeated failure matrix | **190/190 subcases PASS**: 19 classes ×10 fresh rigs. |
| Link fault injectors | **12/12 subcases PASS**, hold/drop × 150/250/500/1000/2000/5000 ms, no automatic restart. |
| Trace windows | **2/2 PASS**, detailed below. |
| Existing ros2-link pure regression | **20 PASS**. |
| Existing head-bridge binary/clock and shared conformance | **305 PASS, 1 SKIP**. |
| Existing loopback head simulator/client | **30 failed at socket bind**, all blocked by host sandbox permission (EPERM on loopback TCP bind). No phone protocol result from those cases. |
| ROS source/package manifest and Python/shell syntax checks | **PASS**; no ROS generation or compilation inferred. |
| Jazzy container launcher | **NOT RUN**, exit 69, Docker API not accessible and Colima status Broken. No VM, Docker, router, image or network settings modified. |

Subcases are included in the unittest totals, not added as independent
suite-level totals. The head simulator was attempted as part of the same
regression run and its failure count is retained. It is not a regression
in the newly isolated model. Existing code/fixtures were not modified.

### Fault matrix (each 10 fresh repetitions)

Each case begins with a valid synthetic goal and positive audit output.
The test requires effective output zero and latch cleared by the specified
observation endpoint. Then restores communications/health, holds ARM
pressed and replays the prior signed goal: output remains zero. For
suspend cases the independent virtual latch is still stepped even if the
MCU or Pi loop is frozen. A new local edge and new goal are separately
tested after normal completion/cancel.

| Injection | Observation endpoint, virtual ms after injection | Outcome |
| --- | ---: | --- |
| Edge permit loss, serial disconnect, Pi suspension, MCU suspension, simultaneous suspension, edge restart | 150 | PASS (10 each) |
| Physical OFF, bumper, green press | 1 | PASS (10 each) |
| Unknown range, stale beam sample, invalid wheel feedback, obstacle, overspeed, no-progress, required phone lost | 1 | PASS (10 each) |
| MCU restart / session changed, Pi restart / handshake cleared | 1 | PASS (10 each) |
| Clock mapping not refreshed, while continuing permits | 1100 (absolute mapping expiry 1000 ms, remaining validity depends on map age at injection) | PASS (10) |

The listed observation endpoints are test bounds, not measured maximum
latencies or guaranteed physical stop times. Additional cases validate the independent latch with the MCU frozen (cached nonzero audit value still present but effective output zero at 150 ms), a hard goal deadline despite continuous permits,
wrong MAC/context, unknown kind, invalid/NaN/infinite/oversized bounds,
expired grant, stale/future/duplicate/wrong-map permits, map replay/nonce
and clock steps, malformed/truncated/oversize frame, CRC known vector,
session, challenge, sequence, invalid velocity and remaining bounds,
untrusted memory writer, stale MCU snapshot, matching cancellation,
unknown-stop outcome and arm-idle expiry. No unauthorized numeric output
observed by the tested assertions. The corpus is finite, not a proof of
all state interleavings or real-world security.

### Historical link replay (5.5 s windows)

Replay uses existing compact probe CSVs, RTT/2 one-way approximation (not
a measured one-way path), a 50 ms synthetic send cadence, FIFO scheduling,
original creation timestamps, a 1 ms receiver tick. No trace contents or
private network metadata are reproduced here. One run per specified
window; deterministic schedule, no statistical confidence interval.

| Trace window | Accepted permits | Rejected | Dropped by trace | Max gap among valid arrivals | First simulated cutoff |
| --- | ---: | ---: | ---: | ---: | --- |
| Baseline, start 0 s | 110 | 0 | 0 | 72 ms | None during window |
| 2 s stall, start 68 s | 46 | 50 | 14 | 58 ms before terminal stop | 2409 ms after window start; no restart |

The valid-gap statistic excludes the terminal silence, so it is not the
duration of the stall or a safety bound. Cutoff time is relative to the
window start, not the fault onset, nor actuator or mechanical rest. The
first baseline replay initially failed when the harness issued a fresh
challenge before the 50 ms command cadence allowed it, leaving the
challenge outstanding. Corrected the scheduler to issue only when a
valid grant/permit and send slot exist; reran both windows and entire
native suite. Earlier erroneous expiry is not a link measurement.

## Gate review and remaining tasks

**E1 remains open.** Software test results support the tested portions of
S03, S04, S05 and S14; every S row remains pending physical verification.
No real robot authority, charging or firmware deployment follows.

1. My action: restore/check the existing Colima/Docker runtime and allow a
   session that can access its daemon and bind loopback. Run the provided
   isolated Jazzy launcher. Do not repair/recreate the VM or install new
   software automatically; a missing image/dependency is a separate
   decision and disk space must be checked. Re-run the existing phone
   simulator tests when loopback is available.
2. Jazzy: compile both ends, confirm generated type hashes and version,
   cross-process serialization and action feedback/cancel results, discovery,
   stop topic/service compatibility, offered/requested QoS including
   lifespan/deadline/liveliness behavior and late join. Record unsupported
   middleware policies honestly. The prepared smoke test addresses only a
   subset and is unexecuted. Motion timers never depend on QoS events.
3. Before production: expand remaining non-motion IDL (head, observations,
   scene, interaction, charge, inference metric and related services) and
   adapters when their contracts are concrete; no phase-3 AV or phase-7 model
   deployment in this lab. Clarify exact enum/vocabulary/field bounds,
   version negotiation and integration profile. The inference stub merely
   demonstrates no signing/actuation path, not a broker benchmark.
4. Production authority and transport: review exact canonical bytes and
   float normalization across languages, real caregiver UI/identity,
   credential lifecycle, authenticated clock exchange, private OS peer
   credentials and exclusive serial transport, complete frame specification,
   parser and bounded queues. Exercise loss/reordering/boot orders against
   actual process boundaries; the 190 cases were simulated, not 190 OS
   restarts or hardware trials.
5. Physical dependencies (not used by this lab): actual MCU/driver/NC
   latch, independent watchdog and power/reset behavior; local monotonic
   timing/challenge scheduling, measured serial delays and clock uncertainty;
   calibrated sensor cover/revisit/no-echo, measured stop/coast/force,
   feedback, current and safe acceleration/speed; phone modalities,
   thermal, and geometry. Turn remains disabled pending qualified swept
   footprint/coverage. Phase 0/1 unchanged and later phases require their
   own releases.

No purchases, returns, commits, pushes, device activation or provisioning
changes were performed. See [R07/R08](../platform/turtle-duo-review.md) for
the outstanding phase-2/production decisions.
