# Isolated native hook counter bridge

**Functional test code only; real integration BLOCKED.** This directory does
not import ROS, initialize a context, create a node/subscription, take samples,
register the real hook or alter v10. Read the dated
[integration record](../../../docs/software/turtle-duo-e2-authority-integration.md#30-december-2026--isolated-native-bridge-implementation)
for scope, provenance, actual results and remaining approval gates. B remains
OPEN / NO-GO; F3 is unqualified; E1/A and C/D are unchanged.

`counter.hpp` is the proposed counter core. `real_api_check.cpp` checks its
callback type and both installed setter signatures **at compilation only**.
It is never linked into the Python module and has no setter symbol reference.
There is deliberately no RCL adapter, original-handle conversion or real
activation path. The Python module is named `_quillo_hook_test` and can only
construct the explicitly selected `test-only` backend. Its module initializer
defines types/constants/functions; it does not allocate an observer or register
anything. Its source and imports must remain reviewable before import.

## Contract and limitations

- Exactly one 40-byte counter state on the tested 64-bit platforms (compile-time
  cap 256 bytes including alignment); no queue or per-event allocation. All
  state atomics must be always lock-free at compilation. Only backend-serialized
  callback writers update counters, using bounded saturating load/store
  arithmetic without retry loops. A concurrent-writer backend is unsupported.
- The exact `(const void *, size_t)` callback is `noexcept`. It only casts its
  own typed state, performs integer/atomic work, and returns. There are no
  Python APIs, GIL operations, locks, I/O, clocks, wakeups or allocation in it.
- Snapshot counters are individually atomic and monotonic, not a transactional
  tuple while dispatch is active. A `closed=True` snapshot reads final counters;
  after `close()` returns all snapshots are final. Neither snapshots nor flags
  reach any authority/control path. Exact `UINT64_MAX` is representable;
  exceeding it saturates and sets sticky overflow, making completeness false.
  Zero events sets a separate sticky anomaly and also invalidates completeness.
  Registration overlap is a count of callbacks, not events or arrival times.
- `TestSubscription` is a synthetic typed owner, not an RCL handle or ABI shim.
  The fake serializes dispatch and registration/clear on one mutex, invokes an
  initial nonzero backlog synchronously before claim returns, and makes clear
  quiescent. Claim refuses duplicate or reused slots before modification. Its
  clear has no simulated failure/ambiguous ownership path. These are **assumed
  test guarantees**, not new verified properties of the real RMW. The fake has
  no sample queue and cannot demonstrate real non-consumption, overwrite
  handling, unread-count wrapping, original takes or permission identity.
- `attach(typed_test_subscription)` allocates/initializes state before claim,
  retains a native strong owner, and releases the GIL around claim. `close()` /
  `detach()` marks CLOSING, calls clear without a bridge mutex or GIL, and marks
  CLOSED only after quiescence. Sequential close is idempotent; a competing
  close while CLOSING raises an explicit error. Snapshots remain available.
  State and owner are retained until observer destruction, after safe clear.
  Explicit close is required before subscription `destroy()`; destruction is
  then idempotent and later emits/attaches reject. Reattach is unsupported.
- Use explicit `try/finally` or the observer context manager, including setup
  exceptions. Native RAII is only a fallback for this no-failure fake setter;
  Python GC is not the closure protocol. A future real ambiguous attach or
  failed clear must retain state **and** the original handle use guard, block
  ordinary teardown and terminate its approved finite process. This failure
  policy is not implemented for a real subscription: real integration remains
  blocked until typed ownership/destruction and failure paths are reviewed.

The scheduling gates used by native tests pause the **fake dispatch envelope**
after slot selection before callback entry, or after callback return before
unlock. They never add a wait/lock to the counter callback. Clear is coordinated
against both interleavings, with a second close rejected during CLOSING. Native
concurrency tests use four serialized dispatch threads plus a snapshot reader;
the Python test launches/joins native threads while deliberately holding the
GIL. Tests check late dispatch after actual state destruction. None establishes
general race freedom, real backend quiescence or a temporal bound.

## Reproducible focused checks

From the repository root, using only existing tools:

```sh
python3 apps/turtle-duo-e2-lab/native_hook_bridge/run_checks.py --backend test-only
python3 apps/turtle-duo-e2-lab/native_hook_bridge/run_checks.py --backend test-only --sanitizer address,undefined
python3 apps/turtle-duo-e2-lab/native_hook_bridge/run_checks.py --backend test-only --sanitizer thread
```

These macOS commands test only the portable C++ core. There is no macOS ROS
binding claim. The Linux header/binding check uses the existing ARM64 image,
overrides its entrypoint, and mounts only this source directory, read-only:

```sh
docker run --rm --pull=never --network none --entrypoint python3 \
  -v "$PWD/apps/turtle-duo-e2-lab/native_hook_bridge:/bridge:ro" \
  robotics/ros2-mac:jazzy /bridge/run_checks.py --backend test-only --linux-binding
```

For native ASan/UBSan plus the compile-only header check, append
`--sanitizer address,undefined`. For native TSan append `--sanitizer thread`;
the recorded Linux runtime fails before testing (exit 66), so it supplies no
Linux race coverage. Sanitizer runs intentionally omit the Python binding:
they do not inject runtimes into the interpreter. ASan/UBSan exercise native
memory/undefined behavior on these paths; macOS TSan exercises native data-race
detection. They cannot cover the unbuilt real adapter or prove universal safety.
Leak detection is enabled on Linux ASan and disabled on macOS, where this
runtime does not support it.

The runner builds only bridge/tests in its own temporary directory and removes
it on exit. Compilers have a 60-second subprocess limit; test executables and
the Python suite have 30-second limits. Those are hang protection, not timing
measurements. The binding suite rejects ROS imports before extension import,
checks Linux mappings afterwards and checks exclusive backend selection. Symbol
checks reject ROS references in the compiled objects/module. No dependencies,
ROS/Zenoh/IDL sources, global settings, devices or control sockets are changed
or mounted. No timing campaign, benchmark or perturbation measurement is run.
