# E2 — disconnected runtime measurement kit

**Disconnected bench measurement kit (27–29 Dec 2026); partial diagnostic/integration evidence, not runtime acceptance.** See [E2 results](../../docs/software/turtle-duo-e2-results.md) and the [typed integration](../../docs/software/turtle-duo-e2-authority-integration.md). This directory is separate from E1. No tool opens a physical serial device, controls hardware or uses production credentials. The original surrogate has only a diagnostic retirement latch; the new section-8 adapter publishes typed motion contracts exclusively in a synthetic lab namespace and drives a freshly allocated PTY/MCU numeric fixture. Do not deploy it as a physical motion gate.

## TL;DR

This disconnected test kit measures Raspberry Pi and edge-computer resource use, communication delays and failures without accessing motors. Its diagnostic results do not yet establish reliable distributed operation under load.

**Current evidence pointer — reviewed 30 December 2026:** [typed authority/v10 continuation](../../docs/software/turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation) adds actual Pi/Mac timing, short local controls and an E2-only evaluator correction (analysis-v11). Distributed normal controls remain unqualified, F3 has no new eligible injections and B stays OPEN / NO-GO. Runtime measurements remain tied to their actual version; a short numeric fixture PASS is not five-minute/soak, production trust, physical stop or C/D acceptance. The commands below are a runbook, not authorization to repeat a campaign or change deployment.

## Preconditions and inventory

Before connecting or running any test on the Pi, obtain my confirmation that the Pi is healthy, case/fans are fitted and it is powered for compute only, **no ESP/actuator serial connection and no traction circuit attached or energized**, and remains physically isolated. No changes to network, router service, clocks, accounts, packages, VM profile, boot state or power configuration without any relevant separate approval. Use the existing maintenance login only when authorized; never copy production application keys. Use the existing image only, never pull/build an image implicitly. If the current router is not on an explicitly approved isolated bench LAN, stop and agree an isolated network before connecting a graph. Domain/namespace separation is not authentication.

Record the following read-only checks first, locally/private. On the Mac: `colima status`, `docker info`, `docker image inspect robotics/ros2-mac:jazzy --format '{{.Id}}'`, `df -h .`. On the Pi (via existing authorized SSH shell, or an console operated by me):

```sh
uname -m; cat /etc/os-release
tr -d '\0' </proc/device-tree/model; echo
free -m; df -h /; uptime
systemctl is-active robot-zenohd
systemctl show robot-zenohd -p DynamicUser -p MemoryMax -p MemoryCurrent -p NRestarts
source /opt/ros/jazzy/setup.bash
dpkg-query -W ros-jazzy-ros-base ros-jazzy-rmw-zenoh-cpp
ros2 pkg prefix rmw_zenoh_cpp
```

Compare the exact package versions to the existing Mac image (`apps/ros2-link/docker/check-versions.sh`, after authorizing the existing maintenance login). A mismatched/absent runtime is a blocker, not implicit permission to install or upgrade. Inspect existing router binding/peer configuration privately. No reboot/restart solely to create a different baseline without permission.

## 1. Resource sampling

Copy only the required new source files to a temporary directory under my control on the Pi; no installation. Stream stdout to the Mac, into repository-ignored `.build/turtle-duo-e2/<run>/` or equivalent private local storage. Do not put keys, addresses, SSH logs or private Wi-Fi snapshots in public results.

```sh
python3 pi_resources.py --duration 300 --period 1 > resources.jsonl
```

Use a separate SSH capture or a safe bounded temporary storage file if the link itself is under test; record observer overhead and repeat a cell without monitor to compare. Pass `--pid` for each observed runtime process if permitted (PSS may be inaccessible). Missing metrics are `null`; do not infer zero. The monitor reports per-core and aggregate deltas, available memory, swap counters, OOM, temperature, firmware flags where accessible, disk, PSI, router cgroup and explicit boot change; it is **not** a hard-real-time monitor. Existing boot flags might predate a cell: record start/end and separate newly asserted bits from historical bits. Interrupted SSH sampling is incomplete, not evidence of no reboot. Pair with power-meter readings (idle, load, peak, minimum V, integrated Wh if supported), noting sampling interval, resolution, ambient, supply and fan state. No meter hookup change while energized; use existing safe compute-only supply operated by me.

## 2. Reuse link probes

Use the existing [ros2-link tools](../ros2-link/README.md) with the actual current package builds and port, only in the approved bench topology. Existing `run.sh` does not publish to the production namespace but defaults to domain 0; for the new experiment use an isolated domain for both endpoints and an explicitly authorized router. Do not use the historical `overnight.sh` AWDL changes without approval. Use the original probe's timing/loss, and keep its original 250 ms-echo-stall verdict as historical comparison (never substitute that for the 150 ms valid-permit criterion). Record actual message size (the present probe has a five-int64 header), timer cadence, and link condition. Probe traffic only; no old `/cmd_vel`, lidar, or replay navigation topics.

For example, after explicit isolation, on Pi run the existing probe with `ROS_DOMAIN_ID=188 RMW_IMPLEMENTATION=rmw_zenoh_cpp` and the matching `echo --reliability best_effort --depth 1` arguments. On Mac use `docker run --rm --pull=never` with `-e ROS_DOMAIN_ID=188 -e ZENOH_ROUTER="$PI_ADDRESS:7447"` and the existing image and `probe ping --rate 20 --duration 300 --warmup 10 --reliability best_effort --depth 1 --out /results`, mounting only the intended private result directory. Change both QoS endpoints together. Supply actual address locally; never commit it. The original RTT probe is not an authenticated permit test.

## 3. Synthetic signed availability fixture (not E1)

`ros_fixture.py` uses Jazzy `std_msgs/String`, a new unique `/e2_lab_<session>/` namespace, domain 188, 20 Hz synthetic messages and authenticated 2 Hz four-timestamp clock exchanges. The HMAC key is **fresh 32 random bytes for the one lab session**, mode 0600, held temporarily on each endpoint. Use a fresh 32-character lowercase hex session ID. Generate and transfer using the already-authorized maintenance path; do not print the key, put it on argv, place it in the git tree, or reuse it. Keep the fixture and key paths separate. A domain ID alone is not isolation from hostile principals. Do not connect this fixture to a production graph. The reference wire/identity profile is deliberately not copied from E1.

On the Pi, source existing ROS environment, set `RMW_IMPLEMENTATION=rmw_zenoh_cpp`, `ROS_DOMAIN_ID=188`, `QUILLO_E2_PHYSICALLY_ISOLATED=1` (operator assertion, not a hardware sensor). Use existing approved router endpoint. Run:

```sh
python3 ros_fixture.py pi --session "$SESSION" --key-file "$KEY_FILE" \
  --duration 300 --warmup 10 --qos be1 > pi.jsonl
```

On the Mac, run the existing image with `--pull=never`, no devices, no Docker socket; read-only bind the fixture directory at `/e2` and temporary synthetic key at `/key` (0600), pass `ZENOH_ROUTER`, `ROS_DOMAIN_ID=188` and `QUILLO_E2_PHYSICALLY_ISOLATED=1`. Command inside the image:

**Observed Colima path constraint:** the current verified VM shares my home directory, but not `/private/tmp`. Keep the ephemeral key outside the repository in a temporary directory within that existing shared home, under my control, then remove it after the session. Use `--mount type=bind,source=...,target=/key,readonly` so a missing VM-side source fails rather than silently becoming a directory through `-v`. Verify that the container sees a regular non-symlink file with mode 0600; never print its contents or weaken the fixture's permission check. The initial unshared-path startup failure is retained in the report. No new VM mount or restart is required or authorized by this workaround.

```sh
python3 /e2/ros_fixture.py edge --session "$SESSION" --key-file /key \
  --duration 330 --warmup 10 --qos be1
```

Start edge first, then Pi promptly; keep edge running through Pi's entire measured window. Capture both stdout streams privately and check exit codes; if process startup order differs, deliberately coordinate warmup/coverage and retain incomplete cells. The Pi JSONL contains timestamped arrivals, validation, age, clock uncertainty, maximum interval and synthetic retirement, plus a 10 ms diagnostic timer (not the integrated 50 ms control loop). Edge JSONL has sender gaps and echo RTT. Do not infer integrated control deadlines, serial queue/ACK or actual network loss from these fields: use the original probe for matched RTT/loss, and implement/test the corrected E1 typed runtime and disconnected serial stub for B closure. Origin age uses receiver-local clock interval with an explicit unqualified combined 100 ppm drift allowance; no RTT/2 inference. At equality the fixture rejects expiry conservatively. New valid arrivals after expiry are only diagnostic; retirement cannot be cleared by restoring data. Test `--pause-at 30 --pause-ms 500` on edge for one synthetic send-interruption condition; real link faults, replay/hold/reorder, clocks, boot orders and explicit replacement credentials remain separate required cases. No automatic rearm. Console JSON output overhead may disturb timing; qualification must quantify this or replace with bounded ring/aggregate recording. Do not use online logging as a safety mechanism.

```sh
python3 summarize.py resources resources.jsonl
python3 summarize.py permit pi.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

A surrogate gap/age-only PASS is not gate B PASS. It counts start/end silence and retains misses. Resource output is descriptive; check sustained limits, control deadlines, flags, and missing observations with actual workload. Delete the ephemeral key on both endpoints after each session; stop only processes created for this run. Preserve private run records/logs, code hashes, failure cases and version manifests.

## 4. Required measurement schedule

Freeze actual software and topology; keep all samples. Every normal cell has at least three warm 300 s repetitions after stable warmup, balance order with recorded seed. Repeat the representative combined cell for at least 3600 s. Prefer standard radio settings first; don't change AWDL, router or power save settings silently.

| Cell family | Required comparisons | Evidence |
| --- | --- | --- |
| Resources | OS-only if safely available, existing router only, lean graph with fixed TF/diagnostics/range/encoder replay, isolated serial stub | 1 s counters and PSS, per-core/aggregate CPU, disk, PSI, swap/OOM, thermals, flags, reboot and power |
| Link | 20 Hz small/actual permit-size, BE1/R1/R10; 1 KiB and 64 KiB noncritical competition | RTT, loss, bursts, send/arrival gaps, upper age/valid intervals and clock mapping |
| Load | Mac inference idle vs repeatable bounded native compute bursts first; synthetic direct AV e.g. two bounded metadata streams <=15 Hz, mono PCM 256/384 kb/s, optional two <=128 KiB/s snapshots (not via Pi) | actual CPU/VM pressure, traffic rates, identical workload traces, stream drop and resource margin; real phones only after separate health gate |
| Stability | Representative simultaneous compute/traffic/lean runtime 1 h; record conditions and failures | tail, zero missed control periods, no OOM/sustained swap/throttle/reboot, headroom and fault retirement |
| Faults | Pause/restore, delayed/held/replayed/corrupt packets, asymmetric 50/100/150/250/500/1000/2000/5000 ms, sparse and continuous, stale map, restarts/boot orders; >=10 repeats per link/process/boot failure per S05 | eligible positive control, observed injection, original deadlines and last-valid gaps, retirement, parked authenticated replacement; no stale renewal |
| Security | See report and roadmap E2 integration obligation | actual isolated principals, endpoint ACLs, trust store reader, revocation/replacement and unauthorized IPC/device denial |

OS-only may need stopping the current router: leave NOT RUN unless I separately permit it. Synthetic AV load generation, the complete fault matrix and deployed ACL harness remain unimplemented/unqualified. Section 8 now supplies a scoped typed graph/serial-stub integration, without closing those gates. Use fixed seed, observed traffic and compute time, keep synthetic data only; no paid/cloud inference. Cold start/suspend/reboot and network changes require my assistance; do not reboot equipment or terminate other work. No real charging, phone health bypass, traction or firmware qualification. E3/early E7 and E8 remain separately gated.

## 5. Focused communication root cause diagnostics

The [28 Dec root cause analysis](../../docs/software/turtle-duo-e2-root-cause-analysis.md)
is separate from acceptance. `root_cause_probe.py` adds finite, synthetic 40-byte
UDP/TCP echoes and local generator controls; it has no actuator or authority
interface. Obtain the same physical-isolation and bench-network confirmation
above before Pi use. Use temporary source/results, existing interpreters/image,
no package or configuration changes, and retain every failed startup.

```sh
# On the confirmed isolated receiver, use its bench address locally:
python3 root_cause_probe.py server --host "$BENCH_ADDRESS" --transport udp --duration 16 --warmup 2
# Wait for the receiver's JSON ready event before starting the sender:
python3 root_cause_probe.py client --host "$BENCH_ADDRESS" --transport udp --duration 10 --warmup 2
# Change only transport for TCP, or only logging on the receiver for streaming.
python3 root_cause_probe.py timer --clock absolute --duration 8 --warmup 2
python3 root_cause_probe.py timer --clock relative --duration 8 --warmup 2
# After sourcing the existing Jazzy environment, with the approved lab RMW/router:
ROS_DOMAIN_ID=188 RMW_IMPLEMENTATION=rmw_zenoh_cpp python3 root_cause_probe.py timer --clock ros --duration 8 --warmup 2
python3 summarize_root_cause.py client.jsonl server.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_root_cause_probe.py
```

Capture each stdout separately and privately. For host/guest/container controls,
keep code, timing and logging fixed; use `--pull=never`, read-only source mounts,
no devices, and `--network none` for the container's local timer control. Local
ROS timer controls create no publisher/subscriber traffic. They report callback
intervals, not ROS release-phase lateness. Match socket RTT and arrival samples
by the sequence numbers **sent** after client warmup; a receiver's different
warmup or a delayed warmup echo must not contaminate the window. Zero missing
echoes does not mean zero network packet loss or acceptable permit availability.
RTT minus the small frame-processing interval is not a one-way age estimate.
The focused report defines repetitions, ordering, source revisions, burst controls,
limitations and the separately coordinated Ethernet comparison. Do not start the
full E2 acceptance matrix from a favorable short diagnostic result.

## 6. Adopted qualification by flow

[E2-FLOW-1](../../docs/software/turtle-duo-e2-flow-review.md) was approved by me prospectively from 28 Dec 2026, 23:28:39 UTC, with directed disconnected
validation authorized. It separates diagnostic transport results, per-task
non-authority inference quality and actual motion-permit/control availability.
The [directed flow results](../../docs/software/turtle-duo-e2-flow-results.md)
record actual coverage and blockers; no qualification follows from adoption
alone. All earlier evaluators/results and E1 source/criteria remain unchanged;
no full matrix, production provisioning or physical actuator path is authorized.

## 7. Directed W0 service and F6 provenance fixtures

`flow_w0.py`, `run_flow_w0.py` and `test_flow_w0.py` implement only the
[registered native W0 fixture profile](../../docs/software/turtle-duo-e2-flow-w0-native-profile.json).
The worker binds loopback only, uses a disposable mode-0600 synthetic key outside
the repository, bounds frames/connections and allows one live request with no
waiting queue. It has no production inference endpoint, ROS authority type,
actuator interface or real-provider credential. Deliberate fault injection is
enabled only for the separate finite fault corpus. Request receipt/queue/retry
cannot extend the original client deadline. A diagnostic observation extension
can collect an actually late response, but cannot make it usable.

From this directory, with an existing compatible Python and private result
directories selected locally:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_flow_w0.py
python3 run_flow_w0.py --stage smoke --out "$PRIVATE_RESULTS/smoke"
python3 run_flow_w0.py --stage faults --out "$PRIVATE_RESULTS/faults"
python3 run_flow_w0.py --stage normal --out "$PRIVATE_RESULTS/normal"
```

The normal stage is three 360 s windows at 1 Hz with 20 warm-up requests each.
It refuses to overwrite a completed cell. Smoke results and fault outcomes
never enter the normal-service success denominator. Raw results and worker
stdout/stderr remain private; preserve failed attempts and original source
hashes. These commands do not qualify production isolation, models or motion.

`flow_ros_probe.py` is a distinct F6 adapter requiring operator-confirmed
physical isolation, domain 188, the pinned Zenoh RMW and a synthetic namespace.
It records bounded application-point timing with an owned Context/executor and
natural finite closure. It does not patch the old echo source or E1 guard,
and supplies neither internal RMW queue contents nor an authenticated permit
age. Run only on the approved isolated bench with existing image/packages;
its session, route, source hash, QoS/pattern and timing must be registered before
execution. Keep it separate from an inference-alone measurement window.

`summarize_flow_validation.py` builds sanitized cycle aggregates from the private
runner layout. Missing windows remain incomplete, and legacy echo criteria are
reused only as characterization, without RTT/2 freshness inference. The
[directed results](../../docs/software/turtle-duo-e2-flow-results.md) state actual
coverage and blockers. Do not copy the guard-restricted E1 ROS entry point to
the LAN or weaken its guard to obtain a new B claim.

## 8. E2-only typed authority and disconnected gateway/stub

The owner authorized implementation and directed F0–F3 bench validation on
29 Dec 2026. [Integration and measured limitations](../../docs/software/turtle-duo-e2-authority-integration.md)
and the [registered profile](../../docs/software/turtle-duo-e2-authority-profile.json)
are canonical. This is a new E2 entry point, not the E1 launcher on the LAN.
The original E1 guard, source and criteria must remain untouched.

`flow_authority.py` supervises the Pi-side typed gate, PID/UID-bound private
serial gateway, MCU stub and native virtual watchdog. It only accepts a fresh
supervisor-created Linux PTY, never an arbitrary device path. Local virtual ARM
is a finite supervisor fixture operation, with no ROS ARM service. The
`flow_authority_edge.py` synthetic caregiver role runs on Linux in the existing
Mac image; no inference worker gets its temporary authority credential.

`flow_authority_setup.py manifest` independently reads generated hashes and
checks CDR on each endpoint after compiling the unchanged IDL in a temporary
workspace with the already installed Jazzy generators. Compare the full
manifests before execution; do not install/update packages or pull an image to
make them match. Bootstrap is stdin-only JSON with `config` and
`synthetic_key_b64`: locally generated 16-byte synthetic hex identities for
`pi_boot`, `mcu_boot`, `edge_boot`, `session`, `serial_session`, `map_id`, `nonce`,
`grant_id`, `goal_id`, `pair_challenge`, plus the matched `interface_hash`, and
one fresh 32-byte random key. Generate/transport it only through the authorized
private maintenance boundary, never argv, logs, public files or the Git tree.
`initialize --root` refuses an existing scratch directory and writes mode-0600
configuration and private boot-local credential records; it does not provision
an account or a production credential. The same key has independently sampled
local lifetimes on the two endpoints.

After current isolation/health/network authorization, existing package/image
checks, independent type comparison and registration, the component commands
are:

```sh
# Linux, matching sourced ROS and temporary type workspace on each endpoint:
export ROS_DOMAIN_ID=188 RMW_IMPLEMENTATION=rmw_zenoh_cpp
export QUILLO_E2_PHYSICALLY_ISOLATED=1 PYTHONDONTWRITEBYTECODE=1
python3 flow_authority_setup.py manifest
# Feed an ephemeral private bootstrap on stdin separately at each endpoint:
python3 flow_authority_setup.py initialize --root "$PI_SCRATCH" < "$PRIVATE_BOOTSTRAP"
# Compile the unchanged virtual-only watchdog into the Pi scratch directory:
c++ -std=c++17 -O2 -Wall -Wextra -Werror \
  ../turtle-duo-contract-lab/virtual_watchdog.cpp -o "$PI_SCRATCH/watchdog"
# Edge first, in the existing image, with its separately initialized scratch:
python3 flow_authority_edge.py --config "$EDGE_SCRATCH/config.json" --scenario normal --duration 25
# Pi, in a second supervised capture:
python3 flow_authority.py --config "$PI_SCRATCH/config.json" --scenario normal --duration 18
```

Supply only the currently authorized router endpoint locally, never a public
address/example copied into the graph. Use `--pull=never`, dropped capabilities,
no-new-privileges, read-only source and no devices/Docker socket for the edge
container. Keep its temporary stores inside the container. Delete private
bootstrap material and both endpoint stores at closure, and stop only owned
processes. Raw stdout/stderr and endpoint/configuration records stay private.

The registered directed scenarios are `normal`, `cancel`, `stop_service`,
`stop_topic`, `permit_pause`, `bad_mac`, `replay`, `stale`, `wrong_context`,
`clock_bad_tag`, `ranges_loss`, `partial_write`, `blocked_write`,
`credential_revoke` and `parked`. A later targeted `startup_bad_clock` scenario
checks denied map installation before ARM and finite clean closure. Scenario
faults never enable hardware; the blocked-writer hold is synthetic and the
partial-write case writes exactly one byte to the owned PTY. Keep positive
controls, observed injection/effect, timing and no-rearm evidence separate.
Unsuccessful controls and unclean preparation are retained, never retried
inside a case or discarded as warmup.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_flow_authority.py test_summarize_flow_authority.py
python3 summarize_flow_authority.py --run-dir "$PRIVATE_RUN" --out "$SANITIZED_AGGREGATE"
```

The summarizer uses the registered private capture layout, publishes no keys or
endpoints, and requires complete process evidence and causal predicates for
its finite checks. No aggregate B PASS is formed. A short scoped PASS does not
satisfy five-minute windows, ten eligible S05 repetitions, a one-hour soak,
production trust, shared-resource qualification or C/D. Typed asynchronous
results remain ABORTED/STATUS_UNKNOWN with unconfirmed physical stop.
