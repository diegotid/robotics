# Turtle Duo V1 — E2-FLOW-1 directed validation

**Cycle 1 · Started 28 December 2026 (UTC) · Directed disconnected bench work.**

## TL;DR

A synthetic inference-service test met its targets, and communication tracing improved. Critical motion-authorization and actual robot–edge integration tests remain unfinished; distributed-runtime reliability under load is not yet accepted.

The owner adopted [E2-FLOW-1](turtle-duo-e2-flow-review.md) prospectively from
28 Dec 2026, 23:28:39 UTC and authorized directed validation. Adoption changes
the allocation of new decisions; it does not recalculate an old verdict.
**B remains OPEN / NO-GO for accepted motion-capable runtime; A/E1 and C/D are
unchanged.** This cycle does not repeat the full acceptance matrix or authorize
hardware, production principals, persistent settings, purchases, commit or push.

The later [29 Dec typed integration](turtle-duo-e2-authority-integration.md) and
section 9 below add directed F0–F3 work. The cycle-1 evidence remains intact.

**Later state pointer — reviewed 30 December 2026:** the original cycle-1/cycle-2 records below are preserved. The [later v10 typed-authority continuation](turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation) adds twelve short controls, distinguishes local finite PASS from failed distributed availability and records an evaluator correction with its original verdict retained. It does not qualify F3 or B, or a production inference model.

## 1. Registration, isolation and actual scope

The [registered W0 native profile](turtle-duo-e2-flow-w0-native-profile.json)
freezes the first F4 condition: a deterministic 40-byte synthetic token/echo
worker and separate client on native macOS, using bounded framed loopback TCP
as diagnostic worker IPC. This is not a production HTTP API, model-quality
benchmark, distributed remote worker or E1 wire implementation. It introduces
no ROS motion type, actuator interface or authority-credential API. The project
still requires ROS 2; this non-authority worker does not replace the Pi runtime.

One disposable 32-byte session key per worker is held in an owner-private
temporary directory outside the repository, mode 0600, and deleted at closure.
No production key, account or provisioning is used. Frames are capped at 4096
bytes, at most two connections are admitted, and at most one request executes
with no waiting work queue or retry. Application token size is 40 bytes;
aggregate wire-byte throughput is not instrumented or claimed. A new synthetic
session/key after a test crash restores only this inference fixture, never a
motion context. Exact invocations and raw process/measurement records stay private; the profile
and final aggregate publish sanitized configuration, counts and source hashes.

Native Python is 3.12.16. Existing applications and ordinary authoring activity
were retained; no deliberate CPU/GPU/AV stress or new ROS probe overlaps the
normal W0 windows. This is not an idle-host guarantee or representative inference
load test. Every W0 response is accepted against the client's original local
monotonic deadline, including connection, authentication, work, return and
validation. No cross-host clock assumption or RTT/2 is involved in this scope.

The separate Pi preflight observed an active existing ROS router, the expected
existing image digest and zero firmware flags. Its selected route was **Wi-Fi**,
not the earlier owner-prepared Ethernet condition. The owner explicitly chose
to retain current Wi-Fi for the new F6 traces; the tools change no interfaces.
These observations do not constitute a fresh physical inspection or qualify
Pi resources, power, a control graph or deployed security. The earlier confirmed
compute-only/disconnected bench scope remains the limit; no physical serial
device is opened.

## 2. F4 worker and receiver correctness controls

New E2-only fixtures are [flow_w0.py](../../apps/turtle-duo-e2-lab/flow_w0.py)
and [run_flow_w0.py](../../apps/turtle-duo-e2-lab/run_flow_w0.py). This work does
not edit E1; the preservation check below distinguishes concurrent documentation
changes. Six finite correctness tests cover authenticated frame bounds,
exact deadline/context/schema/token binding, real loopback transport, bounded
busy rejection, duplicate non-use, observed late replies and denied authority
fields. The initial five-request smoke returned 5/5 useful results, with clean
worker closure; it is **SMOKE ONLY**, excluded from registered qualification
counts.

The directed fault corpus completed **45/45 checks (15 cases × 3 repetitions)**:

| Case / causal observation | Observed fixture outcome |
| --- | --- |
| Eligible positive request before injection | Correct on-time result in all three repetitions; no failed control is counted as a qualified injection. |
| Wrong response schema, worker revision or token | Received authenticated but unusable result; client does not use it. |
| Duplicate response | Both responses observed; first usable result counts once, second is explicitly duplicate. No repeated client use. |
| Deliberately late response | An actual response is received after 1000 ms, within a separately bounded diagnostic observation extension, and rejected as expired. That observation does not extend acceptance or the original deadline. |
| Stale declared input, wrong session, extra authority fields, corrupt authentication | Worker rejection or observed authentication-denial counter; no useful result. This checks the fixture's application boundary, not production graph/keystore isolation. |
| Cancellation / local trust withdrawal after admission | Actual admission precedes the timed local change and the received response follows it; client non-use is observed. This is not operational credential-revocation distribution. |
| Second request during an admitted delayed request | First request completes; second receives explicit OVERLOADED rather than waiting. |
| Crash of the owned worker | Injection marker and process exit 23 observed; pending request has no useful result. This intentional fixture exit is not an unexplained platform reboot or a normal-service success. |
| Explicit fresh inference recovery | Old request/key is denied; a newly supervised worker/session serves a new request. No expired request or motion authority is restored. |

These checks use synthetic loopback traffic. They do not prove that a model
process with the same host UID cannot read real credentials, that actual ROS
ACLs are enforced, or that a real caregiver grant is safe. Those deployment
obligations remain F0/F1/security work. No inference UNAVAILABLE/TIMEOUT/
CANCELLED/INVALID/OVERLOADED result is counted as useful normal service. Fault
and normal denominators are separate; composite checks can issue more than one
transaction and are not represented as a count of 45 normal requests.

## 3. Registered normal W0 measurements

Three 360 s windows at 1 Hz, each after 20 warm-up requests, are registered:
1080 scheduled measured requests in total if the run completes as planned.
Each unissued scheduled request remains a generator miss in the denominator;
no late sample is re-stamped. Targets are at least 99% correct useful responses
strictly before 1000 ms and useful-result p95 at most 500 ms. Every terminal
outcome, useful-only latency, all-terminal latency, release lateness, worker
high-water/closure and wall-versus-monotonic discontinuity is recorded. Warmup
is excluded from service counts but retained in each worker's lifetime counters.

**Completed:** all three registered windows satisfy the scoped service targets,
with **1080/1080 emitted and useful measured requests**, zero generator misses
and zero non-OK terminal outcomes. Each worker exits 0, with at most one
connection/executing request and zero active requests at closure. Each lifetime
counter includes 380 requests (20 warm + 360 measured); warmups do not inflate
the 1080 denominator. No normal-window task deadline was extended.

| Window | Measured seconds | Useful / scheduled | Useful latency p50 / p95 / p99 / max, ms |
| --- | ---: | ---: | --- |
| 1 | 360 | 360 / 360 | 4.42 / 50.91 / 139.23 / 216.24 |
| 2 | 360 | 360 / 360 | 3.46 / 26.44 / 68.24 / 76.90 |
| 3 | 360 | 360 / 360 | 7.15 / 25.88 / 84.00 / 169.94 |
| Combined | 1080 | 1080 / 1080 | 4.78 / 32.67 / 84.00 / 216.24 |

All-terminal latency is also retained in the aggregates; its maximum is
216.32 ms rather than the useful-receipt maximum of 216.24 ms. Percentiles use
nearest rank, and the 1080 samples meet the registered W0 minimum. A descriptive
95% Wilson success interval is approximately 99.65–100% **under independent
Bernoulli-trial assumptions**; host timing can be correlated, so this is not a
burst model, hard deadline guarantee or production reliability assertion.
Wall-minus-monotonic differences were at most 2.03 / 4.50 / 3.58 ms by window.
The pre-frozen recorder's 100 ms discontinuity-completeness guard did not trigger;
it is not a timing allowance for requests, permits or physical safety.

This is **service-target bench evidence for the registered deterministic native
fixture**, not a model or complete deployment qualification. Six correctness
tests also pass on the registered source. Code/fixtures and raw request records
are identified by hashes in the [profile](turtle-duo-e2-flow-w0-native-profile.json)
and [cycle aggregates](turtle-duo-e2-flow-bench-cycle1.json).

The planned worker resource cap here concerns this small fixture's bounded
connections, frames and work queue. General host/Pi CPU, memory, thermal and
power envelopes and the representative one-hour mixed-runtime soak are not
qualified by these service measurements. Even if the service targets pass,
production inference and simultaneous F0/F1 operation remain unqualified.

## 4. F6 provenance and probe teardown work

[flow_ros_probe.py](../../apps/turtle-duo-e2-lab/flow_ros_probe.py) is a new,
finite, E2-only diagnostic adapter. It uses unique synthetic topics in lab
domain 188, not Quillo authority endpoints. An explicit Context, one owned
single-threaded executor and no rclpy-installed SIGINT shutdown handler avoid
the old probe's double-owned shutdown sequence. Every node/context is closed
naturally at a finite deadline; external timeout is a failure fallback, not
the normal termination method. The old probe and all its exceptions remain
unchanged. Clean closure must be verified on actual execution, not assumed
from this implementation.

Buffered records expose creation/callback, publication entry/return and receive
callback times, local interarrival intervals and sequence counts. The installed
steady timer's `time_until_next_call` is observed between two steady-clock reads
to provide a due-time estimate bracket. This is not an asserted exact executor-
ready event, a physical timestamp or proof of internal Zenoh/RMW queue contents.
Each endpoint uses its own clock; no one-way age is computed from these traces.
The 10,000-record cap and overflow counter make missing trace evidence explicit.

**Completed after W0:** three initialization/natural-closure smoke contexts in
an external-network-disabled container, followed by 12 cross-host trace cells:
regular BE1 versus regular R1 (reliability only), regular R1 versus two-message/
100 ms R1 pairs (pattern only), and identical R1 versus R10 pairs (depth only).
Each condition has three eight-second measured windows after two-second warmup
and one-second sender drain; repetition 2 reverses order. Echo workers run for
15 s and close naturally. All **24 cross-host processes exit 0**, with zero
observer records lost and no traceback, ignored exception or double shutdown.
No external timeout supplies a successful termination. These checks cover
natural finite closure, not all concurrent/SIGINT teardown paths.

| Current Wi-Fi trace condition | Actual sends / returned echoes, three windows | Legacy echo target verdicts, repetitions 1 / 2 / 3 | No Pi callback observed / Pi callback without returned echo |
| --- | --- | --- | --- |
| BE1 regular | 480 / 457 | FAIL / FAIL / FAIL | 21 / 2 |
| R1 regular | 480 / 459 | FAIL / FAIL / FAIL | 15 / 6 |
| R1 pairs | 480 / 243 | FAIL / FAIL / FAIL | 234 / 3 |
| R10 pairs | 478 / 478 | PASS / FAIL / PASS | 0 / 0 |

The original pure echo evaluator and its thresholds are reused unchanged to
characterize **new samples only**; its interpolated percentiles and verdicts
remain distinct from the nearest-rank point-trace summaries. RTT/2 estimates
are not exported or used. Its legacy RTT-based “stale” count is not authenticated
origin age. Every missing echo is classified only against the observed endpoint
callbacks; absence before the Pi callback includes publisher/RMW/network/reader
stages, not proven RF packet loss or a uniquely identified queue.

In R10-pairs repetition 2, the generator emits **158** measured messages, not the
nominal 160. Its maximum callback gap is **263.55 ms**, with **263.50 ms** from the
previous publish return to the next callback. The adjacent measured publish
calls take approximately 0.041 and 0.097 ms, so the gap lies outside those calls.
The legacy maximum no-echo interval is **269.52 ms**, hence that cell remains
FAIL despite 158/158 echoes. This is source-side timing evidence in a diagnostic
paired stream, not a measured live-permit failure or proof of its scheduler/VM
cause. No replacement denominator of 480 is used for R10.

Across the trace conditions the maximum sender `publish` call is 12.39 ms;
maximum Pi echo `publish` calls are below 0.71 ms. These are sample maxima under
this instrumented workload, not scheduling guarantees or original-envelope
age. The internal middleware queues and actual executor-ready event remain
unobserved. Additional recording/executor/timer changes relative to the old
probe prevent attributing a before/after improvement to a single change.
None selects a new canonical motion QoS or fixes the old source retrospectively.
The old probe and all historical shutdown exceptions/FAILs are retained.

## 5. F0–F3: critical integration is not substituted

The accepted E1 ROS reference entry point explicitly requires Linux, lab domain
187, localhost-only settings and a container whose only network interface is
loopback. Its guard rejects a real Pi LAN deployment. The E1 process rig calls
the same guard. This cycle does **not** disable/patch the guard, copy it with a
weakened condition, or relabel the generic signed E2 surrogate as the real
authenticated grant/permit path.

The remaining prerequisite is a separately reviewed E2 network/typed adapter
and disconnected gateway/stub integration that reuses the accepted semantics
without changing E1. That implementation must demonstrate versioned pairing,
clock trust, genuine grant/permit admission/renewal, required evidence, original
deadline propagation, exclusive I/O, causal faults and explicit fresh replacement
on the intended platform before any F0/F1 acceptance claim. This is a missing
integration, not a measured new E1 semantic failure or an automatic permission
to widen its supported configuration. Actual service identities, credential
custody, graph/IPC permissions and operational revocation remain unqualified.

F0/F1/F2/F3 actual-platform qualification and F4-under-active-authority contention
are consequently **NOT RUN / integration incomplete** in this cycle. No motion
authority test is claimed from F4 HTTP-like service timings, a non-authority ROS
probe or old packet-loss percentages. Every original 20 Hz/150 ms/250 ms,
clock/evidence/credential deadline, physical veto and no-rearm rule remains.
S05's ten eligible causal repetitions, C's actual electrical qualification and
D's physical gates are not discharged by the 45 W0 checks.

## 6. Per-flow disposition

| Flow | Cycle-1 scope / present disposition |
| --- | --- |
| F0 motion authority and trust | NOT RUN on the real networked path; E2 adapter and deployed trust integration incomplete. No real permit-gap or origin-age PASS. |
| F1 local gate/serial/evidence | NOT RUN on an integrated actual Pi/edge and disconnected stub path. Physical devices remain outside this task. |
| F2 goal/stop/recovery | No new actual-platform qualification; prior accepted E1 semantics and prior FAILs retained. |
| F3 required observations | NOT RUN in an admitted actual-profile goal. No optional-worker classification waives dependency loss. |
| F4 non-authority inference | Registered native fixture service targets met: 1080/1080 useful across three 360 s windows; finite corpus 45/45 and six correctness tests pass. No model/production API/deployment-security or concurrent-authority qualification. |
| F5 parked AV | NOT RUN; no real phone, microphone, media, charging or H1 physical claim. |
| F6 observers/transport | Twelve paired-point trace cells complete with 24 clean process exits and no observer overflow; three isolated initialization/closure contexts also clean. Ten legacy diagnostic FAILs and two PASSes on these new samples; no actual authority/queue-internal qualification. Old FAILs/teardown defects remain. |

No aggregate PASS is formed across these rows. **B stays OPEN / NO-GO.** Approval
of E2-FLOW-1 is distinct from an implementation's measurements or physical
release. Later updates add actual scoped results with source/configuration,
denominators and limitations; historical E1/E2/RCA files and FAILs are preserved.


## 7. Cycle interpretation and next prerequisite

The owner-approved allocation is now in effect, and this cycle supplies two
separate evidence sets: the registered native W0 fixture meets its observed
service targets, while the actual networked motion-authority path is still
unqualified. Ten new echo diagnostic FAILs are reported without converting
those service results into a B motion PASS or suppressing their failures.

The next implementation prerequisite is the E2-only typed/network adapter and
disconnected gateway/stub integration described in section 5. It must preserve
the accepted reference semantics and every original protection; the guarded E1
launcher is not modified or run outside its permitted environment. After that
integration, genuine grant/permit controls and concurrent F4 load can be
measured under the adopted policy. Existing trace evidence can guide a separate
publisher-versus-reader queue test, but no network or QoS replacement is selected
by this cycle. No complete E2 acceptance matrix was repeated.

**Current scope:** F4 fixture service-target evidence and F6 provenance/closure
evidence only. No F0–F3 runtime acceptance, F5 physical AV, representative mixed
soak, production model/API, credential custody/graph permissions, C electrical
cutoff or D physical claim. **B stays OPEN / NO-GO; A/E1 and all original safety
limits remain unchanged by this work.**

## 8. Closure and preservation checks

Read-only postflight at 29 Dec 2026, 00:09 UTC confirms the Pi still selects
Wi-Fi, with the same boot and existing router state and zero firmware flags.
No owned probe/worker process, diagnostic container or temporary remote source
directory remains. No interface or persistent configuration was changed.

Of the 75 protected files hashed at the start, 66 still match byte for byte,
including all **63 E1 implementation/test/interface/script files** and both
historical E2/RCA bench JSON records. Nine existing documentation files changed
concurrently, including E1/safety and historical E2/RCA prose; this task did not
write or revert those changes. They are retained as observed, rather than
claiming a wholly unchanged working tree. This cycle does not recalculate,
delete or replace historical measurements or FAILs. Other tasks' staged and
unstaged work is preserved; no commit or push was made.

## 9. 29 December — typed E2 integration and directed F0–F3 cycle

The owner subsequently authorized implementation of the E2-only adapter and
disconnected gateway/stub. The [canonical integration report](turtle-duo-e2-authority-integration.md)
records the implementation, registered source revisions and limitations; the
[new aggregate](turtle-duo-e2-flow-bench-cycle2.json) retains 81 records, including
45 main cases, nine affected follow-ups and all earlier pilots/preparation or
interrupted attempts. This supersedes cycle 1's narrow missing-adapter blocker,
without changing any cycle-1 measurement or historical verdict.

The actual Pi/Mac path now exercises typed authenticated grants/permits,
paired clock maps, exclusive local IPC/PTY commands and the MCU/native virtual
watchdog subset. E1 code/launch guards remain unchanged. The main 45 cases have
32 finite scoped checks PASS and 13 FAIL / INCOMPLETE; those are not aggregate
flow acceptance. The follow-up has three startup-denial checks PASS and six
normal/parked controls FAIL / INCOMPLETE. All nine follow-up cases close cleanly.

F0 normal availability and full clock/replacement coverage, F1 timing, F2
confirmed completion/recovery and causal F3 required-range loss remain open.
The current Wi-Fi configuration produced candidate clock uncertainties above
50 ms and early conservative lease stops. One follow-up completed two seconds
and a planned stop, then failed its parked map; it is not promoted to overall
PASS. No E2 full acceptance matrix was repeated. **B stays OPEN / NO-GO**;
production trust, representative load/soak and C/D are unchanged. No actuator,
persistent configuration, commit or push was used.

The final v7 supervisor guard additionally denies its one virtual ARM when the
original trust deadline is expired or a gate/gateway fault is latched. Its
13/13 native and isolated-Linux regressions do not replace the versioned v5/v6
Pi/Mac evidence or qualify new timing.
