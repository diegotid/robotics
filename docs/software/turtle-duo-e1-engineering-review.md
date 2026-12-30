# E1 focused engineering review: dispatch, cutoff and closure

**Review started 26 December 2026. Engineering recommendation: do not close E1
under the retained acceptance conditions. No production or physical release.**

**Current reading — 30 December 2026:** this is a historical engineering review under its then-mandatory full-process gate. [Later clock-a2 validation](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) accepts A only for the isolated supported reference profile. B remains OPEN / NO-GO; C/D remain OPEN. The original recommendation, measurements, FAILs and timing limits below are unchanged.

## TL;DR

Earlier software tests missed availability and stop-time requirements, preventing acceptance under the original criteria. Later functional acceptance is limited to an isolated lab and does not erase those failures or validate physical safety.

[Results and preserved history](turtle-duo-phase2-results.md) ·
[Contracts](turtle-duo-ros2-contracts.md) ·
[Reference profile](turtle-duo-e1-profile.md) ·
[Phase scope](../platform/turtle-duo-roadmap.md#phase-2--software-only-contract-lab-e1).
This review separates software correctness, experimental availability and real
physical response. It does not redefine 150 ms, retrospectively pass a failure,
or require completed production deployment before a desktop contract lab.

## 1. Evidence and limits of reconstruction

The retained final campaign completed all 260 cases with 258 PASS / 2 FAIL.
Its synthetic log SHA-256 is
`75a37f9fc6e413c5e022e8fcbfff4e0bdaf6f0b6503024fa11eb3e0c3cd4f193`.
`timing_review.py` reconstructs the two failures from that log without running
another experiment. All 98 previous artifact files were protected by a new
hash manifest before this review. Their FAIL states remain unchanged.

The earlier description of an arrival about 2.420 ms after challenge expiry was
too precise: that timestamp is the **rejected ACK event**, recorded after MCU
processing. Likewise the gate's `send` event follows private enqueue. The old
log does not directly record enqueue syscall start or receive time. The table
below keeps those observations separate from a source-dependent reconstruction.
New code records the final pre-send check and syscall-return times explicitly;
these bracket work/descheduling, rather than pretending an event log is the IO
operation itself. Extra instrumentation can also affect execution time.

## 2. Positive control before gateway suspension

This case never reached gateway fault injection. It is an availability/control
FAIL, not a passing suspension test and not evidence that suspension caused an
unauthorized command. MCU rejection and subsequent Pi inhibit were correct.

All times below are relative to the original challenge creation in the same
synthetic Linux monotonic clock domain:

| Observation | Time | Evidence class |
| --- | --- | --- |
| Challenge creation / advertised expiry | 0 / 20.000000 ms | Logged original fields |
| Gate post-enqueue `send` event | 19.035874 ms | Logged after enqueue; not syscall start |
| MCU processing stamp | 21.973604 ms | Reconstructed from the immediately following challenge creation: the retained worker reuses the packet-processing `stamp` for that call |
| Rejected ACK event | 22.420310 ms | Logged after processing; not a receive timestamp |
| Original challenge age beyond expiry at reconstructed processing | 1.973604 ms | Source-dependent calculation |

The reconstruction assumes the retained worker's shown packet/control flow:
the rejected command is the last incoming frame before that new challenge; no
second local ARM occurs. It is not a new independent measurement. The ordering
and the expired-counter rejection remain clear even where precise IO start
latency is not identifiable.

### Root cause and correction

**Implementation defect:** checking only `now < challenge_expiry` admitted
proposals with arbitrarily little downstream time. The private deadline did not
reserve transit after its last write. A valid-at-send command could therefore
arrive with an expired proof and trigger the correct protocol fault. Reissuing
unused challenges did not solve this in-flight boundary.

**Bench design defect:** proposal creation, actual enqueue and ACK are distinct
states. The gate previously advanced its send pacing whenever `pi.command`
returned a constructed frame. That is unsuitable once an unqueued proposal is
deferred; it would delay the next genuinely fresh proposal by another 50 ms.

The opt-in adapter now uses:

```text
gateway_write_deadline = min(original_upstream_deadline,
                             original_challenge_expiry - serial_reserve)
gate_admission_deadline = gateway_write_deadline - queue_reserve
```

The total dispatch reserve is **5 ms [H]**, reusing the existing synthetic
serial-delay margin, split into **2.5 ms queue + 2.5 ms serial [H]**. Rationale:
model both hops explicitly and allocate the existing total equally as an initial
hypothesis; neither hop has a qualified measured bound. This is not a new safety
acceptance threshold or a fit to observed tail maxima. Gate admission leaves
both budgets; the gateway independently checks its later immutable write
deadline and leaves the serial budget. The 20 ms challenge lifetime and all
original upstream expiries remain unchanged. Even this design cannot guarantee
delivery after an arbitrarily long pause between a check and an IO operation.

The first post-review implementation used one earlier deadline at **both**
boundaries. Its complete campaign was 259 PASS / 1 FAIL. The new enqueue trace
shows gate check at challenge age 14.690907 ms and syscall return at 14.742422 ms,
while the header expired at age 15 ms. The queue therefore had only about
0.258 ms after syscall return, despite the intended 5 ms downstream reserve.
The gateway rejected that packet and inhibited. This was an additional
**budget-composition defect**, not evidence that the allocated queue bound had
been provided. The final correction separates the two deadlines, rather than
moving all time pressure to the first hop. A deterministic test crosses the
gate-admission boundary in transit, remains valid at the gateway within the
queue budget, then arrives before the unchanged proof expiry within the serial
budget. Equality/out-of-envelope cases remain rejected. The intermediate failed
campaign remains FAIL; only this distinct source correction justified another
complete campaign. No unchanged campaign is repeated to select a favorable run.

Before enqueue, the gate checks again after encoding/header work. With too
little challenge lifetime it leaves the proposal **unsent**, retains original
ACK/pacing history and waits for a different fresh counter. Only an actual
nonblocking enqueue advances send pacing; only a real ACK updates acceptance
history. Original sequence numbers may be skipped, never replayed. An expired
upstream authorization still faults/inhibits. A fresh command still needs every
original authorization, sensor/clock guard, 20 Hz maximum and MCU cap.

Deferral cannot renew the current MCU lease, extend a goal, fabricate stop
confirmation or resume a retired epoch. If fresh input does not arrive before
the unchanged lease ends, the robot model stops. This is safe waiting under an
existing valid lease, not recovery after an expired/faulted epoch.

**Execution contribution:** the old case is consistent with a missed transit
budget. The old log does not uniquely separate gate scheduling, socket/PTY
transit, MCU scheduling and event-recording time. It does not prove a specific
Colima defect. Deterministic regressions exercise the near-expiry case, a pause
between encoding and enqueue, fresh-counter recovery and expiry without recovery.

Source inspection also finds synchronous credential state/key-file checks in the
gate's hot path. `Pair.check`/`CredentialStore.key` perform metadata, open and
read operations without a measured finite latency bound. Removing those checks
or caching indefinitely would weaken revocation/key-loss handling, so this
review does neither. This is an implementation/operating-envelope risk for gate
availability, not proof of the cause of the native watchdog miss, whose loop has
no file IO. Deployment needs a reviewed credential-worker/freshness boundary or
must stop when that service is late; these traces cannot isolate old IO delay.

There is a second conditional availability constraint: for a 50 ms generation
period and end-to-end delays `d_previous` / `d_next`, MCU arrival spacing is
`50 ms + d_next - d_previous`. The unchanged 45 ms MCU minimum therefore needs
`d_previous - d_next <= 5 ms`. This includes proposal preparation and scheduling,
not just the allocated queue/serial budgets. Neither an unqualified filesystem
path nor SCHED_OTHER establishes that variation bound. Compressed arrivals must
still be rejected; this review does not relax MCU pacing or acceleration caps.

## 3. Native MCU-kill cutoff of 161.562622 ms

Let `f` be fault-request time, `h` the last qualified heartbeat, `j` lateness
beyond the operating target and `c` elapsed time from observation through the post-clear clock
capture. The recorded cutoff is after the atomic operation, not its exact
instruction time. The unchanged virtual target is `h + 145 ms`; acceptance is 150 ms.

```text
a = f - h
cutoff - f = 145 ms - a + j + c
PASS requires j + c <= 5 ms + a
```

This is exact conditional arithmetic for the measured path. A heartbeat after
the asynchronous kill request would make `a` negative and consume budget. The
retained case instead has a heartbeat **before** the request, so kill-delivery
renewal does not explain its excess.

| Quantity | Value | Evidence class |
| --- | --- | --- |
| Recorded request-to-post-clear timestamp | **161.562622 ms, FAIL** | Measured result |
| Last heartbeat age at request `a` | 1.248783 ms | Reconstructed from target, cutoff and measured latency |
| Available `j + c` budget | 6.248783 ms | Analytical calculation |
| Actual lateness `j` | 17.809239 ms | Logged wakeup minus original target |
| Post-clear clock capture after wakeup `c` | 0.002166 ms | Logged actual atomic edge minus wakeup |
| Native maximum loop gap / reported thread CPU in it | 19.780081 / 0.021959 ms | Guest measurements |

The source records `cutoff_ns` after the successful atomic clear. Consequently
the clear instruction is bracketed by wakeup and that later clock capture. In
this case even the **earliest** possible clear is at request +161.560456 ms,
already above 150 ms. The roughly 2.166 microsecond measurement bracket cannot
turn this result into PASS. More generally, a post-clear timestamp alone can
include descheduling after the clear; it must not be presented as an exact
physical edge. The native/MCU event observations need an independent timestamp
bracket or external instrument before claiming such precision.

The result cannot be fixed by subtracting supervisor polling, rounding, marking
the scheduled target as the actual cutoff, or removing 2 microseconds of clear
work. The missed progress budget is orders of magnitude larger. The native
watchdog already has no Python interpreter, Python semaphore, file IO or log IO
in its critical loop. Its source and target need not be repeatedly rewritten
until one finite campaign happens to pass.

**Bench architecture defect:** a separate process in the same Linux guest is
not a clock/power/scheduling-independent hardware watchdog. Suspending/killing
only the MCU isolates one process dependency; it does not isolate a VM-wide or
host scheduling failure. The bench's unconditional real-time interpretation was
stronger than the fixture architecture could establish.

**Execution limitation:** SCHED_OTHER and an unrestricted CPU cgroup do not
provide the required finite wakeup bound. Absolute waits prevent accumulated
timer drift; they do not reserve CPU execution after expiry. This distinction
is explicit in the Linux project manuals for
[clock_nanosleep](https://man7.org/linux/man-pages/man2/clock_nanosleep.2.html)
and [scheduling](https://man7.org/linux/man-pages/man7/sched.7.html).
There are at least two scheduling boundaries: guest task scheduling and host
scheduling of vCPUs. The retained traces establish delay but cannot apportion
it between them. Zero unavailable native schedstat data is not zero scheduler
wait. Reported 1 ns resolution is not 1 ns accuracy or a response guarantee.

Clock suspend semantics also matter: Linux CLOCK_MONOTONIC excludes guest
system suspend, whereas CLOCK_BOOTTIME includes it. The VZ host-pause behavior
was not independently characterized. Changing clocks would not make a paused
process execute. All existing guest-clock overruns already fail without needing
that additional uncertainty; no physical wall-time bound follows from them.

No change to VM size, priority/capabilities or watchdog target was used in this
review. Lowering a nominal timeout merely to absorb observed tails would leave
the unbounded-progress root cause and would not establish 150 ms compliance.

## 4. What each validation method can establish

| Property | Deterministic software model | OS-process experiment | Real integration / hardware |
| --- | --- | --- | --- |
| Original timestamps/deadlines, strict expiry boundaries | Exact event-order and boundary regressions, including equality and +1 ns | Confirms actual code follows checks on sampled runs | Verify clock mappings, firmware clocks and acquisition uncertainty |
| Deferred proposals never renew leases; no fake ACK; no automatic resume | Actual Pi/MCU/codec regressions with controlled time, including lost input | Actual queues, peer exclusion, process death and restoration | Actual firmware/state wiring and default-low behavior |
| Conditional 150 ms arithmetic | Exact formula, retained counterexample and finite 1 us grid; assumptions explicit | Measures achieved latency and failures; cannot prove an unmeasured worst case | Qualified independent watchdog/MCU timing and clock tolerance |
| Independent logical timeout event | FakePhysical clears at the deadline when its time/event source advances independently | Another process on the same VM is only process-independent | Electrical independence, static-high/low heartbeat, power/brownout/OFF faults |
| Transport timeliness | Delivery envelope can be injected; outside it must reject/stop, never extend | PTY/socket delays and load tails are measurements, not guaranteed bounds | Actual USB/UART rate/driver/buffer/firmware and control-loop budget |
| Drive disabled / physical stationary | Numeric latch/output only | Numeric latch/output only | External electrical edge, coast/braking and stationary observation |

The model does not manufacture an on-time edge while a real process is
unscheduled. Its PASS statements are conditional semantics, never replacements
for the failed OS measurements. The finite time grid is regression evidence,
not model checking of every real schedule or a formal certification.

Real-time hardware qualification must account for the component's maximum
watchdog interval, oscillator/tolerance/environment, detection/propagation and
measurement uncertainty within **150 ms total**, not a nominal 150 ms timer plus
unaccounted propagation. Physical independence and the measured fault envelope
belong to E9 / restrained electrical qualification, before movement. E2 measures
the actual Pi/router/software resource and link envelope without motors; it
cannot certify physical cutoff either. No hardware activity is authorized here.

## 5. Security profile: E1 obligation versus integration release

The phase-2 roadmap requires the typed contract, authentication/canonical/key
lifecycle choice, negative corpus, private boundary and no routable actuator
API. E1 is not production deployment. The contracts separately prohibit network
motion without qualified authenticated grant transport. The previous inference
that every security item testable without hardware must therefore be mandatory
in E1 was too broad; feasibility is not a phase dependency.

| Item | Mandatory E1 obligation / present scope | Later release gate and reason |
| --- | --- | --- |
| Canonical encoding, standard crypto, version/profile/role/context binding | **E1 mandatory.** Profile 1 / HMAC-SHA256, standard Python/OpenSSL implementations, exact semantic fields and negative/interoperability tests. No custom primitive or unauthenticated downgrade. | Repeat interoperability/security regressions on implementation or firmware change. Finite vectors are not an independent security audit. |
| Trust and authority policy | **E1 mandatory design decision.** Caregiver gateway is the issuer; Pi gate verifies; inference, router and serial gateway cannot issue ARM or authority. The gate and credential-holding caregiver are trusted principals. Shared-key authentication does not protect against a malicious authorized key holder. Document this limit explicitly. | E2 / phase 3 enforces distinct service identities, credential-reader privileges and supervision on actual deployment. Their absence continues to block deployment; it does not imply a missing typed desktop contract. |
| Reference lifecycle and revocation | **E1 mandatory.** Local-OFF synthetic enrollment, expiry/rotation/revoke/key-loss/torn-write tests, retire old session/map/epoch and deny replay. Tests cover a verifier-local store in one steady-clock boot. | E2 / phase 3 selects and implements actual secret custody and multi-host revocation/recovery before network use. No real credentials or accounts are provisioned by E1. |
| Persistent credential lifetime / rollback | **E1 must declare the policy and avoid unsupported claims.** Reference credentials are ephemeral and boot-local; serialized monotonic start/end do not define cross-boot validity. E1 does not claim saved production credentials survive reboot safely. | Before enabling persistent credentials, implement a boot/lifetime/rollback policy and test restore/reboot/maintenance-writer races. This is an integration software gate, not necessarily a secure-element purchase or physical-test dependency. |
| Private IPC and no actuator routing | **E1 mandatory executed boundary.** Exact supervised PID/UID, 0700/0600, one writer, immutable deadlines, latest slot, actual denied-peer/flood/exclusive-PTY tests. The lab is physically incapable of driving and has no production network. | E2 enforces real service UID/group/namespace/device ownership. E1's single-UID synthetic container does not qualify hostile same-UID compromise. |
| Authenticated middleware graph / endpoint ACLs | **E1 mandatory policy:** default deny authority to inference/router/unknown peers; authenticate grants/permits independently; no raw routable actuator API. Synthetic ROS endpoint and payload tests do not certify a production ACL. | E2 / phase 3 selects, enforces and adversarially tests actual middleware principals, action/service subtopics, reconnect/expiry/revoke and unauthorized discovery before joining a real graph. No network motion until it passes. |
| Real maintenance and physical OFF/ARM | **E1 mandatory semantics:** local-only enrollment and fake physical edge; no remote enrollment/ARM. Fixture booleans are explicitly not a trusted deployed OFF sensor. | Phase 3 integrates the trusted maintenance service; electrical phases and E9 verify actual independent OFF/ARM, circuit and pins. |
| Firmware/serial parser and watchdog realization | **E1 mandatory reference contract/parser/negative tests**, synthetic exclusive transport and logical independent inhibit. | Actual bounded firmware parser, UART/USB, independent electrical timer and measured disable/braking are hardware integration / E9 gates. |

Disposition: the reference security design and tested lifecycle can be assessed
at E1 scope; **production security is not accepted**. Enforced deployment ACLs,
real keystore/UID layout and persistent anti-rollback are not newly added E1
completion conditions simply because they are software. Conversely, canonical
choice, lifecycle denial tests and explicit trust/persistence limits cannot be
postponed to hardware. No production requirement is deleted or waived by this
classification. A deployment that changes the chosen trust/lifetime profile
must version/review it and repeat the corresponding E1 regressions.

## 6. Explicit closure recommendation

**NO-GO: keep E1 open under the frozen mandatory process-matrix gate.**

The dispatch defect has a specific correction and deterministic regressions;
the reference security scope can be separated from later deployment work.
Neither resolves the missing scheduler progress bound behind the unchanged
native 161.562622 ms FAIL. The native watchdog timing path is unchanged by the
dispatch correction. A new 260/260 finite sample, if obtained, would not by
itself remove that counterexample or qualify an unconditional time bound.

Do not keep running the same campaign until a favorable sample appears. This
review runs one complete campaign per distinct, regression-tested dispatch
correction (two campaigns), records all results and stops.
A future closure requires evidence for the retained execution envelope / gate,
or an explicitly approved change separating semantic E1 acceptance from
physical timing qualification. The latter is a proposed phase-boundary decision,
not made here; it cannot change the old FAIL to PASS or relax 150 ms. In either
case E2 deployment security and E9 physical cutoff remain independently blocked.

A useful completed sub-result is **desktop protocol/semantic conformance under
explicit scheduling/delivery assumptions**. It is not an alias for “E1 closed”,
“hardware safe”, or “production profile accepted”. No next physical phase,
purchase, account/configuration change or real movement is released.


## 7. Executed regressions and final disposition — 27 December 2026

| Execution | Result | Interpretation |
| --- | --- | --- |
| Deterministic/native corpus | **52/52 PASS** | Includes bounded dispatch model, reference Pi/MCU/codec recovery, no fake ACK/no renewal, encode-to-send pause, two-hop boundaries, retained native counterexample and exact logical expiry |
| First corrected process campaign | **259/260 PASS, 1 FAIL** | Revealed the shared gate/gateway deadline composition defect; retained, not passed retrospectively |
| Final two-hop process campaign | **251/260 PASS, 9 FAIL** | All 26 classes × 10, all three boot orders; seven failed controls and two late cutoffs. No favorable sample selection. |
| Final Linux pure corpus | **18 + 9 PASS** | E1 cases plus timing corpus; independent C++/OpenSSL vectors 8/8 and actual Linux boundaries 5/5 also PASS |
| First Jazzy regression | **8 completed scenarios PASS, fractional FAIL; last 3 not reached** | Fractional action had already aborted SERIAL_LOSS when cancel arrived. Rejected cancellation remains FAIL, not a shutdown bug. Its clean teardown was recorded. |
| Final all-scenarios Jazzy regression | **12/12 PASS** | Runner now continues independent scenarios while retaining nonzero overall exit on any failure; execution-gap/cancel-precondition diagnostics added. No deadline or expected result changed. |
| Jazzy compatibility and lifecycle | **2 builds, 57 matching hashes, 32 CDR fixtures, 17 runtime hashes; 30/30 executor stress, 12/12 clean action teardown** | Pinned existing image; no unretrieved/destroyable warnings in the final run |
| iPhone simulator | **30/30 PASS, 7.23 s** | Existing synthetic loopback fixture; no real phone/media/hardware |
| Retained virtual trace windows | **2/2 unchanged** | Virtual baseline/stall remain comparison evidence, not physical measurements |

Final process failures are `ipc_replay` repeat 2 (cutoff **151.574682 ms**),
`gate_restart` repeat 3 (control), `serial_drop` repeat 3 (control),
`mcu_restart` repeat 4 (control), `gateway_suspend` repeat 5 (control),
`gateway_kill` repeat 5 (missing positive audit), `clock_step` repeat 5
(control), `mcu_suspend` repeat 10 (cutoff **150.068348 ms**), and
`credential_revoke` repeat 10 (control). Small overruns are not rounded into PASS.

The final gateway-suspend control includes a gate loop gap of 26.508078 ms;
the MCU records a 26.809530 ms gap. Those observations exceed the hypothesized
operating budgets, but do not identify their precise guest/host/IO cause. The
packet/challenge/lease expire and the fixture stops before injection. The model
fix establishes conditional deadline composition, **not improved measured
availability or a qualified timing envelope**. Numerical success was worse in
this sample; no causal performance improvement is claimed from two uncontrolled
VM runs, and the budget will not be tuned to those samples.

The Jazzy fractional failure exposes the same distinction at another boundary:
`step` advances original elapsed monotonic time through the MCU checks before
trying a send/cancel. Execution gaps can expire a lease; cancellation after
abort must not be relabeled successful. The runner correction collects all
independent scenarios and records failures; it neither freezes simulated time
nor ignores a refused cancel. Final success does not erase the first failure.

**Final recommendation remains NO-GO for E1 closure.** Protocol/semantic tests
and the scoped reference security review are useful completed evidence. The
mandatory process campaign still fails, and the VM has no established progress
bound that could discharge the 150 ms claim. Production deployment security and
physical timing retain their separately assigned later gates. No commit was made.
