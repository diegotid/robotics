# Disconnected native E2 gateway prototype

**31 December 2026 — isolated endpoint prototype; live activation BLOCKED.**
This implements the separately authorized prototype of the
[native gateway proposal](../../../docs/software/turtle-duo-native-gateway-proposal.md).
It does not replace the current architecture. B remains OPEN / NO-GO, F3 is
unqualified, and E1/A and C/D are unchanged. No physical device is opened.

The immutable v10 gate, controller, private IPC, gateway and numeric stub are
reused as the downstream design. Their new native upstream has **not** been
qualified together. The original stop reader has reliable depth 8 and no
lifespan; the canonical contract requires reliable depth 4 and 250 ms lifespan.
The prototype emits the canonical profile in its isolated test graph and
refuses live activation. Neither v10 nor its requirement has been edited.

## Components and portable reuse

| File | Responsibility |
| --- | --- |
| `portable.py` | Imports only original `lab/contracts.py` and `lab/security.py`; rebuilds original wrapped grant/permit MAC transcripts without a key at ingress. |
| `typed.py` | Reads the original checked-in IDL; complete strict field mirrors for all relevant messages, service halves and action parts. No native rclpy dependency. |
| `transport.py` | CA-verified and DER-pinned mTLS, fixed ALPN, bounded length framing, immutable queues, deadlines and permanent request retirement. |
| `endpoints.py` | Closed role/method allowlist, context binding, canonical-byte comparison, exact action ID and one terminal. |
| `gateway.py` | Native-local synthetic pair/clock responder, normalized signed grant and paced permits; no inference inputs. |
| `ingress.py` | Linux-only ROS publishers/clients and asynchronous pair/clock service proxies; no credential-store object, signer, serial writer, enrollment or ARM method. |
| `__main__.py` | Finite native-initiator and ingress entry points, restricted to marked private temporary configuration and loopback. |
| `bench.py` | Disposable test CA/certificates and distinct original filesystem credential stores. No system trust changes or secret arguments. |
| `evaluate.py` | Read-only wrapper around the corrected v10 aggregate and immutable deadline/lease reconstruction; missing evidence is INCOMPLETE. |

The semantic conversion follows `ros_roundtrip.py`: normalize primitive
float32 values **before** signing. Unlike importing that launcher, the native
entry point imports no Linux process, PTY, E1 launcher or ROS module. The
original guards are unchanged. The ROS graph tests import v10's QoS helper
only inside the authorized isolated Linux container.

All fields are required. Unsigned integers use width-checked decimal strings,
UUIDs and octet tags use exact lowercase hex, and floating fields use eight
hex digits representing little-endian binary32 bits. Negative zero survives.
Unknown/duplicate fields, nonfinite floats, non-normalized signing values,
bad widths and altered canonical bytes are rejected. The original MAC remains
its original little-endian binary encoding and wrapped profile, never JSON.
Original 32-byte profile tags are required even where the IDL permits a larger
array. The gate remains the independent message authenticator and authorizer;
mTLS is a separate peer/channel check.

## Endpoints and QoS disposition

| Endpoint | Prototype / frozen downstream compatibility |
| --- | --- |
| `clock/pair`, `clock/exchange` | Original service fields, reliable/volatile depth 8. One combined proxy outstanding. Native proofs/t1/t2 originate at the native responder. |
| `system/capabilities`, `motion/query_state`, `motion/request_stop` | Original service types, reliable/volatile depth 8. Stop request UUID remains available to v10's idempotence cache. |
| `motion/execute_primitive` | Original action goal, result and feedback. Goal/result/cancel services use reliable/volatile depth 8; feedback retains v10's permit profile. Preserve standard action UUID and terminal status; cancel binds both action UUID and contract goal UUID. |
| `motion/permit` | Original BE/KEEP_LAST 1, volatile, 100 ms deadline, 250 ms lifespan, automatic liveliness/150 ms lease. Gate expiry and original command leases remain independent. |
| `motion/stop_request` | **BLOCKED:** canonical R4/L250 publisher versus frozen R8/no-lifespan reader. Reliable/volatile matching alone cannot qualify retention/lifespan semantics. Same-profile synthetic routing is not resolution of this conflict. |

No generic ROS proxy, raw velocity, remote ARM, automatic reconnect or second
goal after retirement exists. Stop/cancel has one reserved queue slot and may
precede unstarted work. It cannot overtake bytes already on TCP; local expiry
must protect without delivery. No receive or TLS keepalive renews authority.

## Bounds and clocks

- One accepted connection, listener backlog one, one handshake at a time;
  finite entry points never reconnect. Handshake/connect timeout 500 ms.
- At most 16 KiB per frame; eight retained outbound frames including the
  writing frame, with seven ordinary slots and a reserved stop/cancel slot;
  at most 128 KiB of retained outbound encoded payload. A partial input frame
  is at most 16 KiB. No compression/media. Eight parser reads per pump.
- Frame assembly and queued/blocked writes expire at 100 ms; RPCs at 500 ms;
  goal admission remains bounded by its original signed five-second expiry.
  One combined pair/clock operation and one goal. Work, responses and event
  queues have explicit finite counts; connection-local request IDs cap at 1024.
- A 2000-record channel observer reports sticky lost-record counts. This is
  separate from unchanged v10 observers. Overflow cannot establish PASS.
- Original permit floor 50 ms, skip missed slots, no catch-up/retry; TTL 250 ms.
  Pi's original 150 ms valid-silence, map, credential, evidence, challenge,
  dispatch, pacing, serial lease and independent watchdog checks are untouched.
- The Pi captures original t0 before its ROS call and original t3 after both
  proxy legs. Native t1/t2 are never copied from a VM. Signing, TLS, adaptation
  and scheduling consume the interval. No RTT/2, re-stamping or inverse map is
  invented. The native responder also retires if its own last clock reply is
  absent, stepped backward or 1000 ms old. Only the Pi installs the original
  four-timestamp map; native-local responder freshness is not a map oracle.

These are **application payload/count/time bounds**, not a qualified total
memory or scheduling guarantee. Python object/ROS allocations, transient
serialization copies, TLS internal buffers and kernel TCP buffering are not
included in the encoded-payload bound. Socket buffer requests are 8 KiB each;
actual kernel behavior, RSS and native process containment remain unqualified.
The isolated container uses a 1536 MiB memory and 128-process ceiling. No
qualified cross-platform transport/memory claim follows from those limits.

## Isolated checks and current limits

`run_checks.py` runs native loopback checks with a complete private capture.
`run_isolated.sh` uses only the existing image, `--pull=never`, `--network none`,
read-only lab sources, dropped capabilities, no devices, no published ports
and no control sockets. It compiles only the unchanged original interface
package in container scratch and owns a temporary internal router. It never
starts/stops the existing router or VM. `followup` omits unchanged aggregate
regressions. Both scripts fail on errors; prior captures are preserved.

The graph fixture tests sixteen complete generated shapes including CDR,
pair/clock proxies, capabilities/query, admission, feedback, service/topic
stop, cancel and one ABORTED/STATUS_UNKNOWN terminal with no invented physical
confirmation. It is an endpoint fixture, **not v10 gate/downstream continuity**.
Faulted socket schedules are identified as deterministic application tests,
not measured Wi-Fi or kernel backpressure. No actual cross-OS TLS connection,
native-to-Pi timing, Pi preflight, full integrated shutdown under every fault,
process/UID secret isolation or production security has been qualified.

The [dated integration record](../../../docs/software/turtle-duo-e2-authority-integration.md)
and [independent aggregate](../../../docs/software/turtle-duo-native-gateway-isolated-20261231.json)
retain attempts and blockers. Exactly six planned comparison positions remain
NOT RUN; none was registered for measurement or attempted. A future comparison
needs a reviewed resolution of the canonical stop conflict, complete isolation
evidence, current owner confirmation of compute-only Pi isolation and a
read-only preflight before registering actual A/B cases. No unfavorable
historical result or corrected early-cutoff predicate is rewritten.
