# Turtle Duo V1 — E2 typed authority and disconnected stub

**29 December 2026 (UTC) · Directed bench integration, not a released runtime.**

The owner authorized this E2-only adapter and directed F0–F3 validation under
[E2-FLOW-1](turtle-duo-e2-flow-review.md). The implementation removes the
cycle-1 missing-adapter prerequisite for this synthetic disconnected subset;
it does not accept its availability, deploy production authority or change
E1/A. **B stays OPEN / NO-GO; C/D remain unchanged.** All earlier E1/E2/RCA and
cycle-1 results, including every FAIL, retain their original scope and verdict.

## TL;DR

A typed E2 Pi/edge subset is implemented only with disconnected synthetic authority and numeric PTY/MCU stubs. The latest v10 continuation adds actual-platform timing and short local controls, but the six distributed normal controls remain unqualified; F3 has no new eligible injections and B remains OPEN / NO-GO. A retains its accepted isolated E1 scope; C/D and all robot verification remain open. No replacement architecture, timing bound or F3 criterion is selected.

Read the [latest continuation](#29-december-2026--v10-actual-pimac-timing-continuation) for current diagnostic disposition; the earlier records below retain their original results and access/coverage limits.

## Implementation and trust boundaries

[flow_authority.py](../../apps/turtle-duo-e2-lab/flow_authority.py) is a new E2
entry point. It imports the existing contract values, HMAC profile, credential
backend, clock mapping, Pi model, profile-2 MCU model/codec, timing helpers,
private IPC slot and atomic virtual latch. It neither edits E1 nor invokes its
guarded ROS/process launchers outside their supported environment. The E1
loopback-only guard remains intact. The E2 entry point separately requires
Linux, explicitly confirmed compute-only physical isolation, domain 188,
pinned Zenoh RMW and a synthetic session.

The local Pi supervisor creates a fresh Linux PTY, an anonymous atomic shared
page and four supervised children: ROS gate, exclusive serial gateway, MCU stub
and the unchanged compiled native virtual watchdog. It verifies that a second
PTY open fails. Only the gateway inherits the slave and only the stub the
master; other children close both. There is **no device-path parameter**, no
physical device opener, no network ARM service, no raw remote motor command and
no model/provider API. A single local fixture ARM edge is issued only after
serial HELLO/ACK and authenticated pairing/map readiness. Each finite case owns
one context; faults retire it permanently. Starting another predeclared case
creates a separate local fixture, not an automatic recovery of the old one.

The [synthetic caregiver gateway](../../apps/turtle-duo-e2-lab/flow_authority_edge.py)
runs in the existing Mac/Colima Jazzy image and uses the unchanged generated
`ExecutePrimitive`, `MotionPermit`, `PairSession`,
`AuthenticatedClockExchange`, `RequestStop`, `StopRequest`, `GetMotionState`
and `GetCapabilities` types. The Pi verifies original wrapped-only profile-1
grants/permits and a four-timestamp authenticated map with receiver-local t3;
no RTT/2, legacy-MAC fallback or received-timestamp renewal is used.
Compatibility hashes are diagnostics, not authorization.

The gateway owns its disposable synthetic signing credential. The Pi has its
own private reference store using the same random key but **local** monotonic
start/end times. Keys are transported through the authorized maintenance path
and process stdin, never argv, stdout or public results. Stores live only in
private temporary endpoint directories, expire after 600 seconds and are
removed after each case. This is neither production enrollment nor a selected
production keystore. Existing accounts, router, packages, VM profile and network
interfaces are unchanged. Service UID/graph ACL enforcement, hostile same-UID
readers, persistent boot/rollback policy and operational revocation distribution
remain unqualified.

The final entry point accepts only a private marked fixture under `/tmp`, with
its configuration inside that same fresh directory; an unmarked existing store
cannot be selected accidentally. The marker is a fixture guard, not protection
against an administrator or hostile same-UID principal.

## Original bounds and deliberately unsupported scope

Permit publication remains 20 Hz with the accepted BE1/volatile motion QoS,
100 ms DDS deadline, 250 ms lifespan and 150 ms liveliness setting. Application
validity still uses the original exact-boundary semantics: silence at most
150 ms, origin TTL at most 250 ms, authenticated clock RPC/map-age/uncertainty
bounds of 500/1000/50 ms, immutable goal/evidence/credential minima, local serial
lease/watchdog at most 150 ms, 5 ms conservative subtraction and unchanged
2.5/2.5 ms dispatch reserves. The existing stricter 20 ms challenge operating
window and 50 ms sender pacing remain. Skipped sender release slots are logged;
there are no catch-up bursts or nonzero retries.

The gate passes the immutable deadline through the original `ProcessWire`
encoding, a bounded private `LatestCommand` and an exact supervised PID/UID
`SO_PEERCRED` connection. The gateway checks it again immediately before the
actual PTY write. The MCU applies the unchanged parser, session, challenge,
lease and independent veto logic. Original STATE/RANGES acquisition ticks are
retained in the aligned synthetic Pi/MCU clock profile; a newer telemetry
receipt cannot refresh an old beam. This profile does not qualify real MCU
clock conversion, sonar acquisition or USB/UART behavior.

Only the synthetic forward profile with no required phone/model modality is
supported. Authenticated requests requiring a modality, turns, invalid bounds
or mismatched context are rejected; unsupported fields are never stripped.
F3 tests omission of required local RANGES. Real phones/models and complete
required-modality admission/loss coverage remain pending. The zero-count stub
also supplies no normal traveled-distance COMPLETE qualification.

The serial boundary is asynchronous. A typed cancel/stop can retire the local
grant and request inhibition while the action returns
**ABORTED / STATUS_UNKNOWN, stopped_confirmed=false**. A transport ACK or
numeric virtual cutoff is not physical stationary proof. Requested stop reason,
action outcome, shared latch edge and MCU lease observations are recorded
separately. A later old-context or newly signed old-epoch goal cannot restart.
The reference-style status receipt-age diagnostic is not an authenticated
origin-age proof; unimplemented diagnostic counters are outside this subset.
Qualification uses receiver trace timestamps, the original mapped origin and
its uncertainty, including validation work, rather than those status counters.
A Pi-valid arrival after an independent numeric cutoff is counted separately
and cannot be presented as useful output or a resumed context.

## Registered method and provenance

The [registered profile](turtle-duo-e2-authority-profile.json) freezes the main
v5 source and fifteen directed conditions, three fresh cases each, plus a
separately registered v6 affected follow-up. These
short controls are distinct from the original E2 acceptance matrix. Normal
controls offer a two-second window followed by a planned typed stop; fault
cases first require 250 ms continuously positive numeric output. Failed
admission/positive controls remain unsuccessful cases, not warm-up exclusions
or qualified injections. Neither short passing controls nor safe fault stops
satisfy the three five-minute windows, ten eligible S05 repetitions, resource
qualification or representative one-hour soak.

A bounded E2-only readiness observation informs the edge that the local
supervisor has seen that 250 ms control. It does not sign, renew or authorize
anything; qualification still requires the actual positive control and causal
receiver effect. Bounded buffered records capture publication, validation,
original effective deadlines, control iterations, dispatch/enqueue, actual
write entry/return, MCU processing/lease, retirement and restoration. Each
Python role caps its buffer at 20,000 records and reports overflow; the native
watchdog retains fixed atomic cells. The observer cost
is not separately qualified by these instrumented runs.

Both endpoints independently compile the existing IDL in temporary workspaces.
Their **57 generated type hashes**, package version and default-CDR manifests
match. The observed actual `MotionPermit` CDR size is **228 bytes**; it is not
the old 40-byte diagnostic payload. The current Pi and Mac remain on Wi-Fi.
The resumed-session preflight confirmed the same Pi boot/router state, route
and zero firmware flags. No reboot or interface change was performed.

The [cycle-2 aggregate](turtle-duo-e2-flow-bench-cycle2.json) retains all pilots,
source revisions, preparation failures and final measured cells. Exact
invocations, endpoints, disposable bootstrap material and raw stdout/stderr are
kept private. Only sanitized source/type hashes, configuration, counts and
measurement summaries are public.

## Findings and coverage limits

Initial preparation exposed an omitted isolation marker required by the native
virtual-watchdog executable; the E2 watchdog child now sets that marker without
changing the executable or E1 guard. A later pilot exposed an E2 test-client
mix-up between serial and ROS state-number conventions; the client now uses
the generated ROS enum constants. Those failures remain in the aggregate.
The temporary container also expired during the long session pause; the failed
preparation is retained separately, and the same image/types were rechecked
when creating a replacement temporary container.

The actual integrated path has demonstrated mutual pairing, authenticated
mapping, typed grant admission, live permit verification, exclusive PTY command
transport and positive numeric output. It has also demonstrated unsuccessful
normal controls: a conservative MCU lease can expire before a next useful
command, followed by invalid local telemetry and Pi retirement. Such a case is
a **new availability FAIL**, even when incoming permits are individually valid
and retirement/replay denial work. It is not converted into fault-test success.
Internal RMW queues, hypervisor scheduling and RF packet loss are not uniquely
identified by those endpoint traces.

A real one-byte partial PTY write has exercised parser/lease protection and
retirement without nonzero retry. The blocked-writer condition deliberately
holds original bytes through their original expiry; it is a synthetic writer
stall, not a measured kernel-EAGAIN experiment. RANGES omission only qualifies
F3 loss handling if the receiver actually reaches the required-evidence veto;
a preceding incidental serial/lease stop is insufficient. Similarly, clock
corruption needs actual receipt/rejection and cannot replace full clock-a2
causal-route qualification.

Production trust/privileges, full boot/reconnect orders, complete S05 causal
counts, required phone/model modalities, normal completion and concurrent F4
load remain open. No electrical cutoff, physical stop, actual actuator,
purchase, persistent configuration change, commit or push follows from this
work. The next campaign must target the observed remaining limitation rather
than repeat the entire acceptance matrix.

## Executed directed results

The main registered **v5 series completed 45/45 planned cases**: fifteen
conditions, three fresh cases each. It supplied 40 actual goal admissions and
36 successful 250 ms positive controls across 42 motion-fixture attempts;
three additional cases deliberately remained unarmed. Two startup failures
prevented admission. Forty-three cases have complete clean process/observer
provenance; two retain the initial map-fault/telemetry-backpressure cascade.
No observed buffer overflow is reported in complete cases.

The following PASS counts refer only to each aggregate's stated **finite
functional predicate**, not acceptance of a flow, a complete S05 causal campaign
or B. Every other case remains FAIL / INCOMPLETE with its denominator intact.

| v5 directed condition | Finite checks PASS / planned | Material limitation |
| --- | --- | --- |
| Two-second normal control and planned stop | 0 / 3 | Startup or unexpected lease/telemetry retirement; no qualified normal window. |
| Typed action cancel | 2 / 3 | One pre-injection positive control failed; results remain unconfirmed. |
| Typed stop service, including duplicate request | 3 / 3 | Local retirement plus single unknown terminal, not physical stop proof. |
| Typed stop topic | 2 / 3 | One startup failure. |
| Permit pause and restoration | 2 / 3 | One run retired on clock validation instead; not a qualified pause effect. |
| Bad permit MAC | 2 / 3 | One positive control failed. |
| Replayed signed permit | 3 / 3 | Non-renewal observed; saved first permit is also old, so this is not isolated fresh-age anti-replay conformance. |
| Authenticated stale origin | 3 / 3 | Finite expiry/non-renewal and old-context denial only. |
| Authenticated wrong goal context | 3 / 3 | One context field varied, not the complete identity-negative corpus. |
| Tampered clock response | 2 / 3 | One positive control failed; full clock-a2 route proof remains open. |
| Actual one-byte partial PTY write | 3 / 3 | Numeric cutoff 48.14–51.67 ms after local injection; no electrical guarantee. |
| Writer held through original expiry | 2 / 3 | Numeric cutoff 39.90–46.21 ms; one positive control failed; synthetic hold. |
| Local ephemeral credential revocation | 3 / 3 | Numeric cutoff 14.59–30.58 ms; production propagation unqualified. |
| Required RANGES omission | 0 / 3 | Earlier serial/clock stops prevent proof of the required beam-expiry causal chain. |
| Fresh authenticated parked fixture | 2 / 3 | One later map failure; new roles/stores, not full same-Pi operational replacement. |

Thus **32/45 finite checks pass**, with no aggregate flow/B PASS. In admitted
retired cases, both the original goal bytes and newly signed old-epoch requests
were denied. Restored traffic did not rearm the retired virtual latch. These
observations do not qualify a newly authorized same-Pi replacement under all
boot/reconnect orders.

The targeted **v6 follow-up completed 9/9 cases**, with all 36 Pi-side children
and nine edge processes exiting cleanly, complete observer records and no
buffer overflow. The three deliberately corrupted first-clock cases reject map
installation and signed unarmed goals without ARM or positive output, then
close cleanly. They pass their startup-denial predicate; they are not S05
positive-control fault repetitions.

The three further normal controls and three parked controls remain
**FAIL / INCOMPLETE** under their complete registered predicates. One normal
case visibly completes its offered two seconds and planned typed stop, then
loses its map while parked; that observation is retained separately from its
failed overall scoped predicate. Candidate uncertainties of **51.435, 57.522,
84.900 and 138.454 ms** exceed the unchanged 50 ms map limit. The rejection is
therefore demonstrated in these four v6 cells, without asserting a physical
clock jump or uniquely attributing the RPC delay to Wi-Fi versus Colima.
The earlier adapter label “clock discontinuity” covered several map-validation
failures; v6 records the candidate and uses the broader accurate label.

Ten new boundary/evidence regressions pass on native macOS and the existing
Linux image, including a post-codec sampling regression that preserves the
original lease and evidence checks that refuse incidental sensor stops or
missing positive controls. No E1 test or source is edited. A final guard-only
**v7** change checks the still-live original trust deadline and gate/gateway
fault flags before the one local virtual ARM. Three additional boundary
regressions bring the final suite to **13/13 on native macOS and isolated Linux**.
No Pi/Mac timing window was rerun for v7, and v5/v6 measurements remain tied
to their original hashes; v7 has no new availability qualification.

In total the public
aggregate retains **81 records**: 45 main cases, nine affected follow-ups and
27 earlier pilot/preparation/interrupted attempts. The interrupted case has
unknown exit/observer evidence and cannot qualify. Earlier records are not
silently dropped or relabeled.

## Closure, preservation and next work

Postflight at 09:40 UTC confirms the same Pi boot, Wi-Fi route, router state
and zero firmware flags. No owned remote runtime remains. The temporary source,
compiled interfaces, synthetic stores and container have been removed.
Of 72 protected records hashed at task start, 71 remain byte-identical,
including **all 63 E1 implementation/test/interface/script files** and all three
prior E2/RCA/cycle-1 bench JSON files. The existing safety document changed
concurrently; this task did not write or revert it. Its concurrent changes and
all unrelated staged/unstaged work are preserved. No commit or push was made.

The new adapter is implemented for this disconnected subset. **F0 normal
availability, complete F1 timing, F2 confirmed completion/recovery and causal F3
loss qualification remain open.** The next useful measurements isolate
clock-RPC phase/uncertainty and command-release/lease timing, with a successful
sustained control before interpreting F3 loss. A native Mac caregiver gateway
feeding a bounded authenticated Pi ROS adapter is a zero-purchase candidate
for later review; this cycle selects no replacement transport or authority
placement and changes no host-permit requirement. The full acceptance matrix
has no technical justification to restart while these short normal controls
and production-security prerequisites remain unresolved.

## 29 December 2026 — Authority timing diagnosis after v7

**B remains OPEN / NO-GO.** The [timing aggregate](turtle-duo-e2-authority-timing-20261229.json)
separates historical Pi/Mac measurements from new macOS tests. The only
integrated measurements used here are **v5 and v6**. No new Pi/Mac or isolated
Linux run was possible for v7–v10. The owner reconfirmed physical isolation,
ventilation, compute-only power and bench LAN authorization. The current
execution environment denied access to the existing Docker socket, local
route query and SSH connection to the recorded bench address. Local name
resolution also failed. No command ran on the Pi. The current route, image,
boot, firmware flags and router state remain unverified. No interface,
deployment, account, persistent setting, image or E1 file was changed.

### Evidence and clocks

The [offline join](../../apps/turtle-duo-e2-lab/authority_timing.py) uses the
three v5 normal and three v5 required-RANGES cases plus all nine v6 follow-ups.
It checks revision hashes against cycle 2 and reconciles each finite verdict
and write count. These 15 cases are a subset of the previous 45 + 9. Fourteen
have clean provenance. The v5 startup failure remains incomplete. The four
buffered roles reported zero losses in each case, with record counts checked.
This does not measure observer cost or prove lossless middleware. The 63 E1
implementation, test and interface files matched the previous source manifest.
All 150 selected private capture files remained unchanged.

For each of 34 clock requests, the join matches the edge reply by echoed t0.
There were 25 installations, three deliberate startup authentication denials,
two v5 map rejections without candidate records and four v6 uncertainty
rejections. On v6, t1 is the callback entry and t3 the Pi observation. The
stored offset and error recover t2 exactly by subtracting
`offset + error − 1 ms` from t3. This is the signed protocol timestamp
sampled **before** response authentication/serialization completes. On v5
installed maps, the integer half-width gives two possible adjacent t2 values.
Missing rejected v5 candidates stay unresolved.

The profile computes initial uncertainty as 1 ms plus half the interval
`(t3 − t0) − (t2 − t1)`, rounded up to whole ns. All four v6 candidates
below independently exceed 50 ms, despite RPC durations below 500 ms.
The preceding map was still within its own time and uncertainty bounds.
Rejection invalidates trust immediately. Remaining time is diagnostic only.

| v6 case | RPC ms | Candidate ±ms | Previous map ms left at fault log | t0 to callback entry ms | t2 to t3 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal 1, after stop | 113.067 | 57.522 | 382.501 | 90.632–110.582 | 2.462–22.413 |
| Parked 1 | 100.893 | 51.435 | 394.332 | 81.697–100.869 | 0–19.172 |
| Parked 2 | 274.932 | 138.454 | 220.679 | 254.505–274.908 | 0–20.403 |
| Parked 3 | 167.828 | 84.900 | 328.632 | 147.214–167.799 | 0–20.585 |

These are conditional intervals using the preceding map's offset and error
grown through t3 at the reference 100 ppm allowance, intersected with
nonnegative request/response durations. No physical clock accuracy is
assumed beyond that hypothesis. Time from t0 to the Pi request log was
1.976–2.233 ms, t1 to t2 was 0.022–0.029 ms, and t2 to the edge reply log
was 0.488–0.731 ms. The delay concentrates before callback entry under this
model. Client work, routing, queues and callback scheduling are still mixed.
Neither a physical clock step nor a specific Wi-Fi, VM or Pi cause follows.
In normal 2 and 3 of v6, later CLOCK_INVALID calls instead follow the last
installed map's age limit with no active grant. They did not initiate the cut.

### Which deadline actually bound the command?

The join associates each accepted permit with its original publication,
entry, validation and mapped TTL, retaining the clock error increase through
validation. It uses the map current at command time for trust and the
**original** permit deadline for authorization. The short cases cannot reach
the 600 s synthetic credential lifetime. They retain the actual selected
minimum recorded by the gate. Across this subset, 151 publications have 146
receiver callbacks and 121 accepted permits, including post-cut observations.
Unmatched publications do not locate loss. There were no logged generator
slot misses.

For 111/111 REGISTER or COMMAND writes the reconstructed minimum equals the
recorded bound. STATE/snapshot tied at the acquisition tick plus 98 ms in
100 cases, valid-permit silence bound seven, and required beams bound four.
No mapped origin TTL, map or goal deadline was the first minimum in these
writes. Eight dispatch deferrals generated no write. The smallest measured
slack at enqueue was 0.811 ms and at the gateway's original IPC deadline
check 1.905 ms. The MCU accepted 108 writes and the gate applied 107 ACKs.

For control time C and selected bound D, the payload carries the smaller of
150 ms and the whole milliseconds left in D − C − 5 ms, rounded down.
The stub adds this duration to the **original challenge issue time**.
Every accepted lease matched this reconstruction. A newer permit cannot
rewrite bytes in flight or an installed lease. The table gives slack at the
earliest next sender release, before any next encoding or delivery work.

| Historical normal | First limiting event | Result |
| --- | --- | --- |
| v5 #1 | Startup map rejection, then backpressure | No admission. Exact candidate unavailable. |
| v5 #2 | Permit 15 published without observed callback, valid gap 129.011 ms | Seq 16 carried 46 ms, leaving 38.709 ms at control and −11.291 ms at next release. Permit 16 validated 9.139 ms before cutoff. SENSOR_UNKNOWN followed cutoff by 12.403 ms. |
| v5 #3 | Permit 12 published without observed callback, valid gap 143.582 ms | Seq 14 carried 13 ms, leaving 5.686 ms and −44.314 ms respectively. Only 0.333 ms remained at the processed log. ACK was inapplicable. Next valid permit followed cutoff. |
| v6 #1 | Planned GREEN_STOP, later parked map rejection | 2.000860 s offered from first send, stop accepted, 35/35 serial writes accepted including registration. Gate fault logged 208.558 ms after cutoff. Global FAIL. |
| v6 #2 | Two deferrals on the same challenge, first check 0.342 ms late for dispatch | Replacement control began with 0.147 ms of prior lease left. MCU decision came 4.177 ms after expiry. No 250 ms control. |
| v6 #3 | Permit 17 published without observed callback, valid gap 122.132 ms | Seq 19 had 49.062 ms of authority, 44 ms encoded and an 8.157 ms old challenge. Only 35.843 ms remained at control, −14.157 ms at next release. Permit 18 validated 15.605 ms before cutoff. |

Thus **0/6 complete historical normal controls qualify**. One completed offer
does not establish two seconds of uninterrupted positive numeric output.
The aggregate preserves command-relative control, selection, enqueue, write,
processing, ACK and lease margins. Historical callback-to-validation includes
conversion and authentication. Selection-to-enqueue includes codec work.
Queue delivery and slot checks are combined in the earlier traces. A v5
processed log follows the decision and cannot timestamp it exactly. Numeric
cutoff is recorded after the virtual latch clears. None of these timestamps
measure physical stopping.

### RANGES and the write boundary

No new F3 injection was attempted. In v5 #1 cutoff preceded the first logged
omission by 2.155 ms. The last lease was silence-bound. In #2 and #3 actual
omissions occurred and the original beam ticks plus 298 ms constrained the
last accepted command. Cutoff still preceded that evidence deadline by
10.447 and 10.765 ms. Both first active retirements were SERIAL_LOSS.
A shortened lease explains a dependency on the beams, but **0/3** demonstrate
the requested evidence-expiry veto.

Both final rejected commands (seq 12) exposed a separate E2 gateway defect.
At the pre-write check, IPC slack was +6.821 and +4.317 ms, while the
challenge-anchored encoded lease was already late by 0.360 and 4.849 ms.
These were real stale write attempts. Neither renewed the MCU. Suppressing
them cannot recover the preceding lease or qualify F3.

### Corrections and controlled local experiments

Frozen manifests, SHA-256 values, individual attempts, preparation failures
and results are in the aggregate. The [boundary probes](../../apps/turtle-duo-e2-lab/test_authority_timing.py)
ran sequentially on macOS with Python 3.12.16 and scripted integer clocks.
Each input was repeated three times. The second input order was reversed in
the v9/v10 comparisons. Repetitions test determinism, with no statistical
claim about OS jitter. The tests use in-memory fixtures, including real
profile authentication and codec functions for the permit comparison.
No graph, hardware, ROS availability or electrical qualification is implied.

| Revision | Isolated result | Change or observation |
| --- | --- | --- |
| v7 | 13/13 existing regressions | When the shared fault read crossed the IPC deadline the write probe still attempted 3/3 writes at equality and 3/3 at +1 ns. No evidence assigns the earlier normal failures to this race. |
| v8 | 15/15 | Sample after that read. At −1 ns all three write, at equality and +1 ns all six inhibit. |
| v9 | 18/18 | Added bounded observations for verification, original minima, RPC phases/rejection, slot delivery and MCU state. Separate encoded-expiry probe with IPC still live reproduced 12/12 invalid write attempts over REGISTER and COMMAND at equality and +1 ns. |
| v10 | 20/20 | Check the current validated serial challenge and original encoded lease/goal alongside the unchanged IPC deadline in the aligned stub. Consume the challenge once. All 12 invalid attempts inhibited, 6/6 just-before controls wrote. A replaced counter also inhibits. |

The new gateway guard is exclusive to the aligned synthetic fixture. It
preserves the original 5 ms deduction, 2.5/2.5 ms dispatch split, 20 ms
challenge, 50/45 ms pacing, watchdog and independent MCU checks. A process
can still stall after a clock sample. Observer overhead is unmeasured.

Two single-variable comparisons agreed in both v9 and v10.

- With signed permit origins at 0/50/100 ms, shifting only the second
  validation from 90 to 120 ms moved it across the 100 ms control. All three
  permits validated in both arms. Lease time left fell from 77 to 37 ms.
  Output remained positive at the next release in 3/3 early cases and
  expired in 3/3 late cases, despite the second permit arriving before cutoff.
- Holding response duration at 10 ms and validation 1 ms after t3, request
  legs of 87/88/89 ms produced initial errors of 49.5/50/50.5 ms. The first
  installed 3/3. Both others failed 3/3 each. Even exactly 50 ms at t3 grows
  beyond the ceiling before validation. Prior time remaining was 395–397 ms.

### Next minimum experiment

Verify current isolation, route, host and Pi preflight, existing image and
both generated manifests. Freeze those observations with the v10 sources.
Run **three fresh sequential normal cases** with the original profile,
including the 1.5 s post-cutoff observation, full terminal, denial, trust,
process and observer checks. Distinguish a parked clock failure from an
active loss. Only after repeatable eligible controls should a fresh matched
RANGES omission be attempted. Require actual omission, original last beam
expiry and the corresponding veto without an intervening stop. Preserve
any earlier lease or gateway inhibition as a failed causal attempt. No
replacement gateway architecture, transport or QoS is selected. E1/A, C/D,
the historical verdicts and the full acceptance matrix remain unchanged.

## 29 December 2026 — v10 actual Pi/Mac timing continuation

**Measured 22:58–23:05 UTC; closed 23:09 UTC (30 December locally).
B remains OPEN / NO-GO.** The owner authorized this immediate compute-only,
ventilated, physically disconnected campaign. The
[new independent aggregate](turtle-duo-e2-authority-timing-v10-20261229.json)
retains all twelve new cases, original finite verdicts, corrected evaluations,
relative command/permit/clock sequences, source hashes and preparation failures.
It does not overwrite the earlier timing or cycle-2 aggregates. E1/A remains
accepted only for its isolated reference profile; C/D and every original limit
are unchanged. No full acceptance matrix was repeated.

### Verified preparation and provenance

Initial sandbox probes denied Docker access, misreported Colima as unavailable
and could not resolve the maintenance name. Explicit CLI escalation established
working Docker, running Colima and authorized SSH. These attempts are retained;
no daemon, interface or router was restarted to obtain access. The existing
ARM64 Jazzy image and repository digest match
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`.
Every launch used `--pull=never`; no download or installation occurred.

Read-only preflight verified **Pi Wi-Fi and Mac Wi-Fi**, including the Pi reply
route and the container's virtual Ethernet/NAT route to the Mac. No Ethernet
connection was assumed or interface modified. The existing Pi router was active
with restart count zero. Pi temperature was 36.5°C, MemAvailable 1,454,484 KiB,
free storage 23,224,066,048 bytes and firmware flags zero. These snapshots are
not continuous resource or electrical qualification. ROS Base 0.11.0, rclpy
7.1.13 and rmw_zenoh 0.2.13 package builds match between Pi and image. Native
regressions used Python 3.12.16; Linux used Python 3.12.3. macOS was 27.3.1;
the Colima/container kernel was 6.8.0-117-generic.

The eight registered v10 source hashes match the preceding timing aggregate.
Sources/configuration were frozen before execution. The runtime adapter hash is
`0ee89bdd643097f1d5ad4ae58c8cdbff4b4ac6386fd22d7d54c1a594b0253f03`.
The original **20/20 regressions PASS independently on macOS and Linux**.
Both endpoints compiled IDL independently in temporary workspaces: all **57
generated hashes**, package 1.1.0 and default CDR manifests match, with interface
hash `de980d8bdc6334a295eb6b8064e27115e75b4ca3e66e3641d2288ad45c0c9796`.
Actual populated permits remain 228 bytes. Both endpoints also passed three
explicit isolation-guard denials and a fresh PTY second-open exclusion check.
No physical serial device was opened.

Every case had new synthetic identities, disposable credentials and fresh PTY;
there was no retry, rearm or new goal within a case. The profile retained 20 Hz
permits, 150 ms silence, 250 ms TTL, all clock/evidence/challenge/dispatch/pacing
bounds, a two-second offered window and 1.5-second post-cutoff observation.
The first three distributed controls failed. Three Pi-Pi and three Linux-Linux
controls then changed execution placement while preserving v10 and its contracts.
The Linux-local router was temporary and loopback-only. A prospectively recorded
three-case return to the original distributed condition (A2) checked the temporal
block confound. All six distributed attempts remain in the denominator; this is
not a favorable-sample retry. Local placement changes the whole execution path,
including OS/interpreter location, and cannot isolate one radio or VM mechanism.

### Results by phase

All **12/12** cases admitted the synthetic goal, qualified 250 ms continuously
positive numeric output, received an ABORTED/STATUS_UNKNOWN terminal with
`stopped_confirmed=false`, denied old goal bytes and freshly signed old-epoch
goals, and retained a cleared latch without rearm. All 48 Pi-side-role processes
and twelve caregiver processes exited 0; all 48 bounded observer buffers reported
zero loss. Numeric cutoff remains software evidence, not physical rest.

| Condition / repetition | Approximate useful numeric duration, ms | Two-second offer completed | Planned stop before numeric cutoff | Overall short control |
| --- | ---: | --- | --- | --- |
| Pi/Mac A1 / 1 | 768.625–771.610 | No | No | FAIL |
| Pi/Mac A1 / 2 | 1658.344–1660.916 | No | No | FAIL |
| Pi/Mac A1 / 3 | 528.034–531.077 | No | No | FAIL |
| Pi-Pi / 1–3 | 1908.144–1917.801, range of brackets | All three | All three | 3/3 PASS |
| Linux-Linux / 1–3 | 1943.737–1946.647, range of brackets | All three | All three | 3/3 PASS |
| Pi/Mac A2 / 1 | 824.959–828.110 | No | No | FAIL |
| Pi/Mac A2 / 2 | 1856.101–1860.061 | No | No | FAIL |
| Pi/Mac A2 / 3 | 1911.289–1913.996 | Yes, 2000.951 ms | No: cutoff 7.169 ms earlier | FAIL; original finite evaluator reported PASS |

Useful-duration brackets use the first positive MCU command decision and the
supervisor's 250 ms qualification sample relative to cutoff. The exact first
effective-latch timestamp was not recorded. They are approximate sampled software
bounds, not calibrated timing uncertainty, physical motion or a claim that two
seconds offered means two seconds of positive output. Registration never moves.

The final shutdown sample followed cutoff by **1500.870–1503.861 ms** in every
case. No new map rejection, output restart or active-context revival was observed
during that interval. Pi-Pi repetition 2 additionally logs `gateway closed` during
coordinated teardown, after the complete post-cutoff observation. The gate catches
it and exits 0; it is retained as a shutdown limitation, not silently called an
active clock failure. Local PASS counts describe the finite predicate and process
exits, not exception-free handling of every shutdown interleaving.

### Demonstrated limiting sequence

The new analyzer reconstructs **369/369 dispatches and writes**, 367 accepted MCU
commands and two rejected replacements. Snapshot/STATE ties bind 360 writes;
permit silence binds nine. No original deadline was extended. No integrated
`write_denied` event occurred, so this campaign does not measure an availability
benefit from the v10 write guards. Every accepted lease matches the original
challenge plus the encoded whole-millisecond duration.
The gate applied 365 command ACKs. Two further accepted-command ACKs arrived
after planned local retirement and were correctly left unapplied; the aggregate
keeps acceptance, ACK observation and ACK application separate. Each case has
exactly one recorded gate terminal and one observed ABORTED action result.

All six distributed cutoffs followed a **permit-silence-bound accepted lease**.
The following values are relative to that last accepted command's control sample.
Positive arrival margins mean the next valid permit arrived before the lease,
not that the previous command could be rewritten.

| Distributed case | Encoded lease, ms | Lease left at control, ms | Lease margin at earliest next 50 ms release, ms | Next valid permit before lease, ms |
| --- | ---: | ---: | ---: | ---: |
| A1 / 1 | 53 | 47.161 | −2.839 | 28.818 |
| A1 / 2 | 30 | 26.041 | −23.959 | −0.395 |
| A1 / 3 | 29 | 23.979 | −26.021 | −7.047 |
| A2 / 1 | 46 | 37.736 | −12.264 | 0.328 |
| A2 / 2 | 61 | 51.667 | +1.667 | 23.550 |
| A2 / 3 | 57 | 50.374 | +0.374 | 44.382 |

The first four leases cannot reach even the next permitted sender release.
In A2/2 and A2/3 the actual next controls occurred 57.745 and 55.726 ms later,
after the prior leases had expired; the MCU rejects both replacements.
A1/1 directly confirms that a permit validated **28.818 ms before the installed
lease expires cannot modify that lease or bypass sender pacing**. The first
later valid-permit gaps in these sequences are 93.222–146.362 ms, all below
150 ms. Satisfying a valid-silence maximum alone is therefore insufficient for
uninterrupted numerical output under the conservative original lease arithmetic.

Numeric cutoff follows the reconstructed lease by 0.554–3.029 ms in these six
instrumented cases. First active Pi retirement follows cutoff by 7.169–53.658 ms:
four SENSOR_UNKNOWN, one SERIAL_LOSS and, in A2/3, a later GREEN_STOP that masks
the earlier numeric loss in the old aggregate predicate. Missing publication-to-
callback matches remain missing observations, not proven RF packet loss. Current
traces locate this availability mechanism without assigning it uniquely to
Wi-Fi, Colima, Zenoh queues, executor dispatch or OS scheduling.

Across all twelve cases there are **59 clock requests, 58 installed maps, zero
observed rejected candidates and one unfinished request at finite local closure**.
The latter is not counted as rejection. Distributed initial uncertainties range
up to 13.580 ms. The aggregate retains t0/t1/t2/t3, request preparation/call/return,
callback entry/reply, response readiness/verification/check, expanded uncertainty,
previous-map expiry and conditional phase intervals. These short runs do not
reproduce or resolve the four historical v6 uncertainty rejections; their original
FAILs and the earlier attribution limit remain intact.

### E2 analysis correction and unchanged runtime

A2/3 demonstrates an **E2 evaluator defect**: the old normal predicate accepted
`normal_window_completed` and a later GREEN_STOP without requiring that the stop
precede numeric cutoff. Its original finite PASS remains stored. The corrected
[aggregator](../../apps/turtle-duo-e2-lab/summarize_flow_authority.py), registered
as **analysis-v11**, requires an accepted planned stop, stop-before-cutoff and
no restart. This applies the existing no-unexpected-cutoff requirement; it does
not change acceptance criteria, E1 or any runtime timing bound. The corrected
result is **0/6 eligible distributed controls**; all six local controls retain PASS.
Only analysis was changed, so the same frozen captures were reevaluated; no
measurement is attributed to a v11 runtime.

[authority_campaign.py](../../apps/turtle-duo-e2-lab/authority_campaign.py) adds
read-only reconstruction of denied or absent stages without inventing write,
processing or ACK success. The historical analyzer and aggregates remain intact.
New absence/order regressions plus the retained suite pass **25/25 on macOS and
25/25 in the existing Linux image**. A failed analysis-only archive extraction
tried to restore ownership unavailable under `cap-drop ALL`; a fresh copy using
`--no-same-owner` passed. A prior private byte-compilation check also failed at
the sandbox's external cache boundary before execution. Both attempts remain
recorded; neither supplied runtime measurements or changed container privileges.
An analysis-only assertion initially required every MCU acceptance to have an
applied ACK. The two legitimate post-retirement ACKs disproved that assumption;
the failed check is retained and actual counts are used without altering traces.

### F3, disposition and next minimum experiment

**New F3 injections: 0. NOT RUN / NOT ELIGIBLE.** Local controls do not substitute
for repeatable distributed controls. Historical causal F3 stays **0/3**. For a
beam-bound deadline D, control time C and original challenge I ≤ C, the accepted
lease obeys `L = I + floor((D − C − 5 ms)/1 ms) × 1 ms`, capped further by other
limits. Hence `L ≤ D − 5 ms − (C − I)`: preventive lease expiry can precede the
required evidence veto. This matches the earlier beam-bound traces, whose
cutoffs preceded D by 10.447/10.765 ms. It does not turn a preceding serial loss
into the corresponding sensor veto or qualify an unexecuted omission. Any future
proposal to accept a preventive-expiry F3 route requires the owner's decision;
no replacement criterion is selected here.

The current distributed configuration remains unqualified for useful sustained
authority. Local controls show that the unchanged contracts can complete this
short offered window; they do not prove that the distributed architecture is
fundamentally impossible or that a native Mac gateway would solve the tails.
**Real Pi/Mac timing evidence now exists for v5, v6 and v10; v7–v9 still have no
integrated timing windows.** The write guards retain local boundary proof but
have no measured availability cure. The analysis correction removes one false
PASS; it changes no output behavior.

The next minimum diagnostic is a bounded paired readiness/dispatch trace at the
existing Mac ROS participant and Pi receiver around the missing permit callbacks,
with the same BE1 profile and source rate, three repetitions and no authority
policy change. It must distinguish publication return, subscription readiness
and callback entry before assigning queue loss or planning a replacement. A
native Mac caregiver gateway remains a separate owner-review candidate: the
concrete change would move only synthetic signing/publication off the VM and
feed an authenticated Pi ingress that preserves the exact original envelopes,
deadlines and typed ROS gate. It is **not selected or implemented** by this
campaign. Full B still needs production trust/recovery, representative resources,
long windows and soak; no short result supplies those gates.

Postflight verified the same Pi boot/router, both Wi-Fi routes and zero flags;
Pi temperature was 35.0°C. No campaign process, temporary Pi source/store tree,
loopback router or container remains. The image is unchanged. All **63 E1
implementation/test/interface/script files**, both E1 readmes, 150 historical
private captures and the five historical bench aggregates match their preserved
hashes. Unrelated staged/unstaged changes were not reverted. No actuator, motion,
purchase, provisioning, persistent configuration change, commit or push occurred.
Three private translated documentation files changed concurrently and were
preserved; this campaign neither wrote nor reverted them.

## 30 December 2026 — Three v10 readiness and dispatch traces

**Three cases executed sequentially, 00:00–00:01 UTC; postflight completed
00:02 UTC. B remains OPEN / NO-GO.** This is the specifically authorized
readiness diagnostic, recorded as **v10 + observer**, not an acceptance
campaign or an uninstrumented v10 comparison. The
[independent sanitized aggregate](turtle-duo-e2-readiness-v10-20261230.json)
contains every publication, callback/validation, sampled readiness state,
dispatch/take observation, original authority minimum, serial command and
lease sequence for all three attempts. Complete captures remain private.
There were exactly three fresh synthetic contexts, no retry, local-placement
comparison, F3 injection, new load or functional runtime correction.

### Frozen configuration and preparation

The owner reconfirmed compute-only power, ventilation and absence of ESP,
actuator serial and traction before the first SSH access. The existing image
remains ARM64 Jazzy with image/repository digest
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`;
launches used `--pull=never`. The actual selected Pi and Mac routes were
captured before and after execution. Pi Wi-Fi was UP and Ethernet DOWN;
the container used virtual Ethernet/NAT to the Mac's selected interface.
Authorized hardware-port inspection subsequently confirmed that Mac interface
as Wi-Fi. No interface, router, package, configuration or priority changed.
Preflight found the Pi router active with zero restarts, 35.0°C, zero firmware
flags, 1,459,952 KiB MemAvailable and 23,224,102,912 bytes free storage.
Versions, interface states and image provenance are retained in the aggregate;
these snapshots are not a resource soak or electrical qualification.

The unchanged runtime v10 sources match their registered hashes. The adapter
remains `0ee89bdd643097f1d5ad4ae58c8cdbff4b4ac6386fd22d7d54c1a594b0253f03`.
The separate analysis-v11 hashes, including the corrected normal-control
aggregator, also match. Historical v10 manifests retain the older evaluator
hash for provenance; it was **not** selected for this campaign. The current
observer, offline analysis and tests have their own hashes. The 93-file
source snapshot, profile, three cases, event definitions, record bounds and
INCOMPLETE causes were frozen before measurement. A pre-measurement
output-only amendment emits one complete record per write at closure;
both observer hashes are retained. The final deployed hashes were verified
at both endpoints before launching the cases.

Both endpoints independently built matching manifests: 57 generated hashes,
package 1.1.0 and interface hash
`de980d8bdc6334a295eb6b8064e27115e75b4ca3e66e3641d2288ad45c0c9796`.
Actual populated permits remain 228 bytes. Three negative isolation guards
and second-open PTY exclusion passed at each endpoint. Both also verified
installation/removal of the observational hooks against the same installed
executor source hash
`c0c62cf17fa30fd62330e04bcb6bf8d8e032c202bc87f5a2c09ffbfe696ed429`.
The unchanged historical **25/25 native and Linux regressions were reused**.
Nine new observer/analysis checks pass on each platform; already completed
checks were not repeated after the owner's instruction. The closure amendment
received its one new affected test on each platform.

Preparation failures are retained: a sandboxed Docker extraction; an initial
observer test whose error fixture needed a pointer; a rejected test-output
redirection; and an auxiliary Mac hardware-port query that printed an
authorization error despite exit 0. Its additional Wi-Fi-classification
assertion failed, but the next separate orchestration call still launched
the authorized cases. Source, type, guard and hook checks had already passed;
hardware-port classification was completed with explicit escalation after
launch. This sequencing deviation is recorded rather than presented as a
successful pre-measurement classification. An offline query syntax error and
an initially overbroad preservation assertion are also retained. None is a
discarded runtime attempt or a replacement for a failed control.

### Meaning and limits of the events

[readiness_observer.py](../../apps/turtle-duo-e2-lab/readiness_observer.py)
uses CPython 3.12 local monitoring events to read existing frames. It does
not replace the executor, callback, callback group, subscription or publisher,
and adds no spin, readiness query, take or drain. The original gate function
executes inside an observational launcher. Original authenticated creation
and t0–t3 samples retain their meanings. ROS 2/Zenoh, BE1/volatile and every
QoS parameter, 20 Hz permits, 150 ms silence, 250 ms TTL, original clock,
evidence, credential, challenge, dispatch, pacing and watchdog limits remain.

| Stage | Evidence and interpretation frozen before measurement |
| --- | --- |
| Expected release → emitter entry | Original scheduled release and direct entry hook in nested `send`. The emitter is a polling loop: an emitter timer callback and OS wakeup are **NO OBSERVABLE**. |
| Creation → publish | Original authenticated creation, original external publish call/return, and direct Python publish-body entry/return. Return does not establish wire transmission or delivery. |
| Subscription readiness | Direct local sample immediately after the executor's existing `get_ready_entities('subscription')` result. It identifies the original subscription, **not a sequence**. `included=false` is not a negative readiness observation. The true ready transition is **NO OBSERVABLE**. |
| Selection, original take, callback | Original `wait_for_ready_callbacks` return, original `_take_subscription` entry/return and original callback entry/return. Sequence becomes known only when the original take returns its sample. The preceding ready bit is never assigned that sequence uniquely. |
| Validation and command | Existing v10 authentication/validation samples, immutable minima, control, encode/enqueue, gateway checks/write, MCU decision, ACK and installed lease. Missing stages stay absent. |
| Cross-clock timing | Conditional intervals from the original receiver-selected live map and its grown uncertainty. Separate local axes are retained. No RTT/2, fitted replacement map or direct subtraction between machines; negative lower bounds remain visible. |

[readiness_analysis.py](../../apps/turtle-duo-e2-lab/readiness_analysis.py)
keeps sampled subscription readiness separate from per-sequence observations.
The prior included-negative and subsequent ready-positive samples are two
observations, not an identified packet-arrival interval. RF transmission,
kernel/Zenoh enqueue/overwrite/drop, true readiness transition, OS wakeup and
VM/OS descheduling attribution remain **NO OBSERVABLE** here.
The exact typed-stop call is also not hooked: its attempt is bracketed by the
original window-end sample and the logged end after the service response.
Pi stop handling is directly sampled independently.

Each endpoint adds a 20,000-record bounded memory buffer, alongside the
unchanged four role buffers of 20,000 records each. Output is deferred until
closure. All **3,165 new records**, all twelve original role footers and all
six new footers reconcile with zero overflow, observer errors or lost records.
There are 2,444 readiness snapshots, 89 reporting ready and 89 original
take/callback sequences. Equal counts do not give ready bits sample identity.
Measured hook wall work totals 148.452 ms on the Pi and 8.326 ms in the
container across the three cases; the largest individual hook sample is
0.199 and 0.965 ms respectively. These subtotals exclude monitoring dispatch,
frame retrieval and cache/allocator effects and are **not total perturbation
bounds**. No matched uninstrumented condition was run. One favorable
instrumented case cannot demonstrate runtime improvement.

### Results, including stop and the following interval

| Case | Published / callbacks / validated | Approximate useful numeric duration, ms | Offered window and stop | Corrected finite result |
| --- | --- | ---: | --- | --- |
| 1 | 59 / 58 / 39 | 2001.840–2004.743 | 2000.532 ms offered; accepted GREEN_STOP handling precedes cutoff by 1.984 ms | PASS, finite scope only |
| 2 | 16 / 15 / 14 | 607.415–610.450 | Offer ends early; planned stop not requested; SENSOR_UNKNOWN retirement follows cutoff by 53.284 ms | FAIL |
| 3 | 16 / 16 / 15 | 665.716–669.353 | Offer ends early; planned stop not requested; SERIAL_LOSS retirement follows cutoff by 7.054 ms | FAIL |

All three admitted the goal and qualified 250 ms continuously positive numeric
output. All returned exactly one ABORTED/STATUS_UNKNOWN terminal with
`stopped_confirmed=false`, denied old goal bytes and freshly signed old-epoch
goals, and retained no rearm. Post-cutoff samples occur at **1503.017,
1502.114 and 1501.205 ms**, respectively. No restart, new map rejection or
gate/gateway fault was observed in those intervals; all fifteen owned role
processes exited 0 with clean closure. Approximate useful-duration brackets
retain the earlier first-positive-decision/250 ms supervisor method; the exact
first latch-on timestamp and physical rest remain unmeasured.

The total is **91 publications, 89 callbacks, 68 validations and 21 rejections**.
Every rejection is after local retirement. Case 1 sequence 20 and case 2
sequence 13 have no observed callback; their loss location is unknown. Case 3
has a callback for **every** publication. There are 63 serial writes, 62 MCU
acceptances and one rejected replacement after expiry; 59 writes are bound by
tied snapshot/STATE limits and four by permit silence. No v10 pre-write denial
occurs. All eleven clock requests install maps, with no candidate rejection;
the maximum initial uncertainty is 42.602 ms. Historical v6 rejections remain
unresolved and unchanged.

### Paired sequences and demonstrated lease failures

The aggregate exports every sequence, not only the selected examples below.
All local readiness/selection/take/callback samples use the Pi clock; publication
uses the container clock. Cross-clock columns are conditional intervals under
the original map. The readiness-to-callback column describes the subscription
snapshot preceding a take; it does not identify a sample at readiness time.

| Case / later callback | Publish return → callback, conditional ms | Previous included-negative → ready-positive sample gap, ms | Ready observation → selection, ms | Selection → callback hook, ms |
| --- | ---: | ---: | ---: | ---: |
| 1 / permit 21, following unmatched 20 | 15.936–40.112 | 3.334 | 0.342 | 0.839 |
| 2 / permit 14, following unmatched 13 | 33.398–50.433 | 3.432 | 0.328 | 0.772 |
| 3 / permit 14, all publications observed | 43.063–62.608 | 3.217 | 0.293 | 0.670 |

The corresponding late publication bodies take 0.489 ms or less in case 2
and 0.110–1.190 ms across case 3. Release-to-send-entry maxima are 4.273,
10.843 and 2.153 ms before the planned-stop attempt, or across the whole
finite sender where no attempt occurs. Case 1 also has a 91.120 ms late
release and one skipped slot **after** the stop attempt while waiting for its
typed response; this is retained, not assigned to its earlier active gap.
The Pi's reported ready snapshots are at most 18.943 ms apart across these
short traces. This is sampled executor progress, not a guarantee of continuous
queue observation.

Case 2 validates permit 12, then dispatches command 14 using that permit's
original silence minimum. At control, authority has 57.164 ms left, the
challenge is 7.754 ms old, and the encoded 52 ms lease leaves **44.246 ms**.
It therefore expires **5.754 ms before** the earliest next 50 ms command
release pacing floor. That floor alone does not establish a usable new
challenge or evidence; all other guards can only delay the next command.
Permit 14 subsequently validates **6.351 ms before that installed
lease expires**, yet cannot rewrite it or bypass pacing. Cutoff follows the
lease by 1.702 ms. A later SENSOR_UNKNOWN withdrawal does not turn the earlier
unavailability into a satisfactory control.

Case 3 has no missing publication/callback match. The permit 13→14 valid gap
is **93.790 ms**, followed only 7.613 ms later by permit 15. Command 14 was
already selected using permit 13: authority has 65.429 ms left, the challenge
is 8.394 ms old, and the 60 ms encoded lease leaves **51.606 ms** at control.
It has only **1.606 ms** left at the earliest next permitted release.
Permit 14 validates 42.388 ms before expiry and permit 15 validates 34.775 ms
before expiry. Actual next control occurs **53.605 ms** after the previous
one, already 1.999 ms beyond the installed lease. The MCU rejects that
replacement; numeric cutoff follows the original lease by 1.336 ms.
These are direct original-clock and accepted-lease reconstructions, without
changing any deadline or claiming RF loss.

Thus the new traces demonstrate a failure with every publication observed,
and another early lease despite a newer valid permit arriving before expiry.
In both focal late callbacks, measured selection after the observed ready
snapshot and callback entry account for about one millisecond. The larger
publish-return-to-callback interval lies mainly before that observed snapshot,
under the original map assumptions. This does **not** establish when that
specific sample first became ready or distinguish network, Zenoh queueing,
VM delivery and unobserved scheduling. Missing callbacks and BE1 overwrite
remain compatible hypotheses; neither identifies a particular discard queue.

### Disposition, next minimum diagnostic and postflight

The unchanged corrected aggregator gives **1/3 finite PASS, 2/3 FAIL** for
v10 + observer. Earlier Pi/Mac controls remain 0/6 under v10 and 0/6 under
historical v5/v6; local Pi-Pi and Linux-Linux remain 3/3 each. No old FAIL,
denominator or false-PASS correction is overwritten. New F3 attempts are
**0 / NOT RUN / OUT OF SCOPE**; historical causal F3 remains 0/3.
E1/A remains accepted for its isolated profile; C/D remain unchanged.
**B remains OPEN / NO-GO.** No correction, native gateway or architecture
is selected by these three traces.

The next minimum work is to check whether the installed RMW exposes a
non-consuming arrival/enqueue/overwrite marker for the **original** permit
subscription. If available, a separately registered trace could pair that
marker with existing publication/readiness/take events, retaining this exact
configuration. Availability of such a hook must be established before another
measurement; absent support stays NO OBSERVABLE. These results do not authorize
new binaries, transport/QoS changes or another acceptance matrix.

Postflight confirms the same Pi boot/router, both selected routes and zero
flags, with Pi temperature 36.5°C. No campaign process, temporary endpoint
source/store tree or container remains; the existing image is unchanged.
All **63 E1 implementation/test/interface/script files**, E2 reference runtime
and analysis sources, and nine historical public JSON inputs retain their
initial hashes. Seventy-six concurrent documentation/readme changes were
preserved without restoration; this task appends only its relevant evidence
and reference. No device, actuator, movement, purchase, provisioning,
persistent configuration change, commit or push occurred.

## 30 December 2026 — Static inspection of installed RMW notification hooks

**Documentation and static inspection only; no new measurements.** Disposition:
**Usable hook present in the installed build, pending validation**, scoped to
the C rcl/RMW new-message notification in the preserved local ARM64 image.
It is a count-only, post-enqueue notification for the original subscription,
not an ingress timestamp, a permit-sequence marker or an overwrite event.
There is no direct registration method on the inspected rclpy `Subscription`.
Using the C hook from the current Python fixture would require a separately
reviewed native-access/observer intervention. Nothing was registered or enabled.

### Build identity and evidence boundary

The preceding report and [three-trace aggregate](turtle-duo-e2-readiness-v10-20261230.json)
remain the measurement evidence: one finite PASS, two FAIL, including the
16-publication/16-callback failure. This inspection also used the
[directed profile](turtle-duo-e2-authority-profile.json),
[v10 timing record](turtle-duo-e2-authority-timing-v10-20261229.json), original
subscription creation/dispatch in
[flow_authority.py](../../apps/turtle-duo-e2-lab/flow_authority.py), and existing
[observer sites](../../apps/turtle-duo-e2-lab/readiness_observer.py).
No historical JSON or runtime source was changed.

Read-only Docker metadata identified the already retained image as ARM64,
digest `sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`,
matching both campaigns. A local image archive was exported and selected files
were read without creating or starting a container. Its installed dpkg status,
headers, Python files and ELF binaries give:

| Package | Exact installed Debian version |
| --- | --- |
| `ros-jazzy-rclpy` | `7.1.13-1noble.20261105.191212` |
| `ros-jazzy-rcl` | `9.2.11-1noble.20261105.190554` |
| `ros-jazzy-rmw` | `7.3.4-1noble.20261105.103325` |
| `ros-jazzy-rmw-implementation` | `2.15.7-1noble.20261105.190311` |
| `ros-jazzy-rmw-zenoh-cpp` | `0.2.13-1noble.20261105.104459` |
| `ros-jazzy-tracetools` | `8.2.6-1noble.20261026.183807` |

The inspected `librmw_zenoh_cpp.so` has GNU build ID
`acab18630bd793e82b2f53c46efd0f38dbb61bd0` and SHA-256
`f42ccc1db1505aea3bc30aa366584406a43f08edd9bcd09e6228a802bf2edc9f`.
`librcl.so` hashes to
`3dff16c6081c8db67f3c8e3f21b8698720023128c3aa31fb684631981df1de0c`;
the rclpy extension hashes to
`5fbdd91ad1504474863e90cdd0921f50163fe75a48903477bbe333c89b85fdea`.
The image's `executors.py` hash is the previously inspected
`c0c62cf17fa30fd62330e04bcb6bf8d8e032c202bc87f5a2c09ffbfe696ed429`.
The earlier Pi manifest confirms matching rclpy/RMW package revisions; a fresh
Pi ELF hash/build-ID comparison is **NO VERIFICABLE in this local inspection**.
No Pi access was needed or performed. The binary-level finding applies directly
to the preserved local image, not an independently reverified Pi filesystem.

Implementation source was absent from the image. Only relevant official files
were retrieved, after version verification: rmw_zenoh tag `0.2.13`, resolved to
commit `d328f2644fdad56a9bee539488f01c11aa6e7cc4`; rcl tag `9.2.11`; and rclpy
tag `7.1.13`, resolved to `521012e60ba21319ef29141f8f521a0e072fe652`.
These are release-source corroboration, not a reconstruction of every Debian
build input. Full source/binary reproducibility is **NO VERIFICABLE** here.
Selected installed machine-code paths were checked as well as declarations:

- Installed `rcl/subscription.h:881–911`, `rmw/rmw.h:3212–3245` and
  `rmw/event_callback_type.h` declare registration on a subscription and the
  `(user_data, number_of_events)` signature. The installed rcl entry at ELF
  address `0x268e0` validates the handle and forwards to RMW, consistent with
  [rcl 9.2.11 subscription implementation](https://github.com/ros2/rcl/blob/9.2.11/rcl/src/rcl/subscription.c#L820-L835).
- The installed RMW proxy at `0x6c60` resolves/forwards the function. The concrete
  Zenoh entry at `0x49c64` locks subscription data and calls callback-manager
  registration at `0x134a0`; it is not an unsupported-return stub. This agrees
  with [the pinned Zenoh registration implementation](https://github.com/ros2/rmw_zenoh/blob/d328f2644fdad56a9bee539488f01c11aa6e7cc4/rmw_zenoh_cpp/src/rmw_zenoh.cpp#L2661-L2678).
- Callback-manager machine code at `0x134a0–0x135c0` locks, calls the stored
  function with a count, and updates notification bookkeeping, consistent with
  [the pinned manager implementation](https://github.com/ros2/rmw_zenoh/blob/d328f2644fdad56a9bee539488f01c11aa6e7cc4/rmw_zenoh_cpp/src/detail/event.cpp#L73-L102).
  The subscription receive path locks at `0x34798`, inserts its queue entry
  before calling this manager at `0x34934`, then signals the condition variable
  at `0x3495c` and unlocks. Its sequence-gap status update at `0x34874–0x3489c`
  is separate from the queue-depth eviction branch. These paths corroborate
  [the pinned subscription implementation](https://github.com/ros2/rmw_zenoh/blob/d328f2644fdad56a9bee539488f01c11aa6e7cc4/rmw_zenoh_cpp/src/detail/rmw_subscription_data.cpp#L498-L567).

### Candidate comparison

Versions below refer to the exact package/build table above. A supported API
does not imply an available Python observer, zero perturbation or permission
to activate it.

| Candidate; installed file/symbol evidence | Actual event and layer | Consumption proof or uncertainty | Original subscription / sequence | Required intervention | Known perturbation / unknown cost |
| --- | --- | --- | --- | --- | --- |
| **C new-message callback**, rcl 9.2.11 / rmw_zenoh 0.2.13; `rcl_subscription_set_on_new_message_callback`, `rmw_subscription_set_on_new_message_callback`; machine-code paths above | RMW queue insertion completed, within Zenoh sample-handling path; before wait-set notification. Not raw Zenoh/network arrival or executor dispatch | Registration/notification do not pop, deserialize or take a sample. They change callback and notification-counter state. Actual sample removal is in separate `take_one_message` / serialized-take paths | Same supplied subscription handle; user data can label it. Count only, no payload, permit sequence, publisher ID or per-sample timestamp | Register a native callback on the existing handle, with reviewed ownership/lifetime and cleanup. Current Python subscription has no setter. No library rebuild or executor change is intrinsically required by the C API; a Python-to-native access mechanism is still needed. Single callback slot; setting it replaces that slot, not the application permit callback | Runs synchronously under subscription mutex and callback-manager mutex, delaying wait-set notification and competing with take. Observer work, clock reads, buffer writes, cache effects and tail latency remain unmeasured |
| **Existing wait/readiness sites**, rclpy 7.1.13 `executors.py`, `WaitSet.get_ready_entities`; rmw_zenoh `rmw_wait` | Queue nonempty when checked by RMW wait; later executor reads the filtered wait-set entity pointers | Queue checks do not remove samples, but attach/detach notification state and use locks; Python getter builds a list. Existing original take is separately consuming | Original handle; boolean pending work, neither count nor sequence, and not the true ready transition | Existing observer samples these sites already. More queries/polling would be a new intervention | Existing wait/queue locks and list allocations; extra polling/observation cost unmeasured. No OS descheduling attribution |
| **Message-lost event**, rmw_zenoh 0.2.13 `rmw_subscription_event_init`, `rmw_take_event`, `rmw_event_set_callback`; rclpy 7.1.13 `SubscriptionEventCallbacks.message_lost` | RMW detects an absolute jump greater than one in the received publisher attachment sequence, per publisher; status reports counts. It does not report KEEP_LAST eviction | No permit sample taken by status notification. Taking the event consumes/resets event-status bookkeeping, not the subscription message queue | Original subscription's event manager; no missing permit sequence or queue location supplied. Middleware publication sequence is not the authenticated permit sequence | Add/register an event handler or native event callback, including lifetime/cleanup; Python event delivery uses executor waitables. No change was made | Status/event locks and handler/dispatch work; counts can reflect discontinuity/reordering, without proving a specific loss cause. Cost unmeasured |
| **Compiled tracing**, tracetools 8.2.6 `config.h`, `libtracetools.so`; rmw_zenoh imports `ros_trace_rmw_subscription_init`, `ros_trace_rmw_take`, `ros_trace_do_rmw_take` | Subscription initialization and original take; no arrival/enqueue/overwrite trace call found in inspected subscription receive code | Trace emission does not itself take a sample; the traced take operation removes one | Subscription handle at take/init; no authenticated permit sequence exposed by these trace fields | Collection needs separately authorized tracing/session infrastructure. Runtime availability/configuration of that infrastructure is **NO VERIFICABLE** without execution | Provider checks are compiled; enabled event recording/buffering, synchronization and scheduling effects remain unmeasured |
| **Internal receive/eviction points**, rmw_zenoh 0.2.13 `SubscriptionData::init`, `add_new_message`, queue-depth DEBUG diagnostic | Zenoh sample callback constructs a message; RMW evicts oldest at depth, then enqueues. These are internal code points, not a supported observer registration API | Original enqueue/eviction changes the queue by design. A hypothetical marker's non-consuming behavior is **NO VERIFICABLE** until an intervention is specified | Internal message/attachment available at these points; external hook does not expose them. Topic-only eviction diagnostic does not identify a permit | Separate source instrumentation/rebuild or logging intervention would need review; no such intervention selected. Compiled/reachable eviction log emission beyond the inspected branch is **NO VERIFICABLE** here | Existing allocation, payload handling, queue/map work and mutex; added logging/instrumentation could extend receiver work. Incremental cost unmeasured |

### Semantics and access limits

The new-message counter records notification triggers, not current queue
occupancy. Registration can synchronously report accumulated earlier triggers
and clear that counter; those notifications can include messages already taken
or overwritten. Normal notification delivers count one. Neither path removes
the queued message. A timestamp added by a future observer would therefore
mark notification execution, not transport arrival; the initial accumulated
count cannot retrospectively timestamp individual samples. This follows from
the callback-manager implementation cited above, rather than its API name.

The installed public Python `subscription.py` and pinned
[subscription binding](https://github.com/ros2/rclpy/blob/521012e60ba21319ef29141f8f521a0e072fe652/rclpy/src/rclpy/subscription.cpp#L305-L342)
offer no new-message registration method. However, the extension imports the
C registration function and contains actual calls, including `0x618f4`.
They are accounted for by the compiled experimental
[EventsExecutor implementation](https://github.com/ros2/rclpy/blob/521012e60ba21319ef29141f8f521a0e072fe652/rclpy/src/rclpy/events_executor/events_executor.cpp#L281-L350)
and the installed `experimental/events_executor.py`. That executor registers
the hook, queues work and later takes messages and invokes the application
callback. It is not a passive observer to add to v10's `SingleThreadedExecutor`.
Its existence does not justify replacing the executor or using its consuming
handler as the observer. No such replacement is proposed.

No inspected supported hook reports KEEP_LAST overwrite identity. The
[message-lost status implementation](https://github.com/ros2/rmw_zenoh/blob/d328f2644fdad56a9bee539488f01c11aa6e7cc4/rmw_zenoh_cpp/src/rmw_event.cpp#L219-L273)
returns aggregate event counts; the receive implementation's depth eviction
does not itself raise that event. A count notification followed by fewer takes
would not localize a discard or bind it uniquely to a permit. The original
take/callback remains where the fixture obtains the authenticated permit
sequence. No inspected hook resolves kernel arrival, actual ready transition
or descheduling.

Non-consumption is conditional on the installed observer doing no take itself.
Re-entering the same subscription's locking APIs from the native callback
could deadlock; blocking work would delay receiver progress and notification.
The C registration declaration's no-allocation property is not an end-to-end
cost bound on the observer or the enqueue path. No execution was performed to
check timing, registration success, teardown races, loaded-library resolution
or observer overhead; all remain pending validation.

### Disposition and next minimum review

The supported native post-enqueue notification is present in the verified local
build, **pending validation**, with the Pi binary-identity limitation above.
Only internal points were found for direct overwrite observation. The next
minimum review is a bounded observer design using the C notification on the
original handle, retaining the current executor and identifying how it would
preserve the callback slot, lifetime, non-reentrancy and count semantics.
Any later Pi file-identity check, registration or paired trace requires separate
authorization; none follows automatically from this finding. No native gateway
or replacement architecture is selected.

**B remains OPEN / NO-GO; F3 remains unqualified. E1/A and C/D are unchanged.**
No ROS init, node, spin, wait, take, test, tracing session, benchmark, debugger,
router/service/VM start, compile, install, runtime/configuration change,
purchase, actuator action, commit or push occurred. No measurement aggregate
was created and no historical aggregate was modified.

## 30 December 2026 — Pi RMW identity and proposed Python hook access

**Read-only static inspection and design proposal only. Installed-file identity:
VERIFIED against the retained local artifact; deployment identity: PARTIALLY
VERIFIED. B remains OPEN / NO-GO.** No hook was registered, cleared, activated
or exercised. No ROS initialization, participant launch, spin, wait, take,
behavioral test, compilation, installation or new measurement campaign occurred.
F3 remains unqualified; E1/A and C/D are unchanged. This section does not amend
the historical results or authorize the proposed intervention.

This section reuses the preceding static review, its candidate comparison,
linked exact-source evidence, retained local artifacts and the v10 profile.
That review became available in the working copy during this inspection and
was read before closure; its Pi identity limitation remains intact as historical
evidence. The access table below narrows the intervention choices rather than
repeating the full candidate survey. Raw maintenance output, existing temporary
source material and binary files remain private and are not linked here.

### Installed artifact, comparison and limits of identity

The existing authorized maintenance login was used exclusively for reads.
`ls`, `readlink`, `file`, `sha256sum`, `dpkg-query`, `readelf`, `nm` and a bounded
`objdump` range inspected files without loading them. Source/header fragments
were read as text; no `ldd`, dynamic loader or Python ROS import was used.
Missing remote `rg` was replaced with bounded `grep`; an incorrect initial
vendor-library path was resolved through package ownership, without installing
tools. One later sandbox name-resolution failure was retried through the
approved maintenance access. Nothing changed authentication, services, packages,
interfaces or permissions. No new temporary file, copied library or runtime
resource was needed; pre-existing private static material was preserved.

| Check | Evidence and exact scope |
| --- | --- |
| Candidate installed RMW | `/opt/ros/jazzy/lib/librmw_zenoh_cpp.so`, regular file, 463,456 bytes; `readlink -f` resolves to the same path, with no final-component symlink. This is a package-installed candidate, not an observed participant load path. |
| Owner / architecture | `ros-jazzy-rmw-zenoh-cpp`, `0.2.13-1noble.20261105.104459`; ARM64 package and ELF64 little-endian AArch64 shared object, stripped. |
| File SHA-256 | `f42ccc1db1505aea3bc30aa366584406a43f08edd9bcd09e6228a802bf2edc9f`. |
| ELF GNU build ID | `acab18630bd793e82b2f53c46efd0f38dbb61bd0`. A build identifier supplements the file hash; it is not itself a source-provenance attestation. |
| Exported hook | Dynamic global text symbol `rmw_subscription_set_on_new_message_callback`, ELF value `0x49c64`; `rmw_get_implementation_identifier` also exported. Presence alone does not establish lifecycle safety or successful registration. |
| Local correspondence | Retained local RMW has the same size, architecture, SHA-256 and build ID. Thus the inspected Pi file and that local artifact have identical bytes under the SHA-256 comparison, rather than merely matching package versions. |
| Adjacent versions | `rcl` `9.2.11-1noble.20261105.190554`; `rmw` `7.3.4-1noble.20261105.103325`; `rclpy` `7.1.13-1noble.20261105.191212`. These match the retained local package records. |
| rclpy correspondence | Pi and local `_rclpy_pybind11.cpython-312-aarch64-linux-gnu.so` SHA-256 `5fbdd91ad1504474863e90cdd0921f50163fe75a48903477bbe333c89b85fdea`; `subscription.py` SHA-256 `b21a0f4ef3bd60583b569d912ab60a20377ba7b0f3213af43d29403382630ef9`. The installed executor retains the previously recorded `c0c62cf17fa30fd62330e04bcb6bf8d8e032c202bc87f5a2c09ffbfe696ed429` hash. |
| Existing process scope | A bounded `/proc` read of existing Python/ROS2-named processes found one readable candidate map and no `librmw_zenoh_cpp.so` mapping. This restricted instantaneous check does not exclude other executable names/namespaces or establish a historical load. No participant was started to obtain one. The Zenoh router was excluded: its executable is not evidence of a participant's RMW. |

The ELF SONAME is `librmw_zenoh_cpp.so`, with no recorded RPATH/RUNPATH.
DT_NEEDED names are `libament_index_cpp.so`,
`librosidl_typesupport_fastrtps_c.so`, `librosidl_typesupport_fastrtps_cpp.so`,
`librmw.so`, `libtracetools.so`, `libfastcdr.so.2`, `librosidl_runtime_c.so`,
`librcutils.so`, `libzenohc.so`, `libstdc++.so.6`, `libgcc_s.so.1`, `libc.so.6`
and `ld-linux-aarch64.so.1`. Package ownership locates the Zenoh dependency
candidate at `/opt/ros/jazzy/opt/zenoh_cpp_vendor/lib/libzenohc.so` in
`ros-jazzy-zenoh-cpp-vendor`; this is not a loader-resolution observation.
Version needs include GLIBC through `2.38`, GLIBCXX through `3.4.32`,
CXXABI through `1.3.9` and GCC through `3.3.1`. Installed libc is
`2.39-0ubuntu8.14`, libstdc++ is `14.2.0-4ubuntu2~24.04.2`, and Python is
`3.12.3-1ubuntu0.19`. These are static ABI prerequisites, not proof that every
dependency or a future bridge resolves compatibly. No bridge ABI was tested.

Source correspondence is narrower than binary identity. Retained RMW source
files were checked by computing their Git blob IDs against the retained
[upstream tree object](https://api.github.com/repos/ros2/rmw_zenoh/git/trees/d328f2644fdad56a9bee539488f01c11aa6e7cc4):

| Source under `rmw_zenoh_cpp/src/` | Verified Git blob ID |
| --- | --- |
| `rmw_zenoh.cpp` | `da770df3329041bc342b36e43de0f6ee3aa12b8f` |
| `detail/rmw_subscription_data.cpp` | `113a47bf9c1512b66a6d2a38f12c7c25b0bf802f` |
| `detail/rmw_subscription_data.hpp` | `a4e7bcc5c7d0ac8ac26df958204617a33a27df9e` |
| `detail/event.cpp` | `f26ce356e595a570cb63a976104693716b435baa` |
| `detail/event.hpp` | `4fea53f0de1d33a2520d98cd0ec0ba15a47d3d54` |

This names an exact source tree, not an assumed branch head or an asserted
commit/tag. The bounded Pi disassembly of the exported setter is consistent
with the reviewed wrapper: null checks, subscription mutex acquisition,
callback-manager call and unlock; embedded diagnostic line numbers agree
with the retained wrapper. It is not a complete reconstruction of the enqueue
path. No retained build attestation/reproducible-build mapping proves that
this entire binary was built from precisely that tree. Accordingly:
**(a)** package name/version match is verified; **(b)** Pi/local artifact byte
identity is verified; **(c)** Pi/local binary implementation equivalence follows
from that identity, while complete binary-to-source provenance remains partial;
**(d)** the inspected C API/types and static ABI prerequisites are compatible in
form, but a future bridge's build/load compatibility is unverified; **(e)** a
library actually loaded by an original-permit participant remains UNVERIFIED.
A future different hash would require investigation, not imply incompatibility.

### API choice and original-subscription ownership

| Candidate | Static finding / proposed disposition |
| --- | --- |
| RMW C hook | `rmw_ret_t rmw_subscription_set_on_new_message_callback(rmw_subscription_t *, rmw_event_callback_t, const void *)` exists. It is a single replacement slot, not a multicast observer API. Do not reach into `subscription->data` from the bridge. |
| RCL C API | Prefer `rcl_ret_t rcl_subscription_set_on_new_message_callback(const rcl_subscription_t *, rcl_event_callback_t, const void *)`. Installed `librcl.so` exports it and `rcl_subscription_get_rmw_handle`. RCL delegates to the original subscription's RMW handle; no auxiliary subscription is required. |
| Python rclpy API | `Subscription.handle` and its context-manager lifetime guard are available. The inspected Python class and native binding provide no exposed new-message setter. `SubscriptionEventCallbacks` concerns QoS events, not this arrival hook. |
| Integer pointer / Python callback | The native binding exposes `.pointer` as an integer, but no typed ownership or stable foreign-layout contract accompanies it. Reject integer-to-pointer conversion, `ctypes` callbacks, guessed capsules/layouts and direct Python invocation from the receiver. |
| Native bridge | Propose an additive binding inside an isolated build of the exact rclpy native module, using its own typed `rclpy::Subscription::rcl_ptr()`. A separate extension would additionally require demonstrated rclpy/pybind11 type-registration and C++ ABI compatibility; that compatibility is not established, so it is not selected as a ready substitute. |

The installed callback type is exactly
`void (*)(const void * user_data, size_t number_of_events)`;
`rcl_event_callback_t` aliases `rmw_event_callback_t`. Both endpoints' inspected
callback-type and RCL subscription headers match byte-for-byte. The proposed
binding must compile against these headers and the exact rclpy source/build
dependencies, AArch64, CPython 3.12 extension ABI, compiler/libstdc++ and
pybind11 configuration. Use the existing typed subscription object inside
that module, not an independent definition of its class or struct layout.
No C++ private RMW type is part of the bridge interface.

The retained
[rclpy source tree](https://api.github.com/repos/ros2/rclpy/git/trees/521012e60ba21319ef29141f8f521a0e072fe652)
contains verified blobs `c0a377f228223ff9b077bc7d18d84f30234e3eca`
(`subscription.cpp`), `e58728b53e15748beb5cc439bc0ee7f405804b29`
(`subscription.hpp`) and `3b50f8892f74aa9ccc44aa6979559c9ca6b1e6a4`
(`events_executor/events_executor.cpp`). The last registers this same slot for
EventsExecutor and clears it on removal; that executor can depend on the hook.
It is not the selected executor and must not be introduced or multiplexed here.

The original [gate](../../apps/turtle-duo-e2-lab/flow_authority.py) constructs
`SingleThreadedExecutor`, adds its node, then creates the sole
`MotionPermit` subscription with `pq`; the returned subscription is currently
retained by the node rather than a local variable. Its original callback is
`permit`. The reviewed installed Python subscription/executor paths do not
register this new-message slot; QoS event handlers are separate. This is static
ownership evidence for the frozen configuration, not a getter result. The API
has no supported getter or compare-and-set registration, so arbitrary existing
ownership cannot be safely discovered, chained or restored.

A future observer variant must retain that exact creation result, pin the
executor/source identities and declare exclusive ownership of an initially
unused new-message slot for that subscription. If any component can already
own it, registration is blocked until ownership is demonstrated; do not
overwrite it, guess its previous callback, or clear somebody else's slot.
The Python `permit` callback must remain unchanged: it is not this RMW callback.

### Counter semantics and minimal native callback

In the verified source, `SubscriptionData::add_new_message` holds its mutex,
optionally discards the oldest queued entry at the configured depth, enqueues
the new entry, calls `DataCallbackManager::trigger_callback`, and only then
signals the attached wait-set condition. The manager holds `event_mutex_`
while calling the callback. With a registered callback it passes **1** per
trigger. With none registered it increments `size_t unread_count_`; registration
synchronously delivers that accumulated count if nonzero, resets it and stores
the callback/user-data. Clearing the callback does not drain samples or reset
that accumulated counter. Counts can therefore include notifications for
samples already taken or overwritten, and a later registration can receive a
new backlog. The source does not saturate `unread_count_`: unsigned wrap before
registration cannot be detected or repaired by this proposed observer.

This is notification accumulation, including a possible initial batch, not
queue occupancy or a count of still-unread permits. Post-registration callbacks
are not source-coalesced in this reviewed path; a later sampled observer total
would coalesce observations by design. Initial/backlog events have no recovered
arrival times. Even a value of 1 provides no permit sequence or publisher
identity. A trigger follows enqueue but precedes wait-set signaling, and does
not demonstrate a false-to-true readiness transition. It does not expose a
queue overwrite, establish RF loss or uniquely match a permission. No
per-sequence correlation is proposed without an additional demonstrated source.

Separate the Python registration call from the receiver callback. Proposed
native operations are `attach(original_subscription) -> Observer`,
`Observer.snapshot()` and explicit idempotent `Observer.detach()`, with names
subject to implementation review. Attach allocates and fully initializes a
native state object **before** calling RCL, since the initial callback can run
inside registration. Detach never runs from the callback. The callback has
the exact header-defined signature, cannot throw, and uses only its own
preallocated native state. It performs bounded integer arithmetic and atomic
loads/stores for total callback invocations, total notified events and sticky
overflow/anomaly flags. It performs no Python call/refcount operation, GIL
acquisition, logging, permission parsing, clock read, I/O, allocation, ROS
operation, mutex acquisition or wakeup.

Use a single fixed state allocation capped at **256 bytes per original
subscription**, including alignment, with no dynamic queue or per-event record.
Require compile-time lock-free 64-bit atomics on the target; otherwise block
this design instead of silently using locking atomics. Counters saturate at
`UINT64_MAX`, never wrap; sticky overflow makes count completeness INCOMPLETE.
Reject unsupported `size_t` width at build time; a zero event count sets an
anomaly flag. The reviewed RMW serializes callback writers, allowing bounded
saturating load/store updates without an unbounded compare-exchange retry loop;
only callbacks write counters, and snapshot readers never reset them. Snapshot
loads during reception are individually atomic, not a transactional tuple.
The final snapshot after successful detach can reconcile totals. A callback
during attach is recorded as registration-overlap, not assigned an arrival
time; it need not be distinguishable from a concurrent live notification.
Use final totals rather than assuming callback invocations equal event totals.

Python can read snapshots later from a separately approved outer observation
path or at closure. Do not add a timer, subscription, executor change or polling
work to the control loop implicitly. This minimal counter-only option cannot
produce the originally desired per-arrival timing trace. Adding a bounded
timestamp ring would be another explicitly reviewed design and perturbation
question, not part of this proposal or permission to change original timestamps.

### Lifetime, locking and withdrawal

The proposed owner holds a strong reference and an active use guard for the
original rclpy handle until detach completes, while retaining the native
state independently. Register once, after original subscription creation and
before the first spin. Keep it through the original stopped/parked servicing
loop. In the variant's existing finalization path, preserve retirement and
executor shutdown, then explicitly detach before removing/destroying the node
and before ROS shutdown. Cover exceptions from attach and all intervening
setup, which currently precedes the gate's loop `try/finally`; a partial attach
must not leave a dangling state pointer.

Both set/clear and reception in the reviewed source acquire subscription mutex
then manager mutex. A successful null setter therefore waits for any callback
holding those locks and prevents future receiver calls to this state while
the subscription remains valid. This is the source-specific quiescence argument,
not a universal RMW guarantee or a lifecycle test. Release the GIL around the
native RCL set/clear operation, retaining the handle use guard and native state;
reacquire it only after returning without RMW locks. Snapshot uses atomic reads
and never waits on the receiver. Do not reenter RCL/rclpy or registration from
the callback, and do not hold a bridge mutex while calling the setter. These
rules avoid an RMW-lock → GIL → RMW-lock cycle. They do not prove bounded lock
waiting, scheduler latency or total callback cost.

Free state and release the handle guard only after successful clear/quiescence.
On an ambiguous attach failure or unsuccessful clear, retain state and handle,
mark observer closure INCOMPLETE and block normal in-process teardown rather
than risk use-after-free; a future approved finite harness must terminate that
process without attempting to reuse the subscription. Do not rely on Python
GC, a late module destructor or interpreter finalization to unregister safely.
No unknown callback is restored: exclusivity is a precondition. A later source,
executor or RMW change invalidates this lifecycle argument pending review.

Non-consumption follows from the inspected hook path, which adds no take/drain;
it is not zero perturbation. Additional callback dispatch, arithmetic, atomic
cache traffic and longer receiver-lock hold time are deducible costs. Initial
registration/clear also contend on those locks. Their duration, effects on
wait-set signaling/control tails, CPU/memory/cache behavior and counter-reader
interference remain **UNMEASURED**. No prior Python monitoring cost estimate
applies to this proposed native observer.

### Concrete approval scope, future checks and blockers

Minimum proposed changes, all requiring separate implementation/activation
authorization, are:

1. An isolated exact-source rclpy build with additive typed observer bindings
   in `rclpy/src/rclpy/subscription.cpp`/`.hpp`, a small native observer state
   component and its build declaration. No RMW/library package replacement in
   the installed baseline; the alternate module and dependency selection must
   have an explicit, reversible launch manifest.
2. A separately named v10 observer variant/launcher retaining the original
   permit subscription result and handling attach/detach across setup and
   finalization. Preserve every authority function, contract, QoS, source rate,
   callback group, executor, original timestamp, lease, map and limit. Do not
   edit or relabel the frozen v10 files. A manifest records baseline hashes,
   exact observer/module hashes, source provenance and enabled/disabled mode.
3. Separate observer metadata/output at closure and future focused lifecycle
   checks. Do not append observer data to any historical aggregate. Use
   **v10 + native observer** as a distinct configuration; an alternate binding
   loaded with its observer disabled is also distinct from untouched v10.

Withdrawal disables the alternate launch selection, explicitly detaches before
destruction, removes only that approved temporary overlay/output and verifies
the baseline hashes/selection. It neither clears an unowned slot nor changes
packages, router, services, transport or safety policy. Untouched v10 must
remain independently selectable; no activation or withdrawal was performed here.

The preceding review's targeted local machine-code corroboration of manager,
enqueue and signaling paths now extends to the byte-identical inspected Pi
file. Complete binary-to-source build provenance is still unavailable; do not
claim reproducibility. Before activation, explicitly review whether that
bounded correspondence is sufficient for the source-specific lifecycle argument,
or require the missing package build provenance/patch set. Pin the complete
rclpy source/toolchain and dependency resolution for the alternate module;
the inspected source tree alone does not attest its installed build. Exclusive
slot ownership and a reviewed failure/teardown path are mandatory blockers. No
unsupported ABI shortcut or replacement executor is authorized to bypass them.

Only after separate approval, future checks would establish actual original
participant library mappings and hashes; typed build/load compatibility;
initial backlog and zero/new-event handling; unchanged original takes/callbacks
with no consumption by the observer; duplicate attach refusal, concurrent
callback/clear, setup failure, overflow and safe destruction. Non-consumption
needs demonstrated original-path accounting, not equality of anonymous hook
counts with permit sequences. Perturbation needs matched untouched-v10,
alternate-module/observer-disabled and observer-enabled conditions under the
same frozen profile, retaining failed/incomplete runs and original uncertainty
and acceptance rules. Such future behavior/timing checks were **NOT RUN** and
are not authorized by preparing this proposal. Availability, causal F3 and
physical gates cannot be inferred from successful registration or file identity.


## 30 December 2026 — Isolated native bridge implementation

### Scope and integration blocker (recorded before implementation)

The owner authorized only separate E2 code, bridge compilation and functional
checks with an explicit test backend. Real original-handle integration remains
**BLOCKED**: the installed rclpy module has no typed observer binding, and this
scope forbids rebuilding ROS/rclpy. Its retained `Subscription::rcl_ptr()` source
supports the previous proposal but does not establish a separate extension's
C++ ABI/type registration or destruction coordination. No integer pointer,
capsule, guessed layout, replacement module or alternate executor is selected.
The verifiable implementation therefore consists of a portable native counter
core, a typed simulated owner/backend, a test-only Python binding, and a
compile-only check against installed RCL/RMW headers. There is no real setter
implementation or activation entry point. This follows the proposal's bounded
counter/lifecycle design without claiming original-participant compatibility.

### Files, build identity and actual environment

The separate implementation and reproducible commands are in
[`native_hook_bridge/README.md`](../../apps/turtle-duo-e2-lab/native_hook_bridge/README.md).
All additions are English and use synthetic counts only. There are no raw
records, private paths, identifiers, private-source links or measurement
aggregates. Source SHA-256 values for the final tested revision are:

| File under `apps/turtle-duo-e2-lab/native_hook_bridge/` | SHA-256 |
| --- | --- |
| `README.md` | `678a58e1982dd36a3c969bdeef47ca0ffd5e3605cef3bc76b1336c801d7b1ba1` |
| `counter.hpp` | `78ceec8eff877cc07a010b8c73f47aec229f2cb6206bcd7bd8fed8438c440700` |
| `real_api_check.cpp` | `560920da7a46b4eba81bec672282bc674dfa0dfeda25d4853ba4990f759e23eb` |
| `run_checks.py` | `ff23fdfa857ec03f54f9cb2d5e1d41883c0611d44d03857d39b26595358611df` |
| `test_backend.hpp` | `129f3354ed352df6b569ac10f811c666fce4e2ece0885913b35b0f94fbdd41b4` |
| `test_binding.py` | `aa0df12288af8f517cb55238eeef8adc56e720c60af660fbcf0981d01865a518` |
| `test_core.cpp` | `fb06faec7688f19f4e8b5e016ba853dd7a6dbc97894d0be65fa40a4d6766e1a0` |
| `test_module.cpp` | `2c8b3a62f69dfb8b34384204c8e7b15fd57aa15f1992dc78ca1ed3cf9401a6a5` |

The Linux check used the existing ARM64 image
`sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`,
Linux `6.8.0-117-generic`, GCC/g++ actual executable version
`13.3.0-6ubuntu2~24.04.1`, C++17, `-O1 -g -pthread -Wall -Wextra -Werror`,
CPython `3.12.3`, Python development package `3.12.3-0ubuntu2.1`, and
pybind11 headers `2.11.1-2`. The `g++` metapackage reports `4:13.2.0-7ubuntu1`;
the executable's actual compiler version is reported separately above.
Installed RCL is `9.2.11-1noble.20261105.190554`, RMW
`7.3.4-1noble.20261105.103325`, rclpy
`7.1.13-1noble.20261105.191212`, and rmw_zenoh_cpp
`0.2.13-1noble.20261105.104459`. Test binaries use the existing libc
`2.39-0ubuntu8.12` and libstdc++/libasan8/libtsan2
`14.2.0-4ubuntu2~24.04.1`; these system-library revisions are not the Pi's
previously inspected revisions. No Pi load compatibility follows.

The installed `rcl/subscription.h` SHA-256 is
`93e55501a52805a8e57c04d918fdb484d4942e4248954e99a7865a6c5d490871`;
`rmw/event_callback_type.h` is
`32c255966428409f4cb9c0df79711cd4bb47beda4189b56fb1265afd03df0126`.
The local RMW and RCL binaries still have the preceding recorded hashes
`f42ccc1db1505aea3bc30aa366584406a43f08edd9bcd09e6228a802bf2edc9f`
and `3dff16c6081c8db67f3c8e3f21b8698720023128c3aa31fb684631981df1de0c`.
They were hashed as files, not loaded by the test. The final temporary,
unsanitized Python test extension hashed to
`e223d850863602dfbacf0cddf84f3220fbf3f30f495f1331f2c85fe8e39441d2`.
Temporary build paths appear in debug information, so this is an observed
artifact hash, not a reproducible-build claim or a published binary.

On macOS ARM64, existing Apple clang `21.0.0 (clang-2100.5.3.3)` and Python
`3.9.6` built/ran only the portable C++ test executable. No macOS ROS or
Python-native binding equivalence is asserted. `python3-config` was absent
from the selected macOS command path; no dependencies were installed to
extend that scope.

### Implementation and focused functional outcomes

The core uses a single fixed **40-byte** state allocation on both tested
platforms, including its 8-byte alignment (compile-time limit 256 bytes).
Always-lock-free 64-bit atomics and 64-bit `size_t` are required at compilation.
The callback uses bounded saturating load/store arithmetic for invocation,
event and registration-overlap counters, plus sticky overflow/zero flags. It
is `noexcept` and contains no Python/GIL operation, allocation, logging, I/O,
clock read, mutex, retry loop, permission parsing or control operation.
Overflow/zero anomalies only invalidate observation completeness. There is
no queue, timestamp ring or authority integration.

The typed fake owns an exclusive, once-claimable slot and serializes writers.
The observer initializes its state before synchronous registration/backlog,
retains a strong native owner, explicitly closes outside the GIL, and retains
state until its own destruction after clear. Sequential detach is idempotent;
concurrent detach during CLOSING rejects. Destroying a still-attached fake
subscription rejects, as do operations on a destroyed fake and reattachment.
Snapshots are individually atomic during dispatch; final closed snapshots
reconcile totals. The Python context manager covers exceptions; explicit
closure, rather than Python destruction, is the supported usage protocol.

| Executed check | Actual result and coverage |
| --- | --- |
| Portable native suite, macOS and Linux | **PASS, 5 groups**: arithmetic/capacity/overflow/zero anomalies; ownership/backlog/duplicate attach/explicit and repeated close/stale objects; four serialized native dispatchers with a snapshot reader and final 2,000-call/6,000-event totals; two coordinated withdrawal interleavings. |
| Installed Linux RCL/RMW header check | **PASS**: exact callback aliases, typed RCL and RMW setter signatures and callback conversion compile. Compile-only object has no undefined real setter reference; no setter call is emitted. |
| Linux CPython test extension | **PASS, 6 unittest cases**: invalid typed handles and strict integer/range rejection; native callbacks while Python retains the GIL; backlog and coherent final totals; bounded state and sticky overflow/zero validity; explicit/context/exception close, retained owner and stale-object handling; exclusive backend selection. |
| Import/activation checks | **PASS**: source/module initializer reviewed before first execution; no ROS includes/imports/registration in the test module, blocked rclpy imports, no RCL/RMW/Zenoh module symbol references or corresponding loaded Linux mappings; real backend requests reject and backend selection is mandatory. |
| Native ASan + UBSan, macOS and Linux | **PASS, 5 groups each**, no diagnostics in tested paths; Linux header compilation also PASS. Linux leak detection enabled; macOS leak detection disabled for runtime support. Python binding is not sanitizer-instrumented. |
| Native TSan, macOS | **PASS, 5 groups**, no diagnostics in tested paths. Applies only to the portable fake/core. |
| Native TSan, Linux | **UNAVAILABLE / failed before tests**, exit 66, `FATAL: ThreadSanitizer: unexpected memory mapping`. No Linux TSan coverage claimed; no ASLR, privileges or environment workaround attempted. |

Withdrawal tests suspend the fake dispatch envelope while it owns the slot:
after callback selection before entry, and after callback return before unlock.
A separate scheduling gate establishes CLOSING before a second close is
rejected. Clear cannot finish while that dispatch envelope is held. After
release, clear completes, final totals are checked, state is actually freed,
and a later emit cannot call it. These gates are outside the actual counter
callback; no test-only blocking operation was inserted into its body. They
exercise the fake's lifetime contract, not preemption timing inside the real
RMW callback or universal interleavings.

Initial attempts and failures are retained here rather than reported as a
single all-PASS run. The first Linux build passed the native suite but failed
its header check because GCC's `warn_unused_result` attribute produced
`-Werror=ignored-attributes` when the setter function type was used as a
template argument. Replacing that check with a typed `constexpr` function
argument kept signature checking and all warning flags; the corrected build,
header check and binding suite passed. The Linux TSan startup failure above
remains a failure/unavailable check. Docker access was initially blocked by
the host sandbox and retried through the authorized Docker permission; no
daemon, VM, package or policy configuration was changed. The final focused
checks were repeated after adding overlap-counter overflow/reader coordination
coverage and ordering the closed-snapshot read before final counter loads.
No old campaigns or E1 suites were rerun.

All test processes had 30-second execution limits; compilers had 60-second
limits. These are hang protection, not performance observations. Containers
used `--rm --pull=never --network none`, an overridden entrypoint, and only the
new bridge directory read-only; no devices or control sockets were mounted.
Build output existed only in owned temporary directories and was removed.
No ROS/Zenoh/IDL rebuild, ROS initialization, node/subscription, real hook
registration/clear, ROS spin/wait/take, campaign, benchmark, tracing, SSH/Pi
access, actuator, install, provisioning, commit or push occurred.

### Guarantees, preservation and remaining approval gates

These results demonstrate compilation of the native counter against the
installed callback/setter declarations and functional behavior under the
fake's stated serialized-writer, synchronous-backlog and quiescent-clear
contract. ASan/UBSan cover detected native memory/undefined-behavior problems
on these executed paths; macOS TSan covers detected native races on these
paths. Favorable results do not prove general race freedom, a bounded lock
wait, source/binary reproducibility, original-participant ABI/lifetime safety,
zero cost, temporal safety, non-consumption by a real integration or deployment
identity. The fake has no message queue, overwrite identity, permit identity,
real unread-count wrap or ambiguous registration/clear failure; it cannot
validate those real behaviors. Perturbation remains **UNMEASURED**.

Postflight SHA-256 checks preserved **101/101** pre-existing tracked E1/E2
code/test and software JSON files, including all **10** protected historical
JSON records/profiles. The original frozen v10 source set matches **8/8**
registered hashes. The working source set matches **8/8** when the two
previously documented analysis-v11 evaluator hashes are selected; those two
already differed from the v10 evaluator at preflight and were not rewritten.
The complete prior integration-report prefix remains byte-for-byte unchanged
(preflight prefix SHA-256
`5469d1e97bbb2601855dcdf9f2bad9cdc74ffe86d79bbeb99c2f0754489e9a60`).
Other concurrent documentation/simulation changes were left untouched; this
preservation statement is scoped to the protected evidence, not every file
in the shared working tree. No historical measurements were reaggregated.

Before any real integration/activation, the owner must separately approve
and review: exact-source native rclpy additive binding/build inputs and
library resolution; typed access to the original subscription with its strong
reference/use guard; exclusive unused slot ownership and pinned executor;
setup failures, ambiguous attach/failed clear retention and finite-process
termination without unsafe normal teardown; detach before original
subscription/node/ROS destruction; participant-loaded library identity and
acceptable source/binary provenance; a distinct disabled/enabled observer
variant and withdrawal manifest; then specifically authorized original-path
non-consumption/lifecycle checks and matched perturbation measurements. None
of these approvals or experiments follows from this isolated bridge.
**B remains OPEN / NO-GO; F3 remains unqualified; E1/A and C/D are unchanged.**


## 30 December 2026 — Static original-handle, ABI and lifecycle audit

**Static review only; integration BLOCKED.** A typed chain exists inside the
examined rclpy implementation, but the installed Python interface does not
expose it as a supported observer attachment API. The internal route is
conditional on an additional reviewed native intervention, build compatibility,
exclusive callback ownership and coordinated destruction. Neither that route
nor a separate extension is demonstrated ready for the real v10 subscription.
No code, test, library, configuration or historical aggregate was changed;
no module was imported, hook set/cleared, participant launched, Pi accessed,
compilation, behavioral test, instrumentation or campaign performed. The sole
project edit is this appended section. **B remains OPEN / NO-GO; F3 remains
unqualified; E1/A and C/D are unchanged.**

### Scope, revisions and evidence boundary

This audit follows concrete creation, handle, setter and destruction symbols,
using the existing local installed files, identity records, selected source
files and isolated bridge/tests. It does not reread or reaggregate campaigns.
The frozen v10 `flow_authority.py` SHA-256 is
`0ee89bdd643097f1d5ad4ae58c8cdbff4b4ac6386fd22d7d54c1a594b0253f03`.
Dependency versions and ELF identities are those already recorded above:
rclpy `7.1.13-1noble.20261105.191212`, rcl
`9.2.11-1noble.20261105.190554`, RMW
`7.3.4-1noble.20261105.103325`, rmw_zenoh_cpp
`0.2.13-1noble.20261105.104459`.

Retained rclpy subscription/header/EventsExecutor blobs were rechecked against
tree `521012e60ba21319ef29141f8f521a0e072fe652` (3/3 match); retained Zenoh
wrapper, subscription implementation/header and callback-manager
implementation/header against tree `d328f2644fdad56a9bee539488f01c11aa6e7cc4`
(5/5 match). The previously retained rcl implementation is release `9.2.11`;
this is source corroboration, not a complete Debian build attestation.
The only additional upstream retrieval resolved the missing native use-guard
implementation: official `destroyable.cpp` and `.hpp` at the same exact rclpy
revision. No branch head or full repository was substituted.

The Pi/local RMW SHA-256, ELF build ID and architecture correspondence remains
the established file-identity result, not a new Pi check. The actual library
loaded by a future participant and complete source-to-binary provenance remain
partially verified. This audit stops at those boundaries and the missing
installed typed attachment/destruction contract; it selects no workaround.

### Type, call and owner map

The arrows below describe typed declarations and implementation calls, not
pointer recovery or an implemented bridge path. No `repr`, printed address,
offset, capsule, assumed layout or integer-pointer conversion is used.

| Boundary and evidence (file / symbol / revision) | Exact type, call and ownership | Validity, guarantee and limit |
| --- | --- | --- |
| v10 `flow_authority.py:317–329,449,458–460,570`, `gate` | `node.create_subscription(MotionPermit, 'motion/permit', permit, pq)` returns a Python `rclpy.subscription.Subscription`; v10 discards the expression result, while the node retains it. `SingleThreadedExecutor` services the node. | Original `permit` is a Python application callback, distinct from the native arrival callback. A future variant would need to retain this exact return value. A second subscription would observe a different queue. |
| Installed rclpy `node.py:1637–1662`, `Node.create_subscription`, 7.1.13 package above | Constructs `_rclpy.Subscription(self.handle, msg_type, topic, qos, content_filter_options)` under the node handle guard, wraps it in Python `Subscription`, adds it to `_subscriptions`, and returns it. Wrapper-construction failure requests native destruction. | Python ownership is shared through ordinary references, not transferred to an observer. The node can remove/destroy the entity independently of an extra Python reference. |
| Installed `subscription.py:70,89–101`, `Subscription.handle` / `destroy` | `handle` returns the existing native `_rclpy.Subscription` object stored as `__subscription`; no RCL pointer is returned by this property. | Supported handle context-manager usage protects a use interval; the exposed handle is not a supported foreign-extension ownership ABI. `destroy()` destroys QoS handlers and requests `destroy_when_not_in_use()`. |
| rclpy `subscription.cpp:305–342`, `define_subscription`, exact tree above | `py::class_<rclpy::Subscription, Destroyable, std::shared_ptr<Subscription>>`; pybind11 holder shares native object ownership. `Subscription` also derives from `enable_shared_from_this`. | This binding registers the type inside its module. It exposes no new-message setter or typed external RCL accessor. `.pointer` is an integer address only and supplies no foreign conversion/lifetime contract. |
| rclpy `subscription.hpp`, `Subscription::rcl_ptr`; `subscription.cpp:59–130`, constructor / `destroy`, same tree | Public C++ method returns borrowed `rcl_subscription_t *` via private `std::shared_ptr<rcl_subscription_t>::get()`. Construction initializes it with `rcl_subscription_init`. The custom deleter captures the native node by value, calls `rcl_subscription_fini`, then deletes the RCL allocation. | An internal, version-dependent C++ route exists in that module; no ownership transfers through `rcl_ptr()`. `destroy()` resets this shared RCL member and destroys the node copy even while the outer Subscription holder remains alive. The pointer must not outlive the protected RCL resource. |
| rcl `subscription.c`, `rcl_subscription_init`, `fini`, `get_rmw_handle`, 9.2.11; installed `rcl/subscription.h:763–792` | Init owns the `rmw_subscription_t *` returned by `rmw_create_subscription` within the RCL implementation. `rcl_subscription_get_rmw_handle(const rcl_subscription_t *)` returns that borrowed internal handle. Fini calls `rmw_destroy_subscription`. | Public C accessor; header explicitly invalidates the borrowed handle on subscription finalization **or `rcl_shutdown()`**, warns it may be recreated during the RCL object's lifetime, and excludes concurrent changing operations. Do not cache it as an independently owned resource. |
| Installed `rcl/subscription.h:881–911`, `rcl/event_callback.h`; rcl `subscription.c:820–835`, 9.2.11 | `rcl_ret_t rcl_subscription_set_on_new_message_callback(const rcl_subscription_t *, rcl_event_callback_t, const void *)`; callback aliases `rmw_event_callback_t`. Validates the RCL subscription and forwards its internal RMW handle. | Supported C registration boundary once a valid typed RCL resource is obtained. It borrows both subscription and user data, supplies no owner token, and does not coordinate Python destruction. Thread safety does not imply safety against concurrent finalization. |
| Installed `rmw/rmw.h:3212–3245`, `rmw/event_callback_type.h`, RMW 7.3.4 | `rmw_ret_t rmw_subscription_set_on_new_message_callback(rmw_subscription_t *, rmw_event_callback_t, const void *)`; callback is `void (*)(const void *, size_t)`. Null callback clears. | Public thread-safe setter, possible middleware-owned calling thread and batched pre-registration events. No separate unregister function, supported getter, ownership test or compare-and-set. Public text does not promise return-time quiescence. |
| Zenoh `rmw_zenoh.cpp:2661–2678`; `SubscriptionData::set_on_new_message_callback`, exact tree above | Wrapper accesses its own implementation data, then setter acquires `SubscriptionData::mutex_` and calls `DataCallbackManager::set_callback`. Manager stores borrowed callback and `const void *`. | Implementation detail, not a license for bridge access to `subscription->data`. Single replacement slot; no duplicate-owner rejection, chaining or restoration mechanism. |
| Zenoh `detail/event.cpp:73–102`, `DataCallbackManager::set_callback` / `trigger_callback`; `event.hpp`, same tree | Manager owns `event_mutex_`, stored function/data and `size_t unread_count_`. Under that mutex, non-null registration can synchronously invoke the new callback with accumulated unread notifications **before storing it**; receive triggers `(user_data_, 1)`. | State must exist before entering the setter. Null registration invokes no callback itself, but can wait for an in-flight call. Manager serialization supports one callback writer per original subscription in these paths. `unread_count_` increments without saturation when unregistered; the bridge cannot repair or detect every prior wrap. |
| Zenoh `detail/rmw_subscription_data.cpp:498–567`, `add_new_message`; same tree | Holds subscription mutex, performs depth eviction if applicable, enqueues, calls manager, then signals the wait set. Set and receive acquire subscription mutex → manager mutex. | Conditional source-specific quiescence: successful clear on a live, exclusively owned subscription waits out an active callback and prevents subsequent calls to the old data, absent a later registration. This is stronger than merely suppressing new starts, but not a universal RMW promise or a verified destruction race. |
| Isolated `counter.hpp`, `callback` / `State`; `test_backend.hpp`, `Observer` | Bridge owns its fixed `State`; the callback receives only a borrowed `const State *` through `const void *`. Fake observer holds `shared_ptr<TestSubscription>` and `unique_ptr<State>`. | Correct own-state cast; no rclpy conversion. RMW does not own/free this state. Its lifetime and the callback code's module lifetime must extend through every possible invocation and successful quiescent detach. Real owner/adapter does not exist. |

### ABI findings

The callback arguments are user data first, `size_t` count second; there is no
Python object, permit payload, signed event count or hidden ownership argument.
The installed C declarations use their C linkage/visibility macros and normal
target calling conventions, with no inspected special calling-convention
attribute. The existing `noexcept` C++ callback is convertible to the declared
callback pointer; exceptions must never cross the C boundary. `real_api_check.cpp`
checks both setter function types and callback aliases only. Its earlier
compile PASS emitted no real setter call and did not accept a real rclpy object.

The examined target is ELF64 little-endian AArch64, CPython 3.12; the installed
module suffix is `cpython-312-aarch64-linux-gnu.so`, not evidence of a stable
`abi3` interface. The isolated test module used CPython 3.12.3, pybind11 2.11.1,
GCC 13.3.0 and C++17, with the system-library revisions recorded above. Its
`TestSubscription` registration is a different C++ type. Header compilation,
exported symbols and matching package versions cannot establish a pybind11
cast from an object produced by the installed `_rclpy_pybind11` module.

A separate extension would additionally need matching pybind11 internals/type
registration, holder/base definitions, RTTI/visibility, C++ object definitions,
compiler ABI, standard library and relevant build flags (including any C++ ABI
selection). The exact installed rclpy build configuration and those cross-module
guarantees are not established by the retained metadata. No foreign cast is
justified. An additive binding built inside the exact module would avoid that
particular foreign-type boundary, but still requires reviewed source/build
inputs and selected dependency resolution; it is an additional intervention,
not an available installed API or a selected solution.

The recorded RMW SONAME/DT_NEEDED, GLIBC through 2.38, GLIBCXX through 3.4.32,
CXXABI through 1.3.9, Pi libc/libstdc++ revisions and lack of recorded RPATH/RUNPATH
remain static prerequisites. They do not prove a future participant's loaded
RMW/proxy/Zenoh dependencies, or the compatibility of an unbuilt adapter.
Full compiler/build provenance of the installed ROS modules remains a limit;
no new build or dynamic-loader experiment was used to fill it.

### Slot ownership, destruction and lock review

The reviewed installed `SingleThreadedExecutor` path takes through
`with sub.handle` and invokes the Python application callback separately;
neither it nor the inspected ordinary subscription wrapper sets the arrival
slot. QoS event handlers are separate registrations. This supports an unused
slot only for the frozen source/configuration, not arbitrary participants.
rclpy's exact-source `EventsExecutor::HandleAddedSubscription` uses this same
setter and `HandleRemovedSubscription` clears it; introducing that executor
would violate exclusivity. Any native caller with the handle can replace the
slot. There is no supported read-only ownership query. Probing by setting or
clearing would itself mutate ownership and is not acceptable evidence.

The missing guard source was examined at the exact revision:
[`destroyable.cpp`](https://github.com/ros2/rclpy/blob/521012e60ba21319ef29141f8f521a0e072fe652/rclpy/src/rclpy/destroyable.cpp)
and
[`destroyable.hpp`](https://github.com/ros2/rclpy/blob/521012e60ba21319ef29141f8f521a0e072fe652/rclpy/src/rclpy/destroyable.hpp).
`enter()` rejects a pending destruction request, otherwise increments
`use_count`; `destroy_when_not_in_use()` sets `please_destroy_` and destroys
immediately at zero uses; `exit()` performs deferred destruction at the final
use. These are plain fields, with no native mutex/atomic synchronization in
that implementation. Binding entry/exit and destruction requests therefore
must remain serialized under the normal Python GIL discipline; they are not
an independently thread-safe native lifetime mechanism.

A strong Python/native Subscription reference prevents ordinary holder
reclamation, **not explicit resource destruction**. `Node.destroy_subscription`
removes the wrapper and waitables before requesting destruction;
`Node.destroy_node` eagerly destroys its subscriptions. A long-lived guard
can defer the RCL reset, but cannot undo those logical removals and does not
prevent `please_destroy_` from making later handle entries fail. It changes
when destruction occurs and is an intervention in v10 behavior, not a neutral
observation. A guard also does not guard the whole context against shutdown.
The installed `Context.shutdown`/`try_shutdown` calls native shutdown under
its context guard and Python lock, then shutdown callbacks; the RCL accessor
contract invalidates RMW handles at shutdown. A late shutdown callback is not
proved an adequate detach boundary. Further Zenoh context/undeclare teardown
semantics are not established here and are unnecessary to justify safe clear
**before** shutdown; they cannot be substituted for that ordering.

The retained RCL fini calls RMW destroy; Zenoh `rmw_destroy_subscription` removes
its node-owned subscription data and deallocates the RMW handle.
`SubscriptionData::shutdown` acquires its mutex, marks shutdown and moves its
subscriber, then undeclares it outside that lock. This does not give the
bridge permission to race a setter against destruction or to free user data
on an assumed destructor ordering. The fake's rejection of attached destroy
has no corresponding demonstrated installed-rclpy rejection contract.

For a future binding, acquire/validate Python owners and enter the use guard
with the GIL, prepare all native state, then release the GIL only around the
native setter/clear while preserving those owners. Receive/registration lock
order is subscription → manager; callback work must acquire neither GIL nor
bridge locks, reenter RCL/rclpy, register, detach, or destroy. Setter calls from
the callback would reenter non-recursive locks. Hold no bridge or context lock
across set/clear; reacquire the GIL after RMW locks have been released. Release
guards and Python references under the GIL: the last guard exit may destroy
the subscription, whose deleter can call Python warning APIs on failure.
The existing fake's destructor fallback is not a safe real-backend finalizer.
No bounded waiting, absence of every lock cycle, or shutdown-race coverage is
claimed for an unimplemented adapter.

### Proposed sequence and what is actually demonstrated

This is a review sequence, not executable authorization. **D** means demonstrated
by the examined declarations/source; **C** means a necessary conditional step
whose real integration is absent or unverified.

1. **D:** original v10 creates the sole permit subscription before spinning;
   its loop has a `finally` and a parked exception-servicing loop. **C:** a
   separately reviewed variant retains that exact return value, establishes
   slot exclusivity and installs cleanup around attachment and all later setup.
   Current creation of services and the ActionServer precedes the loop's
   `try`; simply adding attach there leaves exception gaps.
2. **C:** establish typed access within a compatible binding, retain owners
   and a use guard, and coordinate all subscription/node/context teardown
   entry points. Specify and review the guard's deferred-destruction effects.
   Reject already-invalid objects before any registration. Current public
   Python APIs alone do not supply this complete contract.
3. **D:** state must be initialized before registration because a non-null
   setter can call it synchronously under both RMW locks. **C:** allocate the
   real owner/state before crossing the setter, keep callback code loaded,
   release the GIL as described, check the return and retain uncertain state
   after an ambiguous failure. No real failure policy is implemented.
4. **D:** the examined real receive path serializes calls and does not take
   samples for notification. **C:** keep the same owners through ordinary and
   parked servicing, without assuming the counter is exact queue occupancy,
   overwrite evidence, permit identity or a real transition to ready.
5. **C:** preserve retirement and executor shutdown, then clear the exclusively
   owned slot before subscription/node destruction and ROS shutdown, including
   setup exceptions and other teardown requests. Current v10's final line
   performs `executor.shutdown`, ActionServer destruction, node removal,
   node destruction and `ros.try_shutdown` consecutively; no observer detach
   boundary or failure isolation exists there.
6. **D, implementation-conditioned:** successful null registration on the
   still-live pinned Zenoh path waits for in-flight callbacks under its locks
   and removes the old function/data. It does not itself call the callback.
   **C:** prove the participant uses that implementation, prohibit another
   owner/re-registration and concurrent destruction, and report CLOSED only
   after this success. API thread safety alone does not establish this step.
7. **C:** only then release/free native state (or retain it for final snapshots),
   exit the guard under the GIL, release Python/native owners, and allow original
   destruction and context shutdown. If attach/clear is ambiguous or fails,
   retain state **and** required resources and mark closure INCOMPLETE. Ordinary
   teardown must not run through that state; an approved finite-process failure
   policy requires separate design. It is not implemented by leaking a Python
   reference or hoping a destructor retries successfully.

Python GC and interpreter shutdown provide no proved deterministic ordering
among observer/module destruction, subscription deletion, context teardown and
receiver threads. Explicit close must finish earlier. A finalizer cannot safely
assume a live interpreter/GIL, live RCL resource or recoverable setter. Process
termination may reclaim resources as a unit under an approved failure policy;
it is not a successful detach or evidence of normal reusable lifecycle safety.

### Test-double assumptions against the real implementation

| Fake assumption / reusable part | Static comparison and remaining limit |
| --- | --- |
| Serialized writers; synchronous backlog; successful quiescent clear | Supported by the pinned Zenoh subscription/manager lock paths, conditionally on a live subscription and exclusive slot. Public RMW permits middleware threads and batched events but does not state all these lifecycle guarantees. No real-path test occurred. |
| Exclusive once-claimable slot; duplicate/reused attach rejects before mutation | **Not provided by real setter.** Zenoh replaces the slot. Ownership/exclusivity must be enforced by an additional reviewed owner; no supported getter can discover/restore an unknown previous owner. |
| Strong fake owner prevents unsafe attached destruction; destroy rejects | **Not transferable.** Installed rclpy supports explicit pending/immediate destruction. Retaining a holder alone is insufficient; guards defer destruction and invalidate later entries after a request. Whole-context coordination remains missing. |
| Clear cannot fail; constructor/destructor cleanup always succeeds | **Not transferable.** RCL/RMW return errors, invalid objects exist, and wrong backend/load/teardown ordering remain possible. A real failure/retention protocol and exception-safe ownership are absent. |
| Synthetic backlog is an exact supplied integer; no upstream wrap | **Not transferable.** Real manager unread notifications can accumulate independently of message takes/evictions and increment unsaturated `size_t`. Bridge saturation only protects its own arithmetic. |
| `counter.hpp` fixed state, callback, atomic snapshots and sticky anomaly flags | Reusable without source changes **if** target compile requirements and serialized writers/lifetime are met. Preserve count-only semantics and individually atomic, non-transactional active snapshots. These counters never confer authority. |
| Fake owner, Python test binding, scheduling gates and tests | Reusable as isolated regression evidence only. They are not an RCL adapter, a cross-module cast proof or tests of the real destruction/failure paths. The current module correctly exposes no real activation path. |

Existing ASan/UBSan and macOS TSan results retain their stated fake/core scope.
Linux TSan remains **not executed / unavailable due to its prior memory-mapping
startup failure**, neither PASS nor a demonstrated bridge defect. Nothing in
this audit attempts to resolve or rerun it.

### Verdict, minimum future review and preservation

**Verdict: integration BLOCKED; internal typed route conditioned, supported
end-to-end route not demonstrated.** The C APIs and pinned implementation
support a candidate count-only callback protocol; the installed Python-to-native
attachment, ownership and teardown contract remains missing. There is enough
static information to scope a reviewable intervention, not to enable the hook
or claim no perturbation, availability, causal F3 or physical acceptance.

Minimum future work, requiring separate owner approval, is:

- Review an additional typed native attachment surface and its exact build/load
  manifest. An additive exact-module binding and a separately built extension
  have different compatibility obligations; neither is implemented or selected
  here. Keep the frozen baseline intact and record source/binary provenance.
- Review a separate observer variant retaining the original subscription,
  exclusive slot ownership, GIL/lock protocol, explicit close and coordination
  with subscription/node/context destruction. Cover setup exceptions, pending
  destroy, ambiguous attach, failed clear, GC/interpreter termination and the
  finite-process failure policy. Declare any lifecycle behavior change.
- Before real activation, authorize participant-loaded library/dependency
  identity checks and targeted real lifecycle/non-consumption checks, including
  synchronous registration, in-flight detach, explicit destruction requests,
  setup failure and shutdown ordering. Then separately authorize matched
  perturbation measurements on the original path; successful static review or
  fake tests cannot establish their outcomes. No cadence/QoS/limits change,
  executor substitution or TSan workaround is part of this proposal.

Read-only SHA-256 preservation checks cover 1,050 pre-existing files in the
selected E1/E2 source/test, software JSON, retained static artifact/source and
v10/readiness evidence sets. All match this audit's pre-edit snapshot. Frozen
v10 sources match **8/8** registered hashes; current sources match **8/8** with
the two previously registered analysis-v11 evaluator overrides, preserving the
already documented distinction. The eight isolated bridge files still match
the SHA-256 table above. The entire previous report prefix is preserved
byte-for-byte (pre-edit SHA-256
`794d2a2daeeb541720b4d22822cbc0d716019f21b6d9ace1bda4603ca1171618`).
These are file-preservation checks, not new runtime measurements or an aggregate.
Concurrent simulation/documentation changes remain outside this edit. No
private artifact path or private-source link is added. No activation,
purchase, physical activity, commit or push is authorized by this section.

## 31 December 2026 — Native gateway review option

The [native authorization gateway and authenticated Pi ingress proposal](turtle-duo-native-gateway-proposal.md)
is **PROPOSED / NOT APPROVED**, based on static review only. The hook branch is
paused with its code/evidence preserved. Dependencies, trust integration and
typed adaptation remain pending; no replacement architecture is selected or
implemented. B remains OPEN / NO-GO, F3 unqualified, E1/A and C/D unchanged.

## 31 December 2026 — Authorized native prototype, isolated checks and blocked A/B

**Additive disconnected prototype implemented; isolated functional checks pass
within the scopes below, but the mandatory isolation/compatibility gate is
BLOCKED. No live Pi preflight or A/B case was run.** The owner separately
authorized this prototype, temporary synthetic credentials and exactly three
conditional A/B pairs. This later authorization does not change the earlier
proposal's historical status, select a replacement architecture or reopen the
paused hook branch. B remains **OPEN / NO-GO**, F3 remains unqualified, E1/A
retains its accepted isolated scope, and C/D are unchanged.

Implementation and operating limits are in
[`native_gateway/README.md`](../../apps/turtle-duo-e2-lab/native_gateway/README.md).
The independent [sanitized aggregate](turtle-duo-native-gateway-isolated-20261231.json)
records source/interface hashes, the required-check registration digest,
attempts, finite functional results, six blocked comparison positions and
limitations. Complete captures remain private; no private endpoint, identity,
key, local path or ignored-file link is published here.

### Implementation and preserved boundary

The new native entry point uses original portable `lab/contracts.py` and
`lab/security.py`, with conversion semantics from `ros_roundtrip.py`; it imports
neither an E1 launcher, Linux process adapter nor native rclpy. A distinct
Linux ingress implements the original typed permit, stop, query, capabilities,
action and asynchronous pair/clock service routes. Pair/clock proxies use a
separate reentrant callback group so waiting on a reply cannot exclude their
transport timer. The frozen v10 gate/downstream remains the intended unchanged
consumer, but **the complete new upstream plus v10 downstream is not qualified**.

The transport uses CA verification, exact certificate/role pins, fixed ALPN and
TLS 1.2, available on the examined native LibreSSL and container OpenSSL builds.
It has a closed method/role allowlist, one finite connection, bounded framing,
immutable encoded queues and request retirement. There is no reconnect or
automatic replay. Application authentication still uses the original wrapped
profile and original MAC bytes, verified by the Pi authority. TLS peer identity,
message authentication and authorization remain separate.

All original fields are mirrored: lossless width-checked integer strings,
exact UUID/tag octets, bounded UTF-8 strings and float32 bit strings, including
negative zero. Primitive floats normalize before signing. The ingress compares
original canonical bytes before and after generated ROS adaptation without
accessing a signing-store object. The gate remains responsible for MAC and
authority verification. No ingress device opener, serial writer, enrollment,
remote ARM or raw motor API is introduced. Static source checks are not a
service-UID or denied-process secret-access qualification.

Native timestamps and responder freshness are native-local; no VM timestamp
or map is copied. Original t0/t3 stay with the Pi caller and t1/t2 with the
native responder. Proxy, authentication, adaptation and transport consume the
original interval. No inverse map, RTT/2 assumption or re-stamping is added.
Only the Pi installs the original four-timestamp map. The original 20 Hz
pacing, skipped-slot behavior, 150 ms valid-silence ceiling, 250 ms TTL and all
v10 evidence/trust/dispatch/challenge/lease/watchdog constraints remain intact.
A permit does not renew an installed command lease.

### Required registration and isolated evidence

Eleven required check groups, bounds, abort rules and the conditional pair
order were recorded **before** the first check. The existing image was used
with `--pull=never` and `--network none`: no ports, devices or control sockets,
read-only lab sources, dropped capabilities, 1536 MiB/128-process container
ceilings, only the original interface package compiled in scratch and an owned
temporary internal router. The existing router and VM were not restarted.

| Check scope | Result and limit |
| --- | --- |
| Native application/loopback suite | **11/11 PASS**: valid mTLS and wrong-CA, unapproved same-CA identity and absent-certificate denial; strict parsing/field widths; framing/sequence/context; deterministic backpressure/partial writes and original RPC deadlines; real TLS pair/clock and signed-byte/pacing checks; disconnect/retirement; exact terminal; static API exclusion; immutable priority queue; private configuration and native clock expiry; missing evidence stays INCOMPLETE. |
| Existing Linux image, affected application suite | **11/11 PASS** with OpenSSL; native tests separately used LibreSSL. This is not a measured native-to-Pi or cross-OS TLS connection. |
| Generated ROS interfaces and internal graph | **4/4 PASS**: sixteen complete endpoint shapes through original generated CDR; pair/clock proxy, capabilities/query, admission and feedback; one service-stop, topic-stop and action-cancel endpoint traversal, each with a single ABORTED/STATUS_UNKNOWN terminal and `stopped_confirmed=false`. Each graph receives one authenticated permit; none is a v10 useful-continuity control. |
| Corrected aggregate | Unchanged **5/5 PASS** regressions, including rejection of a completed offer whose numeric cutoff preceded the planned stop. The new read-only wrapper additionally requires explicit offer/stop/observation bounds, complete provenance, original deadlines/accepted leases, terminal uniqueness and no rearm; missing joins are INCOMPLETE. |
| Affected UTF-8 follow-up | Native **1/1**, Linux **2/2 PASS**, including all sixteen CDR shapes, after removing an overly restrictive ASCII-only conversion. Unaffected favorable suites were retained. |

A final affected evaluator check also passes for absent, malformed, null and
negative-timestamp evidence. Complete accepted-command/dispatch coverage is
required in addition to the unchanged aggregate; no missing join becomes PASS.

Every attempt remains recorded. The first native run had five passes and two
sandbox bind errors; one listener ResourceWarning is retained. The next two
TLS checks had one pass and one failed EOF assertion: a single immediate poll
could precede asynchronous disconnect. A finite closure-observation loop fixed
the assertion; its affected check then passed. This did not introduce a
transport retry or new authority. The first Linux setup exited before testing
because the ROS environment script is incompatible with shell `nounset`.
After fixing the new launcher, 16 checks passed. Subsequent transport/lifecycle
changes justified the 15-check affected run; all passed. Early native smoke
attempts predate the complete prototype source freeze and are not represented
as reproducible frozen A/B cases. No attempt is dropped or relabeled.

### Compatibility and remaining isolation blockers

The permit, pair/clock, query/capability/stop-service and action profiles retain
the original E2 settings; the implementation README records each endpoint.
**Stop-topic compatibility is blocked:** the canonical contract requires
`R4/L250`, while frozen v10 subscribes with reliable depth 8 and no lifespan.
Successful canonical-to-canonical routing in the synthetic graph cannot prove
that the frozen reader meets the canonical retention/expiry contract. Neither
the reader nor the requirement was changed, and the entry points reject live
activation. This conflict is recorded for owner review in
[R07](../platform/turtle-duo-review.md#r07-follow-up--native-prototype-stop-compatibility-blocker-31-dec-2026).

Application limits are explicit: 16 KiB frames; eight retained outbound
frames/128 KiB encoded payload, including one reserved stop/cancel slot; one
partial input frame; finite queues/work/IDs; 500 ms connect/handshake/RPC and
100 ms frame/write limits. Deterministic blocked-socket tests are not kernel
pressure measurements. Python/ROS object allocations, transient encoding,
TLS internals, kernel buffers, native RSS containment and scheduling remain
unqualified. An 8 KiB socket-buffer request is not a qualified effective bound.
Actual late-ROS/suspension and full new-upstream/v10-downstream fault closure,
service UID/graph ACLs and secret-reader isolation also remain unqualified.
These gaps cannot be converted into a complete isolated PASS.

### Preflight, six positions and comparison disposition

**Preflight NOT RUN / NOT ELIGIBLE.** No Pi was contacted. Current owner
confirmation of healthy, ventilated compute-only power with no actuator serial
or traction path was not inferred from earlier sessions. Pi builds, real Wi-Fi
routes, router state, resource margins and boot continuity have no new reading.
The physical confirmation is requested only after the mandatory isolation gate
passes; there was no reason to contact or alter the Pi while blocked.

The conditional positions remain service stop **A→B**, topic stop **B→A** and
action cancel **A→B**, with fresh context/credentials per eventual case, two
seconds offered before planned stop and at least 1.5 seconds observation.
**All six are NOT RUN / BLOCKED; zero measurement registrations, attempts,
admissions, positive controls or completed cases.** No command/lease denominator
or useful-operation improvement is available. The conditional design is not an
executed-case manifest. No functional A failure was used to omit B; the campaign
never became eligible to begin. No F3 or full acceptance campaign was run.

No improvement can be attributed to this prototype or exclusively to Colima.
An eventual A/B would change placement, native pairing/clock, transport,
security, serialization/adaptation and executor/resource context together.
The minimum justified next step is owner review of the stop compatibility
conflict and a narrowly scoped completion of the remaining isolated evidence,
before current Pi confirmation, read-only preflight and actual case registration.

### Preservation and cleanup

The 113-file pre-work checkpoint covers E1, existing E2 source, the paused hook
and original JSON aggregates. At the pre-document check 112 were byte-identical;
the other change was a concurrent review-document update, preserved in full.
Frozen runtime code and current corrected analysis match their separately
recorded v10/analysis-v11 hashes. The two historical runtime-manifest evaluator
hashes still have their already-recorded analysis-v11 overrides; they were not
silently treated as current runtime changes. Historical raw captures were not
rehashed or modified. Existing report/review prefixes are preserved before
these append-only records, and unrelated working-tree changes remain untouched.

Temporary native synthetic-material trees remaining: **zero**. All owned
container runs exited and auto-removed; postflight found zero containers of the
existing image and its image hash unchanged. Internal routers, compiled scratch
and synthetic certificates/keys disappeared with their owned container or
temporary tree. Complete new captures and manifests remain owner-only. No
system trust installation, production provisioning, persistent runtime/network
change, purchase, physical activity, commit or push occurred.
