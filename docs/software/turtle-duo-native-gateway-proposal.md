# Turtle Duo V1 — native authorization gateway and authenticated Pi ingress

**31 December 2026 · PROPOSED / NOT APPROVED · Static analysis only.**

This review option does not replace the [current architecture](turtle-duo-distributed-architecture.md), authorize implementation or demonstrate availability. **B remains OPEN / NO-GO; F3 remains unqualified; E1/A retains its accepted isolated scope; C/D are unchanged.** Existing hook code and evidence are preserved; that instrumentation branch is paused, with original-handle access, ABI, ownership and destruction unresolved.

## Proposed boundary

```text
Mac native: synthetic caregiver authorization gateway (not inference/AV)
       ⇅ existing Wi-Fi · bounded application frames over mutually authenticated TLS
Pi: ingress/typed ROS adapter ⇄ original quillo_interfaces_v1 endpoints
                                    ↓ gate v10 / local controller
                              private IPC → gateway → disconnected stub
Mac inference/AV: separate, non-authoritative; optional Colima tooling outside this path
```

The minimum option removes the Mac ROS participant, container executor and Colima virtual network/NAT from the authorization path. It retains Pi ROS 2 Jazzy, pinned Zenoh/RMW, typed actions/services/topics, gate, evidence, IPC and stub. Native OS scheduling, Wi-Fi, router, TLS/TCP buffering and Pi middleware/executor delays remain. Colima may retain unrelated tools; no native macOS rclpy installation is assumed.

| Component / trust boundary | Proposed responsibility and concrete change | Authority limit / dependency |
| --- | --- | --- |
| Native synthetic gateway | New finite E2 entry point: own pair, clock responder, single bounded grant and paced live permits; receive action outcomes | Separate process and secret readers from F4/AV; never turn inference output into authorization |
| Authenticated connection | Mac initiates one bidirectional TCP/TLS channel to allowlisted Pi ingress; dedicated control traffic only | Python standard-library `ssl`, `socket`, `struct`, `json`; TLS capability and compatible versions unverified locally |
| Pi ingress | New ROS node: publish permits/stop; action client and query/stop clients; proxy `clock/pair` and `clock/exchange` services back to native Mac | No Mac signing key required by adapter; no grant/permit generation, serial access, ARM endpoint or arbitrary ROS proxy |
| Pi authority and downstream | Preserve v10 decisions, original typed interfaces/QoS, exclusive private IPC/gateway and fresh disconnected PTY stub | Gate still verifies original authority; existing graph/service ACL qualification remains pending |
| Portable reuse | `lab/contracts.py`, `lab/security.py` Pair/ClockPacket/canonical MAC logic; conversion semantics from `ros_roundtrip.py`; E2 emitter/pacing and corrected analysis rules | New entry points must isolate portable helpers from Linux guards/imports; do not run E1/E2 launchers on macOS, modify E1 or reuse its fixture ARM as enrollment |

Standard mutually authenticated TLS with locally pinned peer identities is the proposed connection mechanism, not new cryptography. TLS authenticates peers and records and provides confidentiality/integrity in transit. Existing application HMACs authenticate pairing, clock and each grant/permit independently of the connection. Neither TLS nor a valid MAC grants motion: the paired context, caregiver grant, live permit and local gates must all pass. Original stop/action/status messages lacking an application MAC stay connection-authenticated; no new E1 MAC kind is invented. Their method/role ACL and exact goal binding are mandatory pending integration work.

Certificates/trust stores, endpoint allowlists, TLS configuration, production service identities and provisioning do **not** presently follow from documented dependencies. They are blockers before activation, not assumed installations. No purchases or network changes are proposed; the accumulated €500 cap and reserve remain unchanged.

## Contracts and adaptation

The [E1 profile](turtle-duo-e1-profile.md#canonical-bytes-and-version-negotiation) and [ROS contracts](turtle-duo-ros2-contracts.md) remain normative. Preserve motion schema 1.0, interface package 1.1.0 and manifest/type hashes; profile 1, revision `quillo-e1-hmac-sha256-v1`, exact domains, wrapped-only kinds 3/4, 32-byte HMAC-SHA256 tags, credential epochs, all seven context UUIDs, nonce/map/trace IDs and original timestamps. No legacy MAC fallback, field omission or widened primitive is permitted.

| Flow: sender → receiver | Signer / verifier and clock | Format, typed endpoint and result |
| --- | --- | --- |
| Pair/context: Pi → Mac → Pi | Pi and Mac produce distinct possession proofs; each checks peer proof, local credential lifetime and exact selected binding | Unchanged `PairSession`; local OFF maintenance selects boots/session/map/challenge/epoch. Adapter relays; pairing cannot enroll, ARM or restore authority |
| Clock: Pi → Mac → Pi | Pi signs request; Mac verifies and signs reply; Pi verifies/consumes pending nonce | `AuthenticatedClockExchange`, kinds 1/2; original t0–t3 interval installs only fresh authenticated map; legacy exchange cannot install one |
| Grant/admission: Mac → Pi | Mac signs; Pi gate verifies with Pi-local current credential/map | Full `ExecutePrimitive.Goal`, nested Grant and primitive/context consistency; one bounded supported synthetic forward goal, no queue; admission or denial returned |
| Live permit/renewal: Mac → Pi | Mac creates/signs each fresh permit at native monotonic time; gate verifies original tag and deadline | `MotionPermit` → `motion/permit`; new sequence and live authorization required. Legitimate receipt updates only original permitted authority state, never an installed command lease |
| Feedback/query/terminal: Pi → Mac | Pi authoritative source; TLS peer/record verified by Mac; preserve SampleMeta clock/validity | Original feedback, `GetMotionState`, action result/status and IDs; terminal once. v10 unconfirmed termination remains ABORTED/STATUS_UNKNOWN, `stopped_confirmed=false` |
| Cancel/stop: Mac → Pi | TLS-authenticated, role-allowed Mac request; Pi checks exact live goal/context or idempotent request ID | Original action cancel, `StopRequest` and `RequestStop`; immediate supplemental inhibit. Acceptance/ACK is not physical stop confirmation |
| Withdrawal/reconnect/replacement | Each endpoint checks local revocation/expiry; gate retires. New TLS identity alone has no authority | Close invalidates pending requests; no replay/re-execution. Explicit supervised OFF replacement requires fresh credentials/context/pair/map and usable parked-state verification; retired arm remains retired |

Proposed outer framing is a length-prefixed, versioned strict JSON field mirror, with allowlisted method, direction, request ID and connection-local sequence bound to the paired session. Cap before allocation; reject duplicates/unknown control fields. UUIDs/tags are exact hex bytes, unsigned integers lossless decimal strings with original width checks, and floating fields exact IEEE-754 binary32 bit strings decoded to ROS floats. Preserve signed zero; reject nonfinite/unsupported values. Normalize primitive floats **before Mac signing**, as the original profile requires. JSON is not the MAC encoding: reconstruct the unchanged canonical little-endian payload/envelope and require byte equality through adaptation. Every nested field, validity flag, reason, action ID and terminal outcome must round-trip; inability to preserve one blocks this variant.

Pi proxies keep the original service ownership semantics: pair/clock answers originate at the Mac; the ingress merely bridges Pi ROS requests and responses. Requests cannot claim Mac timestamps. There is no generic remote motor proposal or direct velocity API.

## Temporal budget and bounded work

The full budget is **native creation → signing/credential read → sender queue → TLS/TCP/Wi-Fi → ingress reception/authentication → field adaptation → ROS publication → Pi take/validation → paced control → IPC → gateway write → stub acceptance**. All processing and queuing consumes original lifetime. No latency figures are assumed.

| Preserved constraint | Application to the proposed path |
| --- | --- |
| Permits 20 Hz; valid silence ≤150 ms; origin TTL ≤250 ms | Original 50 ms sender floor, skip missed slots without catch-up/retry; authenticated adaptation cannot re-stamp or extend expiry |
| Fresh clock | Original 500 ms RPC cap, 1000 ms map age, ≤50 ms uncertainty and 100 ppm drift bound; nominal 2 Hz exchange subject to original scheduling guards |
| Goal, credentials and evidence | Admission ≤5 s; accepted monotonic goal bound; boot-local credential expiry; original snapshot validity, aggregate/state 100 ms and each required beam 300 ms; no freshness inferred from adapter receipt |
| ROS | Permit BE/KEEP_LAST 1, volatile, deadline 100 ms, lifespan 250 ms, automatic liveliness 150 ms; existing E2 reliable/volatile depth-8 service/action settings retained; canonical stop-topic requirement remains R4/L250, actual fixture compatibility pending review |
| Control/serial | Pi release floor 50 ms, stub acceptance floor 45 ms; original <20 ms challenge/snapshot operating windows, challenge ceiling 150 ms, lease/watchdog ≤150 ms; 5 ms margin and staged 2.5/2.5 ms queue/serial reserves unchanged |

Native and VM clocks are distinct. Select fresh native edge boot/pair/map; never copy VM credential timestamps or maps. Capture t0 in Pi `Pair.begin` before the ROS call; t1 at native responder entry, t2 at original reply construction, t3 at Pi response consumption before `Pair.finish`. Both ROS proxy legs, queues, authentication and Wi-Fi remain inside the exchange interval; post-t2 signing/transmission and pre-t3 scheduling are included. Keep additional transport markers separate. No RTT/2 symmetry assumption, wall-clock substitution or ingress re-stamping; suspension invalidates dependent motion.

For each command freeze **D = min(original permit origin/silence deadline, goal, snapshot, aggregate/state and every beam expiry, map age/error, local credential expiry, pending clock RPC deadline)**. Admission expiry gates admission only. Preserve v10 dispatch/write guards against D and the original challenge; later maps/evidence cannot extend queued bytes.

At control C with challenge issuance I, encoded duration is `min(150, floor((D−C−5 ms)/ms))`; installed expiry L is bounded by I plus that duration and goal expiry. Continuity requires the next **accepted useful command**, after pacing, fresh challenge/evidence, IPC and write, to arrive strictly before L. A valid permit before L is insufficient. The [readiness traces](turtle-duo-e2-authority-integration.md#paired-sequences-and-demonstrated-lease-failures) demonstrate this failure; removing VM stages might improve headroom but cannot guarantee that inequality.

Proposed ingress limits: one active connection plus one bounded handshake, 16 KiB/frame, eight pending frames per direction, one pair/clock RPC outstanding and one goal. Cap application buffers at 128 KiB/direction; bound socket buffers, handshake/frame/operation time and parser work in the future manifest. No media or compression. Never silently coalesce authority; overflow, blocked write, incomplete frame or late response fails closed, records its denominator and stops new admissions. Do not retry expired bytes or drain bursts into new authority. Prioritize a bounded stop slot, but TCP head-of-line blocking remains: local leases/watchdog must protect without delivery. Missing enforceable transport/memory limits blocks activation.

## Security, open gates and future comparison

Synthetic bench credentials remain random 32-byte keys in owner-only stores with checked ownership, no symlinks, bounded reads, epoch/lifetime checks and durable revocation tombstones. Each role uses its **own** boot-local lifetime; Mac/VM/Pi steady values are not interchangeable. Native filesystem-backend behavior needs validation. Adapter access must not expose Mac secrets to F4/AV. Production keystore, denied-principal tests, secret-reader isolation, revocation distribution and rollback/restart policy remain unqualified. Log synthetic IDs/counters only. Reject wrong origins, roles, versions, contexts, replay and late messages before forwarding; gate independently verifies original motion authority. TLS replay resistance does not replace application sequence checks; transport keepalives never renew permission.

Blocking, crash, link loss, suspension or trust failure removes live authority; do not wait indefinitely for a network stop. Reconnection clears pending work and cannot restore a retired grant. Local ARM, live caregiver authorization, ESP/local veto and independent inhibit remain distinct; no automatic rearm/resume/reverse.

The proposed small comparison reuses the [v10 manifest and corrected aggregate](turtle-duo-e2-authority-timing-v10-20261229.json), not raw campaign rereading. After separate approval, register three matched A/B pairs: A frozen distributed v10; B native gateway/ingress with the same gate/downstream. Alternate order, fresh context each case, same existing Wi-Fi, synthetic workload, 2 s offer and planned stop, then ≥1.5 s post-cutoff observation. Predeclare service stop, topic stop and action cancel, one matched pair each. Changed variables include process placement, native clock/pair, transport/security, serialization, ROS publication location, executor load and resource contention. This compares configurations; improvement cannot be attributed exclusively to Colima.

Record admission, ≥250 ms useful positive control, uninterrupted useful operation through the **entire planned offer/stop**, immutable deadlines, accepted commands/leases, terminal once, old-context denial and no rearm after restored input. Retain all attempted/setup/admitted/positive/complete/failed/incomplete denominators, skipped slots, valid gaps, expired frames, dispatch/write/accept/ACK counts and observer losses. Missing evidence is incomplete. Completing the offer never hides an earlier numeric cutoff; retain analysis-v11's corrected predicate and historical verdicts separately.

Consistent eligible B controls with greater useful lease headroom would support further review; early cutoff, invalid authority, missed deadlines, unbounded work or lifecycle failure would refute readiness of this variant. F3 may only be proposed after eligible distributed controls, with its original causal criterion. Favorable short controls still do not qualify sustained B, production security/recovery, mixed F4 load, soak, C or D; do not repeat the full acceptance matrix yet.

**Approval boundary:** a later decision must explicitly authorize the isolated native synthetic entry point, bounded TLS/framing transport, Pi typed ingress/proxies, compatibility/credential/lifecycle verification and separately registered disconnected A/B measurements. Provisioning or service/configuration changes need their own explicit scope. This document approves none of them, selects no definitive architecture, and authorizes no installation, activation, hook, physical serial, motion, purchase, commit or push.
