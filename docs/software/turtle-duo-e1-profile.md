# Turtle Duo E1 — isolated reference integration profile

**26 December 2026 · Reference software profile 1; serial profile 2.**
**27 December 2026 amendment:** wrapped-only motion authentication and synthetic adapter corrections implemented; explicitly approved clock-a2 accepts either causally proven protection order. New directed clock cases 6/6, Linux boundaries 7/7 and retained Jazzy 13/13 PASS. **A PASS / ACCEPTED for this isolated reference scope; B/C/D OPEN.** No safety deadline/margin or wire profile changed. See the [A decision](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance).
This specifies the implementation exercised by the software contract lab. It
is not device provisioning, a released firmware transport, a production ROS
security deployment, or physical safety qualification. The
[contracts](turtle-duo-ros2-contracts.md) remain the safety authority and the
[results](turtle-duo-phase2-results.md) decide acceptance. An implementation
choice here cannot raise a safety limit or remove an acceptance requirement.

## TL;DR

Defines authentication, clock trust, message exchange and command expiry for the isolated motion-control software. Tests validate both protective responses to clock faults; acceptance covers only this software configuration, not the physical robot.

## Roles and trust boundary

<a id="clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026"></a>

### Clock-fault acceptance clock-a2 — explicitly approved 27 Dec 2026

I approved removal of the fixed `trust_effect_ns <= cutoff` ordering
requirement. This is a prospective correction of the causal acceptance criterion,
not an extension of authority or a retrospective PASS of old tests. Applicable
leases/watchdog/silence remain bounded by **150 ms**, original map/RPC bounds
remain 1000/500 ms, and the 5 ms conservative subtraction and 2.5/2.5 ms
dispatch reserves are unchanged. B, C and D criteria are unchanged.

Qualify both reachable protection routes with the same positive control,
observed fault, numeric-output inhibition, actual trust-failure detection,
local grant retirement, denial of new invalid grants/permits, and no automatic
rearm/output after restored input. Missing effect or an incidental stop fails.

- **Trust loss during a still-valid lease:** identify the actual rejected
  authenticated clock response/discontinuity, a prior accepted MCU lease still
  valid at detection, grant retirement, and an actual inhibit applied to live
  numeric output before that lease expires. Correlate cutoff with that inhibit;
  retain the applicable 150 ms detection-to-inhibition ceiling. A generic
  exception followed by zero output is insufficient.
- **Preventive lease expiry before trust loss:** identify the actual omitted
  reply, original pending RPC/map bound, immutable clock-limited command,
  matching accepted MCU sequence/lease, and actual lease-due cutoff. The lease
  must remain conservatively earlier than that clock bound; cutoff must occur
  within it. Then observe real clock invalidation and local retirement, with
  no fabricated earlier trust marker. Do not infer this chain from a stop alone.

For response omission alone, commands inherit the original RPC/map minimum
and conservative margin; expiry-driven trust loss cannot occur while such a
lease remains valid. Scheduling past an expired lease does not make it valid.
That route is therefore not manufactured by extending the lease. An abrupt
authenticated clock discontinuity (`clock_step`) exercises trust loss during a
valid lease. The fault request time and actual omission/rejection stay separate;
the existing 1000 ms clock-case observation window never replaces a 150 ms
serial/watchdog lease.

Process tests must actually receive/reject both grant and permit probes in the
terminal parked state before and after input restoration. Fresh authenticated
clock recovery on the same reference Pi is additionally tested in deterministic
OFF-maintenance fixtures without an ARM edge: even valid new signatures cannot
revive the retired arm epoch. This is reference conformance, not deployed E2
service recovery or physical clock/timing qualification.

The locally controlled test supervisor creates synthetic credentials while the
virtual drive is OFF and selects exact Pi/edge boots, authority session and
clock-map identity. Only the caregiver gateway issues the fixture's single
bounded grant; an inference suggestion is never converted into authorization.
The Pi verifies grant, live permit, paired clock and original sensor evidence.
The private gateway only transports an already gated command. The mock MCU
and separate latch/watchdog process retain independent vetoes. No process
has a network or hardware ARM endpoint. The supervisor's one local fixture
ARM message is not a deployable protocol.

The ROS launcher uses the existing Jazzy image, network none, only loopback,
domain 187, a synthetic namespace, dropped capabilities, no-new-privileges,
read-only source and no devices/socket/configuration from the robot. The
process lab uses freshly allocated Linux PTYs only. It cannot accept a device
path. No physical phases are prerequisites.

SO_PEERCRED authenticates the exact supervisor-selected PID and UID at each
private connection; mode 0700 directories and 0600 sockets are additional
checks. A second peer cannot replace the accepted writer. PID binding is
valid only while that process is supervised: restart must retire the old
connection, boot, session, clock and goal. Discovery names and RMW metadata
are never authenticated principals. In particular, this profile does not
qualify a Zenoh/SROS2 ACL, an adversarial same-UID host, a compromised gateway,
or an administrator that can read all process memory. Production deployment
requires separate service identities and a reviewed keystore/ACL integration;
these are explicit unverified boundaries, not claims made by the lab.

## Canonical bytes and version negotiation

HMAC-SHA256 is supplied by Python's standard library and independently by
OpenSSL in the C++ oracle. Tags are exactly 32 bytes and comparisons use the
standard constant-time comparator. Keys are random 32-byte synthetic values.
No custom cryptographic primitive is implemented. CRC-32C is transport error
detection only and never authenticates authority.

All integers use their declared unsigned width and little-endian order.
IDs are exact nonzero 16-byte values. ASCII strings have a one-byte byte
length, no terminator, and their declared bounds. Domains include their
final NUL byte. No native struct padding, JSON, CDR padding, wall clock or
ROS/system timestamp is authenticated implicitly.

The existing grant and permit canonical forms in `lab/contracts.py` are
retained exactly. Context order is robot boot, MCU boot, edge boot, arm
epoch, grant ID, goal ID and authority session. Primitive order is kind u8,
distance/angle/linear/angular limits as four IEEE-754 binary64 values,
duration u32, required-modality bits u32 and footprint string. Each motion
float is normalized to its ROS binary32 wire value **before** promotion to
binary64 and signing. Finite, supported bounds are independently checked;
NaN/infinity/unknown controls are not valid canonical inputs. Signed zero
preserves its encoded sign. Grants also cover policy/key IDs, original issue
and admission-deadline times, map and nonce. Permits cover strictly
increasing u64 sequence, original creation time, u16 TTL, map, trace and
key ID. Refer to the implementation for the exact existing domain strings.

The additional profile envelope is:

```text
"QUILLO-E1/AUTH\0"
revision_length:u8, revision:ASCII = "quillo-e1-hmac-sha256-v1"
profile:u16 = 1, kind:u16, credential_epoch:u32
session[16], pi_boot[16], edge_boot[16], clock_map_id[16]
payload_length:u16, payload[0..1024]
```

Kinds are request-clock=1, reply-clock=2, grant=3, permit=4. Pair proofs
use request/reply domains over `"PAIR/1\0" + challenge[16]`. Clock payloads
are nonce[16], t0/t1/t2 u64; request t1/t2 are zero. Version/profile/revision,
roles, epoch, both boots, session, map and every payload byte are covered.
Unknown profiles, malformed bounds, unpaired data, reflected proofs and
mismatched identities fail closed. There is no unauthenticated downgrade.
My decision (27 Dec 2026): all E1 ROS and private-process grant and permit
tags MUST use the above envelope with kind 3 or 4 respectively and the
negotiated credential epoch, session, boots and map. The original grant/permit
canonical bytes are payload, not a second accepted MAC form. There is no dual
verification or downgrade; the compact fixture IPC and unchanged ROS IDL
carry tags and reconstruct the binding from the checked pair. Historical
memory-only corpus and oracle retain unwrapped vectors; they are not endpoints.
The edge signs only under a paired context; the Pi requires a current
authenticated map and credential and verifies each tag. The live process gate
rechecks original deadline/health at its decision time after authentication;
a delayed valid permit cannot revive an expired context. The oracle compares eight fixed **public synthetic** canonical/tag vectors;
it is finite cross-language evidence, not an independent security audit or
a full C++ runtime implementation.

Package `quillo_interfaces_v1` 1.1.0 adds `PairSession` and
`AuthenticatedClockExchange` without editing the original 22 source
interfaces. Motion schema remains 1.0; security profile negotiation is
separate. The old unauthenticated `ClockExchange` type is retained for
compatibility and cannot install an authorization map. Capabilities and
IDL hashes are compatibility diagnostics, never permission to move.

## Pairing, authenticated clock and credential lifecycle

Local OFF maintenance selects the identity/credential before pairing. The
Pi and edge exchange distinct proofs of possession for the fresh locally
selected challenge, session and map. ROS pairing requests cannot enroll a
new identity or choose a credential. Replaying a completed pair does not
create a new authorized session. Pairing never arms.

A paired Pi sends one nonce/t0 request at a time; the edge verifies it and
returns signed t1/t2 and the same binding. The Pi records t3 locally, consumes
the pending request even on failure, and installs only the authenticated
four-timestamp interval. No symmetric-delay assumption or sender-provided
t3 is used. Original 500 ms RPC, 1000 ms map age, 50 ms uncertainty and drift
checks remain. Malformed/tampered responses clear the map and inhibit;
clock recovery cannot extend an existing permit deadline or rearm.

The reference filesystem backend checks owner/mode, refuses symlinks, writes
bounded fixed records with exclusive creation, fsync and atomic replacement,
and validates epoch and monotonic lifetime on use. A store is local to the
isolated container and removed with it. Production credentials are never
created, imported, printed, persisted in the repository or passed to a model.
Provision/rotation require local OFF maintenance; revocation is stop-only.
Expiry, rotation, revocation, key-file loss or invalid permissions retire the
pair and clock. A later fresh key/session cannot revive a retired arm epoch.
A durable generation/active-state record acts as a revocation tombstone before
key deletion; interrupted mismatched key/state commits fail closed across
restart. The file backend is not an OS keystore, anti-rollback secure element, or
verified production revocation distribution service. Review those concrete
integration choices before any deployment; do not describe an ephemeral lab
credential as a production credential lifecycle release.

## Private IPC and serial profile 2

A SOCK_SEQPACKET command is bounded to 512 bytes. The local header contains
all 112 context bytes, gate boot[16], serial session[16], u64 sequence,
original Pi creation and deadline u64. The body is a complete validated
serial packet. The deadline must be positive, no later than 150 ms from
creation, and bounded by every original upstream deadline. The single immutable minimum
includes the original permit and local goal bounds, snapshot expiry, aggregate
evidence and each required beam expiry, authenticated map age/error bound and
the checked boot-local credential expiry and outstanding clock RPC deadline
(if any). The grant admission deadline gates admission, not a renewed goal
TTL. The already-existing 5 ms margin and staged queue/serial reserve remain;
map renewal or a fresher observation cannot extend queued bytes. The local
credential decision is not instantaneous distributed revocation; actual
keystore/revocation propagation and scheduling qualification remain E2. Missing/wrong
context, future, replayed, expired or unknown input cannot renew it. A single
latest slot replaces queue growth; an eight-packet drain cap and kernel
backpressure inhibit. INHIBIT dominates a batch and permanently retires the
slot until a fresh local session. The deadline is checked again immediately
before the serial write; receipt never re-stamps creation. An async write or
ACK is not reported as proof of physical stop.

The sole serial gateway inherits the supervisor-created slave; the fake MCU
owns the master. All other children close those descriptors. TIOCEXCL denies
a second open and flock supplies cooperating-owner exclusion. Descriptor
closure is idempotent so an old wrapper cannot close a reused descriptor.
No arbitrary device opener is provided. Production board USB permissions,
firmware, baud/jitter and pinout remain unverified.

Profile 2 keeps the 24-byte little-endian header
`version:u8,type:u8,length:u16,session[16],seq:u32`, payload and CRC-32C u32.
COBS plus zero delimiters bound decoded size to 192 bytes (194 encoded).
The parser has one bounded partial slot, a 25 ms partial timeout [H], overflow
and CRC/type/length rejection, and delimiter resynchronization. Invalid bytes
never enter the safety model or refresh a lease. The 25 ms hypothesis allows
about 17 ms for a maximum frame at the proposed UART rate plus 8 ms margin,
and remains below a lease; actual board/USB timing is unverified. Sequence zero/wrap, wrong
session/direction and stale handshake are rejected. Version 1's original
three-frame memory codec remains intact for historical regressions.

`lab/serial_protocol.py` gives fixed layouts for all eleven types:

| Type | Payload and gate |
| --- | --- |
| HELLO / HELLO_ACK | Exact Pi/MCU boots, nonce, qualified revision and capabilities; new handshake clears old authority |
| REGISTER | Complete arm/grant/goal IDs, challenge, remaining lease, duration/distance/speed, primitive/modality/revision and angle/angular bound; atomic valid forward-only profile |
| COMMAND | Registered goal, challenge, lease, linear/angular values, remaining distance/turn/time; unchanged independent MCU caps/deadlines |
| INHIBIT | Bounded reason, priority, clears latch; never grants permission |
| STATE | Original MCU tick, epoch/state/fault and OFF/armed/drive/NC bits, command ACK/age, wheel counts/speeds/validity, pack voltage/validity and stop confirmation |
| RANGES | Fixed four slots with explicit count, own zone/tick/validity/value; missing/no echo is unknown, unused slots zero |
| EVENT | Original tick, counter, reason/context and scoped event ID; does not delay control |
| CHALLENGE | Single-use counter and original creation/expiry, no more than 150 ms; no more than one live challenge |
| ACK / FAULT | Reference/result/reason/deadline or fault tick/reason/bits; no lease renewal |

The synthetic STATE/RANGES adapter requires a known matching armed epoch,
OFF false, all four NC bits closed, no fault, drive bit consistent with
positive numeric audit, noncontradictory mode/stop confirmation, valid wheel
and pack flags, positive synthetic pack value, bounded equal forward wheel
speeds, and a fresh command reference/age for EXECUTING. Unexpected execution
without a local grant is a veto. The adapter preserves each zone identity and
acquisition tick (aligned synthetic clock with existing 2 ms conservative
translation); missing, unknown, future or stale data is non-permissive.
Nonzero encoder counts are explicitly unsupported in this reference fixture,
not converted to fabricated travel. Actual wheel conversion, no-progress
threshold, pack thresholds, and physical sensor qualification are later;
the memory reference independently exercises no-progress/overspeed/travel
vetoes. EVENT and inhibit reason are diagnostic in this fixture, not grant
authority; FAULT and contradictory telemetry veto. INHIBIT retires local
authority before any I/O and permanently retires the private slot; a partial
write or failed inhibit cannot produce confirmation or restore the context
through a late ACK.

The process adapter translates qualified forward-only profile-2 commands
into the original FakeMCU state machine, preserving complete IDs and original
caps. Registration duration and COMMAND remaining time are anchored at the
original challenge in this aligned synthetic profile, never at receipt; the
remaining time and remaining distance can only tighten existing local goal
bounds. Zero remaining distance is rejected rather than authorizing a command.
The MCU decision samples time after codec work. Unsupported turn/modalities/revision cannot be silently reduced into a
forward command. This is a Python reference parser, not allocation-free MCU
firmware. Serial throughput and a C/C++ streaming peer remain unqualified.

The live-process experiment schedules fresh state/ranges with challenges,
uses a more conservative 0.20 m/s² ramp below the original MCU cap, and
retains original 20 Hz maximum command pacing and expiry checks. Additional
20 ms operating windows for state/challenge freshness are stricter than the
original 100/50 ms guards. The virtual independent watchdog anticipates its
150 ms deadline by 5 ms to reserve scheduling margin; the observed acceptance
limit remains 150 ms. Its final loop is a minimal native C++ process using an
anonymous inherited shared page, actual lock-free 64-bit system atomics and
absolute monotonic waits. No Python semaphore, interpreter, file IO or logging
is needed to clear the latch. This removes killed-owner lock dependencies,
but cannot remove Linux/vCPU descheduling. A reproduced native 150.768 ms
cutoff remains failed evidence; a finite passing campaign cannot erase it. These are experimental scheduling choices, not changes
to defaults or evidence about hardware response. OS stalls may still cause
safe premature inhibition; any such control run is a FAIL, not successful
fault injection.

## Failure and teardown evidence

The process rig starts each case with an authorized positive numeric audit
and a continuously positive 250 ms control window. It then injects actual
SIGSTOP/SIGKILL/restart or virtual transport/credential/clock faults. The
independent latch must clear, numeric effective output must become zero,
and restoration/queued old context must not restart. MCU/serial faults keep
the 150 ms observation ceiling; clock cases additionally respect original
map expiry/RPC bounds. No hard-real-time or stationary-wheel claim follows.
Each fault class requires ten fresh cases; partial matrices are not PASS.
The results record failures and actual completed counts.

For the installed Jazzy executor, teardown stops selecting node callbacks,
waits for already submitted callbacks **while their entities and guard are
alive**, retrieves their real results, then shuts down the executor and
destroys the action/node/context. Callback exceptions and timeout propagate.
The `_futures` collection is a narrow, pinned-rclpy integration seam; an
implementation upgrade requires this regression again. There is no warning
filter, monkey patch or suppressed callback error. The launcher fails on
unretrieved/destroyable/traceback shutdown diagnostics. Functional action
completion alone cannot certify clean teardown.


## Production security review — 26 December 2026

**Phase allocation clarified 27 December 2026:** this table lists production
release obligations; it does not make every deployable security feature a
mandatory E1 implementation. See the [focused engineering disposition](turtle-duo-e1-engineering-review.md#5-security-profile-e1-obligation-versus-integration-release)
for required E1 reference-policy/lifecycle/negative evidence, E2 deployment
identity/ACL/keystore/persistence enforcement and later physical integration.
The earlier inference that “testable before hardware” implies “mandatory in E1”
is superseded. No production requirement is waived; production remains blocked.

This is a source-level review of the reference implementation and its executed
negative corpus. It approves no deployed identity, key or router configuration.
The production release decision is **BLOCKED**. The following decisions can be
reviewed without hardware; the remaining implementation gates must not be
silently moved to physical testing or treated as solved by a keystore label.

| Boundary / decision | Validated now | Required before production deployment |
| --- | --- | --- |
| Authority roles | Inference has no enrollment, ARM or actuator endpoint. Gate checks the complete original context, caregiver grant and live permit. Domain-separated pair/clock transcripts and semantic canonicalization have independent finite vectors. | Separate OS service identities for gate, serial gateway, caregiver gateway, inference and router. Only the trusted gate and caregiver gateway may access their authority credential. The shared-key trust model necessarily trusts the gate; it does not prove which holder created a tag. Review and approve that trust model explicitly. |
| Local IPC | Exact supervised PID/UID, one accepted writer, bounded packets and original deadlines, deny second peer; actual Linux negative tests. | Enforce per-service UID/socket ownership, service supervision and restart identity binding in a deployment fixture. The current single-UID container cannot establish hostile same-UID isolation. Mode bits and discovery metadata are insufficient. |
| ROS / router | Localhost-only, network-none synthetic endpoints; negative payload/QoS guards. | An authenticated transport/graph policy with default-deny role and endpoint allowlists, including generated action/service subtopics. Test unauthorized principals, reconnect, revocation, expired credentials and discovery leakage using the selected middleware/version in software before deployment. No Zenoh/SROS2 ACL has been installed or certified here. |
| Credential custody | Random synthetic keys, owner/mode/no-follow checks, bounded records, atomic writes, tombstone-before-delete, reopen/torn-write tests, expiry/rotation/revoke retire sessions. | Select and implement the keystore/service integration and least-privilege reader policy; protect generation/tombstone rollback, serialize maintenance writers, prevent key export/logging/core dumps as required by the approved threat model, and verify recovery. Restoring an old complete store is outside the reference backend's protection. |
| Time / reboot | Authenticated four-timestamp intervals with receiver-local t3, bounded age/error and no receipt-based lease extension. Each lab store lives within one container/steady-clock boot. | Bind persistent credential lifetime to a trusted boot/lifetime policy. Stored monotonic start/end values alone are not a cross-reboot expiry mechanism. Deny old authority on reboot and validate any re-enrollment/secure-time design in a simulated deployment. |
| Enrollment / maintenance | Lab caller must supply local-maintenance and drive-OFF preconditions; remote pairing cannot enroll a new identity or arm. | Replace fixture booleans with a trusted local maintenance boundary and independently established OFF state. Define recovery, operator confirmation and revocation distribution. Validate software denial paths now; verify actual switch/electrical state later on released hardware. |
| Serial / MCU | Fresh exclusive PTY, complete eleven-type Python parser, strict session/sequence/context, fail-closed asynchronous ACK handling and independent synthetic inhibit. | Deploy and cross-test the actual streaming firmware/parser and exclusive device permissions. Physical USB/UART behavior, electrical defaults, latch/watchdog timing, braking and switch faults require separate hardware qualification. CRC is never authentication against a malicious authorized host. |
| Availability / real time | Actual process faults and monotonic cutoff edges are measured; all misses remain failures. | Host/VM scheduling cannot establish a hardware cutoff guarantee. Firmware and an electrically independent watchdog must be qualified against the original ceiling under the applicable load/fault envelope. No software result authorizes movement. |

Review outcome: canonical/profile negotiation and the isolated credential
lifecycle have concrete software evidence. Production deployment still lacks a
selected, enforced and adversarially tested identity/keystore/graph policy and
persistent reboot/rollback handling. Those are **software security blockers
that can be addressed before hardware**, not excuses to depend on phases 0/1.
Physical OFF/ARM, electrical watchdog and real serial timing are distinct later
hardware gates. Neither category is waived. Until the mandatory production
profile decision is resolved, do not mark the overall E1 review complete merely
because a finite process campaign passes.


## Process-fixture timing corrections

The supervisor now waits for the MCU HELLO, the gateway's validated HELLO_ACK,
and authenticated pairing/clock installation before issuing its single local
ARM edge. The virtual serial fixture sends its initial HELLO once: absent
confirmation fails startup instead of retrying a reset-producing handshake
after ARM. A received new/repeated HELLO still retires authority through the
unchanged MCU state machine; handshake safety was not made permissive.

The original Pi generation timestamp is retained in the private command header
and pending ACK entry. Transport work and ACK latency cannot move the 20 Hz
pacing or acceleration history. The upstream deadline is still bounded and
checked again before serial write. The conservative 0.20 m/s² ramp, 20 ms
operating freshness windows, original 50/100 ms native guards, 250 ms positive
control and 150 ms cutoff acceptance are unchanged.

Shared fixture cells and control events use verified lock-free system atomics:
a SIGKILL/SIGSTOP victim cannot retain a Python semaphore needed by another
role or the supervisor. ARM publishes the original heartbeat deadline before
releasing the active latch; a missing/invalid heartbeat fails closed. Only the
local fixture can publish an epoch, and a cleared epoch is permanently retired.
The native watchdog has no ARM API and no device/network access.

Each role retains a bounded single-writer event ring and maximum loop wall/CPU
gap. Failure records include command/challenge/map/ACK and GC phase events;
Linux schedstat values at a maximum gap are cumulative, not the wait time of
that individual gap. Native watchdog traces report loop wall/CPU gaps, original
target, wakeup and actual atomic-cutoff edge. A zero schedstat vector for that
native role means unavailable, not zero scheduler delay. SCHED_OTHER, nanosecond
clock resolution and no cgroup CPU quota are environment facts, not real-time
guarantees. Wall minus thread CPU includes sleep/blocking/descheduling; neither
that difference nor guest schedstat identifies host hypervisor steal precisely.


### Unused-challenge starvation regression

The process-only MCU adapter now retires an unused challenge after the existing
20 ms operating freshness window and advertises that shorter original expiry.
It issues a **different increasing counter**, never a new timestamp for the same
challenge. The gate preserves the original creation/expiry rather than treating
late delivery as a fresh receipt. There is still at most one outstanding
challenge. A command with an expired/replaced counter fails closed.

This resolves a protocol dead end: previously, after missing the 20 ms window,
the receiver waited up to 150 ms for the unusable outstanding challenge while
the registered goal's approximately 80–90 ms lease expired. New counters carry
no grant, permit, command or heartbeat authority. Neither requesting nor issuing
them changes the current lease or goal deadline; deterministic tests repeatedly
issue replacements through the unchanged lease expiry and require zero output.
Recovery requires a fresh valid command under the original live authority,
20 Hz pacing, independent MCU caps and all original deadlines. The four original
native model/contract/codec files retain their defaults and source hashes.


Retained root-cause campaign boundary (before the focused review): 258 PASS / 2 FAIL. A
positive control loses a challenge in transit after its original expiry; a
native MCU-kill case cuts at 161.562622 ms after waking 17.809239 ms late. These
remain mandatory failures under the unchanged criteria. The private command
deadline is bounded by the challenge's original expiry as well as every original
upstream deadline, and checked before actual send. No transport-latency guarantee
is inferred from that fail-closed check. Under the then-retained gate, a qualified bounded-execution virtual fixture was
still needed; later electrical qualification cannot retroactively pass the
failed E1 matrix.


**Reading the following dated history:** the staged-dispatch hypothesis and subsequent intermediate OPEN decisions below precede the final clock-a2 acceptance stated at the top. They are retained with their original criteria and results; they do not reopen A or relax B/C/D.

## Staged dispatch operating hypothesis — 27 December 2026

The focused review corrects proposal/enqueue/ACK accounting and the allocation
of the existing **5 ms total dispatch reserve [H]**. It is split into **2.5 ms
queue + 2.5 ms serial [H]**, an equal initial allocation without a measured
bound. Gate admission is earlier than the immutable gateway write deadline;
that write deadline is earlier than the unchanged challenge expiry. Using the
same deadline for admission and write would provide no minimum queue slack.
Original upstream authority deadlines/margins, 20 ms challenge lifetime, 50 ms
sender pacing, 45 ms MCU minimum and 150 ms cutoff acceptance are unchanged.

A near-expiry proposal remains unsent and cannot advance send/ACK history.
The current lease can expire while waiting; no faulted epoch can resume. New
check/return traces distinguish actual enqueue bounds from post-enqueue events.
Conditional deterministic tests pass; the final real-process matrix is
**251/260 PASS, 9 FAIL**, including cutoffs of 151.574682 and 150.068348 ms.
The native watchdog path is unchanged, and the historical 161.562622 ms FAIL
still demonstrates an unsupported execution bound. No amount of budget
arithmetic qualifies an unmeasured OS/VM/credential-IO envelope.
The [focused review](turtle-duo-e1-engineering-review.md) records the historical
NO-GO under the then-mandatory process-matrix gate. The explicitly approved
[prospective A–D allocation](../platform/turtle-duo-roadmap.md#acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026)
now governs progression. E1/A remains OPEN on the IR-S1–S4 and coverage
checklist; complete Colima timing success is not a prerequisite to physically
disconnected work. The original matrix, its criteria and all FAILs remain.
At the gate-amendment date the independent review's IR-S1 runtime/profile mismatch was an open project
decision in [R12](../platform/turtle-duo-review.md#r12-acceptance-gate-realignment--owner-approved-27-dec-2026).
No canonical wire form, numerical limit, profile version or implementation is
changed by this gate amendment.

**Subsequent 27 Dec A attempt:** R12 now records the explicitly approved wrapped-only
decision and the [results](turtle-duo-phase2-results.md#27-december-2026--dimension-a-semantic-and-functional-closure-attempt)
record native PASS, required live integration NOT RUN and A FAIL/OPEN. The
historical process matrix above is unchanged.

**Later 27 Dec live integration:** the [directed validation decision](turtle-duo-phase2-results.md#27-december-2026--directed-a-integration-validation-and-acceptance-decision)
records actual Linux/Jazzy execution and all four new process failures. Daemon
access is resolved; A is still NOT ACCEPTED because the clock-loss causal chain
was not demonstrated. No profile, implementation or temporal criterion changed.

**Later focused clock-loss investigation:** the [new causal sequence](turtle-duo-phase2-results.md#27-december-2026--clock-loss-causal-investigation)
is now observed in three fresh cases. The original conservative immutable
deadline can end the MCU lease before the map expires; true trust rejection
therefore follows the cutoff in those cases. The existing ordering predicate
still fails, is not replaced here, and A is not accepted. The final separate
bad-MAC campaign is 3/3 PASS; the older pre-injection B failure remains unchanged.

**Subsequent approval and validation:** clock-a2 above resolves the fixed
ordering conflict prospectively. [New directed evidence](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance)
passes both reachable routes (6/6), including invalid-authority denial and no
automatic resume, and A is accepted for the reference scope. Every historical
FAIL and all production/B/C/D obligations above remain unchanged.
