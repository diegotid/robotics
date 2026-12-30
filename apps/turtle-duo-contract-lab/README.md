# Turtle Duo V1 — software contract lab

**Phase 2 / E1 only. Experimental, isolated software. No physical driver, supplied
hardware device path, GPIO, production router, inference credential or remote ARM.**

## TL;DR

Software-only tests check motion permissions, command expiry, fault rejection and recovery using simulated hardware. Functional acceptance is limited to the tested configuration; runtime reliability, physical stop timing and robot safety remain unverified.

Read the [results and mandatory open gates](../../docs/software/turtle-duo-phase2-results.md),
[contracts](../../docs/software/turtle-duo-ros2-contracts.md) and
[reference integration profile](../../docs/software/turtle-duo-e1-profile.md).
E1/A is **PASS / ACCEPTED for the isolated reference profile** after my
approval and directed validation of clock-a2: **6/6 PASS**, covering preventive
lease expiry and abrupt trust loss during a valid lease, including real invalid
grant/permit denial and restored-input no-rearm. **B/C/D remain OPEN.**
See the [acceptance decision](../../docs/software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance)
and [canonical two-route criterion](../../docs/software/turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026).
The preceding integration retains Linux boundaries 7/7, Jazzy 13/13 PASS and
directed processes 35/39 PASS, four FAIL.
The earlier 68/68 native result and 8 canonical vectors remain evidence.
Historical full process matrix remains 251/260;
its timing failures belong to the separate B/C evidence, not an unconditional
non-motion progression gate. See the current roadmap.

## Run with existing environments

Use Python 3.12 (host tested with 3.12.16; Jazzy uses its installed Python).
From this directory:

```sh
PYTHON=python3.12 ./run_native.sh
./run_jazzy.sh
./run_e1.sh
```

The native runner uses the standard library and existing link replay model:
77 conformance/security/adapter/lifecycle/timing/evidence tests (16 directed A
tests, seven evidence/acceptance tests and two clock/recovery route tests), two retained trace windows,
source manifest and syntax checks. No sockets or devices are opened. New
native credential fixtures are created under the repository's ignored `.build`
and cleaned. The original memory-only corpus and safety limits are retained; the reference
endpoints use the approved wrapped-only profile.

Both container launchers require the existing Docker engine and
`robotics/ros2-mac:jazzy`; they never pull/build an image or recreate a VM.
They use network none, only loopback, domain 187, a synthetic namespace,
dropped capabilities, no-new-privileges, read-only lab sources and no robot
configuration, physical device, host Docker socket or production network.
Synthetic keys remain only in the disposable container, never in output.
The runtime guard refuses execution outside this environment. No phase 0/1
hardware dependency is needed. Never deploy these fixtures to a robot.

The Jazzy runner builds two independent 1.1.0 interface packages, checks 57
generated hash entries, cross-decodes 32 CDR payload classes and checks 17
runtime message hashes. It exercises thirteen action scenarios (12 retained + wrapped-only auth profile), five typed
service interfaces, authenticated pairing/clock installation and typed stop.
It also executes thirty real executor teardown repetitions with concurrent
callbacks. Callback failures propagate; unretrieved/destroyable/traceback
server diagnostics fail the launcher. Lifecycle qualification is limited to
the pinned installed rclpy implementation.

The installed rmw_zenoh still delivers the tested incompatible QoS and stale
queued diagnostic sample and lacks tested deadline/liveliness event APIs.
Explicit requested/offered admission and original monotonic application/MCU
expiry remain mandatory. Neither discovery metadata nor QoS authenticates a
principal. No raw cmd_vel, software ARM or permissive fallback exists.

The E1 runner checks the new pure corpus, independent C++/OpenSSL versus
Python canonical vectors and actual Linux peer/permission/queue/exclusive-PTY
boundaries. It then executes 26 process fault classes × 10 fresh cases in
three boot orders. Processes represent edge, gate, serial gateway, MCU and
independent virtual latch/watchdog. PTYs are freshly allocated; no arbitrary
device path is accepted. An authorized positive audit and 250 ms stable
control window precede injection. Any failed control, late cutoff, resource
failure or restart violates the case. The runner continues independent cases,
records every FAIL and exits nonzero if any case failed. The retained full
root-cause campaign was **258 PASS / 2 FAIL**, not E1 acceptance: a positive control
expires before gateway suspension and a native MCU-kill cutoff is 161.563 ms
against the unchanged 150 ms ceiling. The prior 254/260 record and every
intermediate run, including a finite 260/260 PASS, remain retained.

The current [focused engineering review](../../docs/software/turtle-duo-e1-engineering-review.md)
retains that record and two post-review campaigns: 259/260 and finally
**251/260 PASS, nine FAIL**. All failures and that review's historical **NO-GO**
remain; the later scoped A decision uses the explicitly approved A–D allocation.
The final two-hop dispatch hypothesis reserves 2.5 ms for queueing and 2.5 ms
for serial transit [H], with distinct admission/write deadlines. The total
5 ms is not a measured guarantee. Only actual enqueue advances pacing; no
unsent proposal or new challenge renews a lease. See the deterministic tests
and `timing_review.py <retained-process-log>` for conditional evidence and the
unchanged native cutoff counterexample. No unchanged campaign is repeated to
select a favorable result.

The fixture authenticates clock and serial startup before local ARM, preserves
original command/challenge times and bounds the private deadline by original
challenge expiry. Its opt-in MCU retires an unused challenge after the existing
20 ms operating window and issues a different counter; this never renews a
lease. Atomic shared cells/events survive killed semaphore owners. The native
C++ watchdog uses an inherited anonymous page and monotonic waits; it has no
ARM, device or network interface. Its target remains 145 ms and acceptance
150 ms. Host/vCPU scheduling can still violate those limits; a missed cutoff
remains FAIL. See the production review's separate software and hardware gates.

For diagnosis, `E1_CASE` may select one exact fault name, `E1_CASES` a comma-separated
list of distinct exact fault names, `E1_REPEATS` selects
1–10 cases and `E1_DEBUG=1` enables additional printed synthetic diagnostics.
Bounded event rings, GC/loop wall/CPU data and original watchdog wakeup/cutoff
times are recorded independently of debug printing; failure records include
the ring. Cumulative guest schedstat is not host-steal attribution. Reduced
runs do not qualify the full matrix. Results go to stdout: always redirect
them to a new ignored run label; never overwrite retained evidence. Clock
and lease limits must not be increased to turn a failed run into PASS.

## Layout

- `ros/quillo_interfaces_v1`: 24 source interfaces, package 1.1.0. All original
  22 interfaces remain unchanged; PairSession and AuthenticatedClockExchange
  are additive. The old unauthenticated clock type cannot authorize motion.
- `lab/contracts.py`, `lab/model.py`, `lab/rig.py`, `lab/wire.py`: retained
  native values, memory-only safety machines and original three-frame codec.
- `lab/timing.py`, `tests/test_timing.py`, `timing_review.py`: conditional timing
  arithmetic, real Pi/MCU dispatch regressions and retained failure reconstruction;
  never physical/OS real-time qualification.
- `atomic_fixture.py` / `virtual_watchdog.cpp`: Linux-only lock-free virtual
  latch and minimal native watchdog; no production driver or real-time release.
- `lab/security.py`: paired authenticated clock and owner-only synthetic key
  store with expiry, atomic rotation and durable revocation/torn-write checks.
- `lab/serial_protocol.py`: profile-2 eleven-type codec, streaming parser,
  timeout/resynchronization and strict receiver sessions.
- `private_transport.py`: bounded private Unix socket, exact SO_PEERCRED
  binding, latest slot/original deadlines and exclusive allocated PTY.
- `process_lab.py`, `test_private_linux.py`, `run_e1.sh`: actual process and
  virtual-transport fault campaign and Linux boundary checks.
- `canonical_oracle.cpp`, `check_canonical.py`: eight public synthetic
  cross-language canonical/HMAC fixtures; not a deployed C++ gateway.
- `ros_roundtrip.py`, `ros_type_checks.py`, `ros_qos_checks.py`: isolated ROS
  actions/services/authenticated clock, generated/CDR identity and actual RMW
  limitations. CDR padding is never canonical authentication data.
- `lab/ros_lifecycle.py`, `ros_lifecycle_checks.py`: ordered callback/executor
  teardown and thirty concurrent-callback repetitions, without warning filters.
- `tests/test_e1.py`, `tests/test_ros_adapter.py`, `tests/test_lab.py`:
  security/parser/IPC-value/lifecycle, adapter/QoS and retained native tests.
- `lab/replay_evidence.py`: unchanged historical link-window reproduction.
- `clock_loss_review.py`, `tests/test_clock_loss_review.py`: event-based causal
  reconstruction and prospective clock-a2 acceptance; keeps the original
  ordering diagnostic and historical results separate, rejects missing effects.
- `tests/test_clock_routes.py`: both actual state-machine paths and new
  authenticated clock recovery on the same parked Pi without rearm.

Production service-identity separation, keystore/ACL integration, firmware,
serial bandwidth, hardware timing, braking and real stop confirmation remain
unverified. The reference profile and finite simulated evidence cannot grant
production-security, phase-3, physical movement or purchase release.


The Jazzy runner attempts all thirteen independent scenarios after a runtime
failure, prints each status and exits nonzero if any failed. It does not accept
cancel after terminal state as successful cancellation. Execution-gap and
cancel-precondition diagnostics distinguish earlier lease expiry from executor
teardown defects. Type/build failures still stop dependent runtime work.
Production service/keystore/graph deployment belongs to E2 integration; E1 must
freeze and test the reference profile and its trust/lifetime limits. Physical
OFF/ARM and electrical cutoff remain later hardware gates. This classification
does not release motion. A is now accepted only for the tested reference scope
under clock-a2; no historical timing failure is changed.

### Directed A integration follow-up

Executed once on 27 Dec in the existing authorized isolated runtime after the
semantic changes (commands retained for reproducibility, not an instruction to
repeat unchanged runs until PASS):

```sh
E1_CASES=ipc_replay,ipc_delay,serial_drop,serial_delay,serial_duplicate,serial_corrupt,bad_mac,ipc_flood,credential_revoke,credential_rotate,clock_loss,clock_step,gate_restart E1_REPEATS=3 ./run_e1.sh
./run_jazzy.sh
```

Retain full logs including failed controls, observed causal rejection and
unchanged cutoff criteria. The native `tests/test_semantic_closure.py` exercises
the immutable deadline, safety-field and terminal adapters; `replay_review.py`
reconstructs the historical replay failure from the retained final log
without changing it. The isolated Linux restart boundary case is not deployment
recovery. No repetition of the full 260 trials is requested for this change.
The directed run exited 1 with 35/39 PASS; Jazzy exited 0 with 13/13 PASS.
The subsequent focused investigation used only:

```sh
E1_CASES=clock_loss,bad_mac E1_REPEATS=3 ./run_e1.sh
python3.12 clock_loss_review.py <retained-process-log>
```

That earlier campaign exited 1 with 3/6 PASS: all three bad-MAC cases passed;
all three clock-loss cases retain the exact trust-before-cutoff FAIL. Bounded
logging and extended observation now establish the actual omitted reply,
immutable clock-bound command/accepted lease, early cutoff, later trust expiry,
grant retirement and restoration without rearm. Observation uses the existing
1000 ms endpoint; no cutoff timestamp or safety deadline moves. My review of
the ordering conflict is required; these are reproduction commands, not a
request for another unchanged run. The old pre-injection bad-MAC FAIL stays B.

<a id="owner-approved-clock-a2-validation"></a>

### Explicitly approved clock-a2 validation

I subsequently removed the fixed trust-before-cutoff ordering
requirement, retaining actual causal proof and every safety limit/margin.
Executed once with three fresh boot orders:

```sh
E1_CASES=clock_loss,clock_step E1_REPEATS=3 ./run_e1.sh
```

**6/6 PASS**, affected Linux native **52/52 PASS**, oracle **8/8 PASS**, Linux
boundaries **7/7 PASS**. Omission exercises clock-bound preventive lease expiry;
authenticated discontinuity exercises trust loss while the accepted lease is
valid. Neither incidental stop nor absent injection qualifies. Both routes
require actual parked grant and permit rejection before/after input restoration;
deterministic tests additionally recover a fresh authenticated clock on the
same Pi without restoring the retired arm epoch. The parked observer cannot
pair, install a clock, issue a command or ARM. Actual deployed recovery is E2.
The old ordering boolean is still emitted; it is not the clock-a2 decision.
All old FAILs/denominators remain intact, B/C/D and the 150 ms ceiling unchanged.
