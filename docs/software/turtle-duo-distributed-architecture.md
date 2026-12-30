# Quillo Turtle Duo V1 — Distributed Physical AI architecture

**Current · 2026-12-25 design baseline, consolidated 2026-12-26; not an implementation or a release to move.**

**Implementation status reviewed 30 December 2026:** this document specifies the full intended system. [E1/A](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) is implemented and accepted only for the isolated reference profile and supported synthetic forward subset. [E2 typed Pi/edge integration and v10 diagnostics](turtle-duo-e2-authority-integration.md) are partial disconnected bench implementations, not an accepted production deployment. B remains OPEN / NO-GO; C/D and all assembled-robot qualification remain OPEN. No replacement gateway, transport or authority policy has been adopted by those diagnostics.
System-level [technical baseline](../platform/turtle-duo.md), [safety matrix](../platform/turtle-duo-safety.md) and [execution roadmap](../platform/turtle-duo-roadmap.md) define physical and phase gates. The full architecture and remaining contracts are design specifications; scoped lab implementation/acceptance is identified above and never authorizes physical drive.
Companion specifications: [ROS 2 and boundary contracts](turtle-duo-ros2-contracts.md),
[progressive inference experiments](turtle-duo-inference-experiments.md).
The approved Turtle Duo concept and Rev A engineering/electrical design are the
physical authority; all numerical software targets below are hypotheses until
measured on the actual assembly. The architecture does not release the circuit,
purchase list, battery installation, or motor operation.

## TL;DR

Distributed architecture separates local deterministic safety and classical navigation from replaceable edge/cloud inference and accessible audiovisual interaction on the phones; all deployment and physical performance targets require qualification.

## 1. Scope and architectural decisions

Turtle Duo is a small accessible household companion and a laboratory for
distributed Physical AI. It must remain useful without internet access: expressive
eyes/mouth, short Spanish sound/visual games, optional conversation, and bounded
autonomous movement on a qualified hard-floor envelope. Interaction must not
require speech. It is not a general-purpose autonomous navigation or assistive
medical device.

* **ROS 2 is a runtime requirement**, not just a visualization tool. Use Jazzy
  ROS Base on Ubuntu 24.04 ARM64 on the Raspberry Pi 4 (2 GB). Retain the ROS 2
  Jazzy Linux container on the MacBook Pro; native macOS inference processes
  remain outside the container where they can use supported accelerators.
* **Deterministic control and independent drive-energy isolation stay local.**
  ESP32-S3 owns wheel control, feedback, proximity/contact inputs and watchdog.
  Independent hardware owns traction cutoff and arm latch. Neither Linux, ROS,
  Wi-Fi, an AI model nor the phones may override them.
* **Goal-level offload, not remote actuator control.** The edge proposes a typed
  bounded task; the Pi executes a small classical reactive controller. A
  continuing edge authorization lease is required during V1 movement, even
  with local execution. No motion if the host is lost. No automatic recovery
  of motion following a fault. An experimental remote controller can only
  substitute the proposal source within this same gate.
* **Location-transparent inference, location-explicit authority.** Models can
  be selected per task, moved between preinstalled workers or executed in
  shadow; safety, ownership, permissions and deadlines cannot migrate.
* **Media by exception; metadata first.** Both existing phones are physically
  aboard, connected by Wi-Fi for AV and perception. No ROS runtime on iOS,
  additional camera, lidar, IMU, driven head, docking station, GPU or paid
  cloud service is required. No cloud dependency for V1.
* **Useful parked mode first.** The green rectangular button is for interaction
  and requests a stop while moving; it never arms the drive. The rear physical
  OFF and separate physical ARM remain caregiver controls. Games do not require
  traction power. A successful software demo is not physical validation.

The public documents deliberately omit private design file links, account
details, household maps, network identifiers, device identifiers, health
information and procurement data. They describe technical product requirements
and evidence in the versioned public repository only.

## 2. Logical and physical topology

[Deployment and trust boundary diagram](diagrams/deployment.md).
[Motion authorization and fault sequence](diagrams/motion-authorization.md).
[Inference dispatch diagram](diagrams/inference-dispatch.md).

| Location | Runtime / ownership | Why here |
|---|---|---|
| Independent traction circuitry | Physical latching drive OFF; separate edge-qualified ARM latch; NC bumper inhibit; external heartbeat watchdog; power/fault inhibit; default-off driver gate | Must stop even without software or logic power; no ROS interface to energize |
| ESP32-S3 | One high-priority deterministic safety/control loop, encoder counting/PID, motor current/driver fault status as available, sequential ultrasonic scheduler, debounce, no-progress/overspeed, green input handling, monotonic leases, bounded USB serial parser | Direct sensor/actuator access, no Wi-Fi or inference; motion safety independent of Pi or host availability |
| Pi 4, 2 GB | Lean ROS 2 base, local authorization gate, local controller, wired serial gateway, range/contact/odometry adapter, charge supervisor (only after electrical release), diagnostics and fixed transforms; Zenoh router | Minimal trusted robot-side coordination; stable typed interfaces and bounded resources |
| Upper iPhone (provisionally 7) | Existing eyes/display, local AV, front camera metadata, first audio master, microphone only when explicitly opened; local rendering and preloaded sounds; proposed local gaze reflex | Low-latency visual reflex and media minimization; iOS 15-compatible foreground app |
| Lower iPhone (provisionally 6s) | Existing mouth/display and timed lip track; optional front camera/low-rate perception after capability/profile changes and thermal check | Second upward viewpoint; lightweight baseline so secondary device is not a required compute resource |
| MacBook Pro, native macOS | Existing Python head bridge; AV/session gateway; interaction/game FSM; task and inference broker; local STT, TTS, language and vision adapters; in-memory session context (optional consented local preferences only); traces/benchmark storage | Existing hardware, acceleration where supported; no Linux VM GPU assumption |
| MacBook Pro, Linux ARM64 VM/container | ROS 2 participant, ROS↔native gateway, caregiver control UI backend, task client, perception fusion, optional mapping/planning/simulation and rosbag2 recorder | Reuse proven Jazzy environment and isolate heavy tools from Pi |
| Future edge/cloud | Optional inference worker behind outbound authenticated HTTPS from Mac; no ROS graph extension, robot network credentials, actuator or authorization APIs | Replaceable, constrained endpoint; never required for availability or safety |
| Dev/test | Existing computers, simulated phones/world, replay and mock workers | No additional hardware commitment; no work-specific infrastructure |

Phone roles are logical (eyes/mouth), not permanent device identifiers or
camera identities. Initial assignment is a design choice pending bench FOV,
audio, battery, thermal, installation and camera checks. No assumption of dual
capture, simultaneous AV and inference performance, or specialized accelerator
availability. Both phones retain their internal batteries; Lightning leads
may remain connected. Power distribution and charge switching are conditional
engineering work, not assumed available.

### Node map and ownership

Names below are logical nodes (not necessarily processes); exact public
interfaces are in the [contract registry](turtle-duo-ros2-contracts.md).
Each robot has namespace `/quillo/<robot_id>`; V1 single robot uses an opaque
configured ID such as `r1`. No physical identity in this ID.

| Node | Place | Inputs → outputs / responsibility |
|---|---|---|
| `motion_authority` | Pi, control process | local physical-state snapshot, caregiver grant and live host permit → goal acceptance, motion session, stop/terminal state; only authority to issue software permit, cannot arm hardware |
| `reactive_controller` | Pi, control process | accepted primitive + local range/encoder evidence → bounded velocity proposal; no direct hardware access |
| `velocity_gate` | Pi, control process | proposal + authority + fresh hardware state → constrained, expiring command; asserts inhibit on failure |
| `esp_gateway` | Pi, isolated I/O process | sole opened USB serial device; asks MCU challenge, sends authorized command, publishes state/odometry/ranges/events; zero/inhibit on error, no direct remote subscription for motor control |
| `robot_state_publisher` or minimal static broadcaster | Pi | measured transforms and robot geometry → TF; no simulated head joints |
| `charge_supervisor` | Pi, low priority, separate process | phone state, measured rail status, local charge policy → qualified switch outputs and state; absent until circuit release |
| `robot_diagnostics` | Pi | process/clock/link/resource counters and local structured status → bounded, low-rate diagnostic streams |
| `edge_gateway` | Linux VM on Mac | ROS action clients, telemetry and local authenticated native HTTP adapter; no publish to internal actuator interface |
| `caregiver_console` | Mac via edge gateway | human selects allowed primitive, explicit confirmation, stop; observes physical arm and goal state; no remote rearm |
| `head_bridge` + `interaction_manager` | native Mac | two existing WS clients, clock/AV adaptation; button event → game/session/AV; semantic suggestions only; exclusive head owner |
| `perception_fusion` | VM, with native inference adapters | camera observations, calibration/TF and approximate odometry → time-bounded scene evidence, optional nonbinding task suggestions |
| `inference_broker` | native Mac | task requirements, allowed data classes, provider capability/health, measured latency → selection, bounded queue, cancellation and validated result |
| `provider_worker[*]` | native Mac, phones, optional Pi or remote | task-specific preprocessing/model/postprocessing; emits typed observations, text or intent; no privileges to drive |
| `experiment_recorder` | Mac | sampled telemetry, sanitized provider and stage timing, rosbag2 allowlist; never in control path |

Prefer a small C++ ROS 2 control process (local composed nodes with bounded
queues, separate callback groups/executor for control vs noncritical work), a
separate C++ serial gateway with nonblocking I/O and a local-only IPC boundary,
and a separate low-priority charge/diagnostics path. Python is appropriate for
native bridge, experiments and edge logic. These choices do not make Linux
hard-real-time; independent hardware and the ESP safety loop remain essential.
Do not place ML, model loading, image decoding, rosbag recording, logging to disk,
blocking RPC, Wi-Fi callbacks or charge changes in a motor-control callback.
The ESP should use a bounded, allocation-free safety-loop design with
short interrupt handlers; exact scheduling and hardware timing must be measured.

## 3. Middleware, deployment and security

Use ROS 2 topics for asynchronous samples/state, services for short read-only
queries or idempotent non-motion controls, actions for bounded motion goals
and cancel/feedback/results. See contracts for schema and QoS. The command
channel is not a general ROS `/cmd_vel` bus: only the local gate can drive the
serial gateway. A namespace, ROS domain or topic remap is not authentication.

**Transport baseline:** `rmw_zenoh_cpp`, explicit Zenoh router on the Pi at boot,
Pi local sessions and Mac Jazzy container connecting to that router. Pin
compatible package builds (prior real link used rmw_zenoh 0.2.13 on both sides;
not a recommendation to freeze an unpatched package forever). Reuse
[router service and container](../../apps/ros2-link/README.md); inspect the
actual configuration, discovery mode, endpoint binding, permissions and
QoS behavior on the selected release. Do not mix DDS participants and Zenoh
RMW expecting automatic interoperability. DDS on a separate test graph is a
possible comparison, not a second production middleware or safety path.
The earlier TCP link can delay even best-effort samples, so use age/sequence
validation regardless of transport. Test deadline, lifespan, liveliness,
compatible offered/requested QoS, action cancellation and reconnect explicitly;
do not infer support for every DDS policy from API availability.

Separate traffic planes:
1. **Control:** small bounded ROS messages, local IPC, wired serial. Router
   loss invalidates host authorization; hardware remains independent.
2. **Perception:** sparse observations and calibration through ROS, optional
   bounded snapshot/media side channel directly phone↔Mac, never through Pi
   or the control executor by default.
3. **AV:** existing WebSocket protocol to Mac over local Wi-Fi; prioritize audio
   and UI over optional video, no unbounded queues. Native Mac to its VM uses
   narrowly bound authenticated RPC, not a forwarding proxy for arbitrary ROS.
   For scale, microphone PCM at 16 kHz/16-bit mono is 256 kb/s and
   TTS 24 kHz/16-bit mono is 384 kb/s payload during playback. A hypothetical
   uncompressed VGA RGB 15 fps feed would be about 111 Mb/s per camera;
   avoid it entirely. After implementing the optional snapshot path,
   start at <=1 JPEG/s per camera, target <=128 KiB/frame (~2.1 Mb/s
   for both), hard frame limit per head v1 of 256 KiB; rate/byte caps
   drop old frames and reduce load when permit/AV gap grows. Actual sizes,
   compression cost and link overhead measured, not assumed.
4. **Inference:** native brokers/workers; optional outbound TLS only; application
   request contracts independent of the ROS wire format.
5. **Maintenance:** separately authenticated admin access; diagnostics are
   informative only. No router/admin port exposed to the public internet.

A private trusted LAN with local firewall allowlists and explicitly approved
peers is the maximum initial bench trust model; existing v1 head WS is plaintext
and not authenticated, so it is limited to this isolated environment without
sensitive media. Before household runtime with remote AV/media or shared/untrusted
networks, add authenticated encrypted pairing (e.g. pinned TLS/WSS or an
equivalent authenticated local tunnel, subject to iOS 15 feasibility), reject
unknown peers and prevent arbitrary commands. If not feasible, keep AV local
and bench-only network use; no privacy-sensitive streaming. Use router-side
authentication/ACL/TLS where supported and tested on the pinned Zenoh release;
if unavailable, use OS firewall/private connection plus an authenticated
application gateway, keep trusted motion plane isolated, and block untrusted
clients. Never equate ACLs or CRC with functional safety. Require authenticated
caregiver grant (short-lived, locally checked and bound to arm epoch); an
attacker on the LAN must not be able to issue one. Where endpoint-level ROS
permission granularity is unproven, isolate the actuator IPC and do not accept
untrusted ROS participants even with signed grants. A signed grant alone does not authenticate subsequent permits: bind every
permit to the trusted gateway with a verified per-message MAC (or equivalent
verified endpoint authentication), context/sequence/deadline covered. No node discovering a
topic gets access to the serial device. Credentials local only, least privilege,
redacted logs; no real addresses in source. Deny inbound cloud access and
no generic remote tool calls from models.

Use macOS native worker processes communicating with the container through a
measured loopback/VM-only interface with authentication and narrowly allowed
methods. Bind host/VM services only where required by VM networking; verify
port routing and isolation with actual Colima. Explicit host sleep/suspend
and VM restart invalidate motion, not auto-restart. Baseline launch sequence:
hardware OFF, MCU safe boot, serial handshake, Pi gate disabled, router and
telemetry, edge health/clock sync and AV handshake; only after physical release
and checks may a caregiver locally ARM and grant a fresh primitive. All
processes may restart for *availability*, never for motion authorization.

## 4. Inference broker and placement policy

A capability is a semantic contract (e.g. detect faces, classify a target,
transcribe Spanish, synthesize Spanish, choose game response, propose a task),
not an IP address or model name. Decouple adapters from callers. Version
task schema, model artifact/digest and preprocessing/calibration revision;
maintain a static allowlist and ephemeral worker health/capacity registry.
Runtime placement means selecting among **already deployed** compatible
workers at request or safe session boundaries, not hot-migrating a model or
its private state. New model installation is explicit and verified before
registration.

| Capability | Baseline | Alternative / learning experiment | Fallback |
|---|---|---|---|
| gaze/face metadata | upper iPhone ISP and local rendering; Mac bridge maps boxes to gaze | on-phone gaze loop (new), lower iPhone when enabled; Vision/Core ML CPU/GPU, Mac detector from consented frames | neutral eyes, no need to identify anyone |
| visual target/scene class | Mac local model on explicit snapshots | small Core ML model on either phone; tiny Pi classifier on sanitized test tensors only if resource gate passes; remote synthetic inputs | no result, no visual task; sonar safety unchanged |
| speech recognition | Mac native local whisper.cpp adapter (earlier synthetic connectivity demonstrated) | offline phone recognition only if exact device/language offline verified; remote synthetic audio only by default | button/pictograms and preloaded sounds |
| synthesis | Mac local Spanish voice/streaming adapter; preloaded cues on phone | verified offline iOS speech / another local voice; optional remote synthetic text | preloaded cues, visual feedback |
| game and interaction | deterministic FSM with local assets, Mac when connected | standalone parked iPhone mini-game; optional language model for content only | simple predictable local screen/cue; no motion |
| dialogue/semantic intent | small local Mac model only if memory/latency permits; rules baseline | alternate local models, simulated edge endpoint, optional explicit free/owned remote | deterministic limited choices, say unable/help |
| reactive navigation | Pi classical primitives, ESP veto | candidate learned policy in simulation/shadow or alternate bounded proposal source | stop, local/manual rearm on fault; never cloud actuator control |
| MCU safety | local deterministic only | **not assignable** | hardware cutoff/latch |

ESP is not an inference worker for V1. Local simple filtering/control is not
an AI requirement. Core ML may use CPU or GPU on these old phones; choose
supported model ops/deployment target and measure, not assume a Neural Engine.
Pi worker is opt-in parked only initially; never start an experiment if the
baseline control/AV system lacks resource headroom. Offload by data minimization:
send metadata instead of images wherever it meets the task. Requiring joint
inference across devices is a later measured experiment, not necessary for
initial use.

Selection:
1. Check task and input validation, user/caregiver permission and allowed data
   locality; deny unapproved external data egress, paid work, unknown model
   versions, unsupported schema, stale observation.
2. Filter registered healthy workers with sufficient memory/thermal headroom,
   queue slots and compatible input/capability. Offline/local-only mode filters
   out any remote worker. Inference cannot change these policies.
3. Estimate end-to-end tail latency from observed transfer, queue, model,
   postprocess and return budgets, plus uncertainty; reject candidates unlikely
   to complete before deadline. Select lowest admissible cost in a multi-objective
   policy (deadline, quality floor, privacy, energy, bandwidth, actual cost).
   Initial static preference phone for reflex, Mac for larger inference; dynamic
   ranking in experiment only. Unknown latency means cold benchmark, not a
   guaranteed SLA. Provider commitment/queue reserve is atomic.
4. Bind request ID, interaction epoch, input frame IDs, task/model contract,
   selected attempt and remaining deadline. Queue bounded (live images latest
   only; user utterances one in flight); cancel on stale input/session or stop.
   Late/duplicate responses discarded independently of remote cancellation.
5. On non-safety failure, retry at most once on an allowed alternate if time
   remains and no side effects; use same logical request ID, new attempt.
   Circuit breaker with cool-down, stable healthy samples before switching,
   hysteresis to avoid thrash. No retry of motion execution, no duplicate TTS
   or game event playback. Fallback to rules or explicit unavailable.
6. Return typed result plus provenance and validity. A low-confidence or malformed
   result is not actionable; never accept arbitrary LLM output as a goal,
   executable command, function, URL, shell code or parameter change. A task
   policy checks intent and caregiver confirmation, then the Pi accepts only
   an allowed bounded primitive. Scene inference cannot declare a physical
   safety zone clear.

Placement changes must be observable and reproducible; record worker, policy
version, model digest, input shape, preprocessing, reason, estimates and
actual stage timings. Preserve session/task IDs across provider switches,
not hidden model KV state; state remains with the interaction manager.
Do not store raw private data as a benchmark artefact.

## 5. Motion and safety boundary

Physical release conditions (Rev A): electrical OFF cuts traction supply
independently, latch asynchronously clears on NC bumper open, power loss,
driver fault or external watchdog expiry; local MCU gates speed/acceleration,
feedback/no-progress, proximity, validity, goal distance/time and command
freshness. Motor current limits and actual geometry, stopping distance and
coverage need physical validation. No safety certification is claimed.
Maintain fail-low drive enable and verify energy removal/coast; software stop
is not instantaneous mechanical stop. Software cannot set the hardware latch.

Use this hierarchy: OFF / independent hardware inhibit > ESP safety > Pi
gate > caregiver-approved bounded goal > edge planner > AI suggestions.
A physical state report is evidence, not an arm command. A network STOP is
best effort supplemental; local physical OFF remains definitive. Pressing
green while moving requests stop directly at ESP independently of network.
At a fault, clear GPIO MCU permit / latch, invalidate grants and goals, send
status, and stop. No reverse after contact and no automatic restart even on
a perfect link. A normal completed primitive also closes its goal and serial
lease; initial design deliberately requires new caregiver confirmation for each
primitive and disarms at completion, so each demonstration has a fresh physical
arm. This is conservative and may reduce usability; changing it requires
explicit safety review. Cancel is disarming, not pause/resume.

| Provisional target (not verified) | Owner/validation |
|---|---|
| Clear-floor cruise up to 0.25 m/s only after engineering release; start at 0.05 m/s; slow approach 0.05–0.10 | ESP and Pi caps; measured load, brakes, contact and outer-sweep limits |
| Turn outer sweep <=0.10 m/s; initial <=0.5 rad/s; reverse disabled outside separately supervised crawl tests | Pi + MCU validate actual swept radius and valid all-direction coverage |
| Host authorization period 50 ms, original send age upper bound <=250 ms, receive silence expiry <=150 ms | Pi gate; clock mapping/uncertainty check; not a Wi-Fi safety guarantee |
| Serial valid-command lease <=150 ms, external hardware watchdog <=150 ms; MCU loop target 100 Hz with fast sensor/contact handling | Measure actual worst age, response, scheduling and torque removal; budgets are concurrent only when independent, never blindly sum or take minimum |
| Four sequential sonar candidates: roughly 60 ms between pings, full revisit ~240 ms; stop threshold at least 250 mm sensor-relative, provisional slow band 350 mm | ESP local validity/coverage and actual stopping geometry; stale/missing/unknown is not free space |
| No-progress target <=300 ms at cruise; slow-range tick spacing and force/current qualification required | ESP; no repeated pushes or sustained blocked motor |
| Pi temperature <=70°C candidate, no undervoltage or throttle during intended run | measure integrated CPU, radio, sensors, power switching and actual case |

The 250 ms host age is an upper bound on the authorizing sample, **not** a
claim that all faults stop within 250 ms. Pi truncates MCU leases to remaining
authorization/goal time; loss of that lease triggers local inhibit. For each
fault measure the actual total from fault injection to motor disable and
stationary dummy, with worst loaded pack and speed. At 0.25 m/s, 250 ms alone
is 62.5 mm before any braking; design clear space and speed from measured
sensor age, reaction, deceleration/coast, overhang, uncertainty and margin.
See engineering gates before physical testing.

### Failure and degradation matrix

| Fault | Mandatory local outcome | Parked/AV outcome and recovery |
|---|---|---|
| OFF, bumper NC open, driver fault, overspeed/no-progress, brownout, watchdog | hardware/MCU latch clear; goal terminal; no automatic reverse | if separately powered, acknowledge and ask caregiver; physical inspection/reset, local deliberate ARM edge and new grant |
| Pi crash, USB loss, invalid/missing serial command | ESP expires local lease and clears latch; external supervisor independently covers lost valid heartbeat | phone/Mac AV remains if link healthy; Pi reboot disabled |
| Router/Wi-Fi/edge heartbeat loss, VM crash, stale/duplicated/wrong-epoch authority or clock invalid | Pi invalidates motion and inhibits; if Pi cannot signal, MCU lease expires | phone safe-state after existing 3 s timeout; local non-motion cues; reconnect only restores communications |
| Proximity invalid, no echo, coverage loss, unknown swept sector | no new move, or halt and latch fault if moving; no treating unknown as clear | explain obstacle/uncertainty, ask for help |
| Phone loss, camera disabled, permissions denied | stop active task if it depends on that phone/camera; local safety still independent; no new AV-dependent motion | keep one healthy role if available, standalone parked activity or clear unavailable cue; no rearming |
| Inference timeout, model crash, blocked provider, internet loss | no new AI-driven goal; if active task requires result, stop and invalidate; baseline local movement never relies on cloud/AI | rules, local provider or unavailable; ignore late result |
| Pi resource pressure or thermal/power fault | shed optional media/ML/recording first while parked; if control deadlines or voltage fail, inhibit and latch | keep AV where possible; manual recovery after stable and reviewed conditions |
| Charge status missing, rail unsafe, phone abnormal thermal state | charge outputs OFF independently of motor safety; inhibit phone-dependent goal if required | keep cells as buffer where healthy; stop AV/use and seek service if device condition suspect |

Physical ARM must be a new local edge after the fault is cleared, holding
the switch cannot rearm. New boot IDs and arm epoch close stale sessions.
Neither ROS action status, reconnect, fresh messages, green button, caregiver
UI alone nor an inference response restores movement. See the contract for
the two-stage authorization and immutable deadlines.

## 6. Perception and progressive navigation

Initial camera modes: fixed upper pitch 15° back from vertical and lower
30°; upper is relatively better for floor, lower for faces. Front cameras
both look up by nominal pitch; exact extrinsics, FOV/crop, mirroring, lens
offset and obscuration need measurement. At illustrative upper lens height
0.197 m and symmetric vertical FOV 50°, flat-floor blind zone is
0.197/tan(25°−15°) ≈ 1.12 m from lens; the lower camera at 30° sees no flat
floor under that assumption. This is illustrative geometry, not a camera
specification or obstacle-detection range. Four proximity channels and four
NC zones are provisional engineering inputs (actual placement and coverage
gated). Single-channel wheel feedback may not measure direction/slip; local
odometry is approximate. No inferred map or depth can bypass proximity/bumper.

1. **Parked single-camera**: existing eyes profile, metadata-only face
   boxes (anonymous ephemeral tracks, ISP yaw is unsigned magnitude). Existing H1
   bridge maps boxes to gaze.set; the phone renders it. A fully on-phone
   closed gaze loop is proposed new work (compare it with the bridge); no
   motors follow the gaze.
2. **Parked dual-camera**: capability-gated change to mouth profile and
   capture path. Each observation has source role, capture session/seq, mapped
   capture time with uncertainty, calibration and validity. Measure actual
   app-mode FOV; calibrated `base_link` to optical transforms, intrinsics
   and distortion for each exact resolution/crop; if unavailable no
   metric fusion. Match frames by mapped time (initial <=100 ms plus measured
   uncertainty); do not fuse if clock/calibration invalid. Treat asynchronous
   viewpoints as independent rays, not factory-synchronized stereo; derive
   conservative tracks with covariances/age, never hallucinate range from
   a single box. No persistent identity, face embeddings or biometric tracking.
3. **Closed classical baseline**: stationary then qualified dummy movement,
   finite forward segment, local sensor-sector validity, slow/stop thresholds,
   odometry/time/distance bound and assistance request. Clear means *measured
   permitted sector and bounded path*, not missing echo. No autonomous
   reverse or recovery after bumper; an intentional new short turn only after
   full swept clearance and caregiver authorization. Restrict directions or
   remain parked if sonar geometry/echo behavior cannot establish safe coverage.
4. **Vision-assisted semantic navigation**: visual observations suggest target
   bearing/class and likely obstacles outside near-field. Old tracks fade;
   if vision cannot update or conflicts with local evidence, slow/stop or
   abandon task. Start with fixed non-person test targets and printed markers
   if available. Goal primitives remain bounded; no implicit gross turns from
   interaction. No map-required V1, no unrestricted home exploration.
5. **Post-V1 visual SLAM and Nav2 experiment (E13)**: explicitly retained
   in the research roadmap (26 Dec 2026), not a V1 delivery dependency.
   Removing the lidar made the earlier laser-based mapping/localization
   pipeline unsuitable, not Nav2 itself. Investigate visual odometry and
   visual SLAM using the existing iPhones as camera sources and the Mac as
   processing/ROS 2 edge, optionally combining validated wheel odometry.
   Start with one camera, then assess whether the second asynchronous viewpoint
   improves localization; no assumed stereo, IMU, lidar, depth camera, paid
   service or new hardware. Select a compatible visual SLAM implementation
   only after capture, calibration and resource feasibility tests. SLAM Toolbox
   and AMCL's previous laser-scan pipeline are not assumed reusable with
   these cameras. Nav2 needs a qualified metric map/localization, continuous
   odometry, consistent transforms and usable costmaps, not necessarily
   a lidar. Keep unknown space unknown; do not disguise sparse sonars as
   a full laser scan or free-space evidence. Once those inputs are measured,
   run Nav2 on the Mac in simulation/replay and shadow mode, then consider
   controlled dummy trials through the existing motion authority and local
   gate, with a new approval for any extended goal or mode. Rewrite the
   robot description and sensor model for the actual chassis; old lidar/
   IMU/docking simulation is not validation. No planner, map or localization
   result supersedes independent hardware/MCU stops. If visual localization
   fails, retain reactive V1 with no purchase required. See the dedicated
   [E13 experiment](turtle-duo-inference-experiments.md#9-e13-post-v1-visual-slam-and-nav2).
   Upstream references: [Nav2 state estimation](https://docs.nav2.org/rolling/getting_started/navigation_concepts/state_estimation/)
   and [Jazzy laser-based mapping tutorial](https://ros-navigation.github.io/mkdocs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/sensors/mapping_localization/). Pin and verify the actual Jazzy APIs before implementation.

6. **Other research**: shadow topological route memory or learned policies
   versus the classical baseline; independent of E13. No unrestricted
   autonomous exploration or certified obstacle avoidance.

## 7. Accessible audiovisual behavior and charging

Interaction manager maintains a deterministic session FSM:
`PARKED_IDLE → ACTIVITY → WAIT_FOR_CHOICE → FEEDBACK → PARKED_IDLE`;
`MOTION` is separate and preempts games; `HELP/DEGRADED` is reachable from
any state. A green press while parked is an edge, not continuously repeated
selection: neutral acknowledgment, next/continue/choose by visible context,
simple choice scanning with generous adjustable wait/repeat and debounce.
Caregiver can pause/cancel and configure sound volume/timing; no speech
required. Start with short Spanish prompts, high-contrast large pictograms,
expressive black-background screens and preloaded cue/sound games (e.g.
choose a sound, turn-taking, predictable cause/effect). No forced time limits,
competitive pressure or camera requirement. Validate with caregiver while
parked; never use intended user as obstacle or stress-test subject.

Baseline audio master is one phone, second muted; retain AEC, microphone
closed by default, up to 15 s default/30 s hard session maximum, new explicit
choice/consent for each open. No always-listening mode. In the actual existing audio implementation
`mic_open` denotes the streaming session, not necessarily the physical
microphone hardware: iOS voice processing may keep the input active during
playout until the engine idles. Verify no frames are transmitted/stored
outside explicit sessions; do not claim hardware mic isolation from that
flag alone. Keep the engine idle-stop behavior and a clear permission cue.
TTS stream and mouth
track tied to one utterance, bridge monotonic clock and measured acoustic
onset (H1 offset not resolved); drop late animations. If sync unreliable,
use neutral mouth rather than misleading lip sync. Thermal degradation
sheds media first, lower rate or disable inference; serious/critical state
stops optional AV as appropriate. Privacy indicator/clear feedback for enabled
camera/mic; images/audio not retained by default. Local safe-state closes
capture, cancels playback and sleeps/neutralizes face; use explicit local
parked game state if later implemented. Existing app has local cues, **not**
a verified offline green-button game: when Mac link is absent the green event
cannot reach the phones in baseline. A future low-bandwidth Pi-owned bridge
fallback or standalone touch-accessible game is optional; single bridge per
phone, explicit owner handover while parked, close sessions and invalidate
epochs. No automatic control handover and no extra hardware assumed.

Once the electrical charging circuit is qualified, Pi supervises independent
default-off switched 5 V charge channels from a protected independent stationary source, not through Pi USB/GPIO power,
with permanent Lightning connections. Parked charging first, one phone at a
time, candidate configurable 50–80% hysteresis and measured current/temperature;
no reliance on phone OS fixed charge cap. The phone heartbeat provides battery
fraction/state and thermal status, combined with local rail/enable feedback.
If telemetry stale (>3 s candidate), null, overheated, rail droop, restart or
fault, switch both OFF; do not keep charging on an old heartbeat. Motion charging
disabled until separate power/thermal/strain qualification. Physical switch,
power source, feedback and fail-off hardware still open; if absent, charge
state is UNAVAILABLE and agreed stationary manual charging is fallback.
Do not assume both devices can sustain runtime or the shared supply can
support simultaneous charge and compute. No battery modification or new spend
authorized; validate supervised stationary AV/endurance and device suitability.

## 8. Observability and resource risks

Correlate messages/actions/provider calls by run, robot boot, arm/goal,
trace, camera and utterance IDs. Timestamp at capture, send, receipt, enqueue,
inference start/end, result validation, physical feedback and gate/MCU cutoff;
record monotonic local durations and cross-clock offset/error. Report p50,
p95, p99, max, missed deadlines/requests, queue drops, duplicates, longest
valid-sample gap, stops/hour and reason, task correctness and energy/cost.
Do not compare two clocks without uncertainty bounds; RTT/2 only an estimate.
Do not infer physical response from ROS timestamps alone. Benchmarks and
criteria in [experiments](turtle-duo-inference-experiments.md).

Keep telemetry summaries and allowlisted rosbag2 on Mac, rolling memory logs
on Pi/phones, bounded journal and no media in public traces. Opt-in synthetic
media experiments only; real household validation local in memory or private
short-lived restricted storage with explicit permission/deletion, never Git.
Log provider IDs and timing, not prompt/audio/text contents. Count lost samples,
do not hide failed runs, power/thermal/clock state recorded beside each result.

Pi budget: ROS Base + router + lean gate/gateway, no desktop, local large
model, Nav2, SLAM, image processing or continuous rosbag. Prior CPU-only
test with fan case measured 3.19 W idle, 5.8 W peak, 45°C max and 4.99 V min
(no throttle); this does not establish combined resource/power margin.
Prior router unit has a 256 MB cap; measure actual proportional RSS and
cgroup memory including kernel/socket buffers. Provisional baseline gate:
MemAvailable >=400 MiB sustained, no OOM or sustained swap activity,
>=5 GiB free disk, no control deadline misses in soak, CPU headroom >=30%
on aggregate with no saturated control core, <=70°C and no undervoltage.
These are experimental guardrails, not safety guarantees. Read
/proc/meminfo, per-process PSS, cgroup memory/CPU/pressure, storage/log
growth, serial queues and MCU heartbeat independent of the host.
If limits fail, trim agents/CLI daemon/logs, combine local callbacks, use C++
and restrict media/optional workers, move noncritical planning to Mac. Never
loosen watchdogs or disable runtime ROS to hide pressure. Keep a safe parked
configuration if even minimal graph fails. [E2 preflight and partial resource measurements](turtle-duo-e2-results.md) record observed OS/package/resource data for the disconnected configuration. Representative integrated resource/soak and power qualification remain pending; do not treat the original planning envelope as measured usage.

### Residual risks and decisions

| Risk | Mitigation / gate |
|---|---|
| Prior Wi-Fi stalls exceed the new lease | Measure bidirectional age/gap with actual AV load; frequent safe stops may make mobility impractical; remain parked until link/operating mode qualified |
| Pi 2 GB / storage / power contention | Resource/soak gate, capped queues and C++ minimal runtime, native Mac models, no large local inference |
| Legacy phones, signing and existing snapshots unsupported | iOS 15 compatibility and real two-device installation, permissions, profile expiry and restart tests; metadata-only baseline, no claimed dual streaming |
| Phone battery suitability and charge rail uncertainty | Stationary supervised endurance, qualified charge switch/rail feedback and default off; no repair/purchase assumed, keep unavailable option |
| Sonar blind spots, wheel slip, uncertain camera geometry | Restricted goal and direction, explicit unknown validity, dummy coverage/braking tests, no vision override |
| RMW security or QoS implementation mismatch | Test actual pinned Zenoh configuration; isolate graph and authenticate boundary; app deadlines independent; deny motion on validation failure |
| Model prompt injection, bad intent, stale results | Strict schema, human confirmation, local independent gate, epoch/cancel/TTL, no remote tool execution |
| Offline audio/game limitations | Current v1 local audio cues and safe-state only, future standalone parked activity needs implementation and user/caregiver validation |
| Usability vs conservative arm-per-primitive policy | Pilot from parked mode, measure intervention frequency; consider bounded multi-step goal only through later explicit reviewed authorization design |

## 9. Reuse, migration and implementation gates

| Existing asset | Reuse | Required adaptation / exclusion |
|---|---|---|
| [HeadCore / HeadTransport](../../apps/head/HeadCore/README.md), [conformance](../../apps/head/conformance/README.md) | JSON/binary parsing, session handshake, state, timeouts, shared fixtures | keep v1 compatibility; new role capabilities explicit, test unknown fields; auth and optional camera/inference protocol extensions separate |
| [HeadFace](../../apps/head/HeadFace/README.md), [HeadApp](../../apps/head/HeadApp/README.md) | existing eyes/mouth expression renderer and AV UI | fixed phones, capability gating, accessible parked games; no servos |
| [HeadPerception](../../apps/head/HeadPerception/README.md) and FrontCameraCapture/PerceptionController | anonymous ISP face metadata, camera lifecycle and conventions | currently eyes-only metadata; snapshot and WebRTC refused on both roles, Vision detector not implemented; lower capture/snapshot/model paths require changes; calibration and timing expansion |
| [HeadAudio](../../apps/head/HeadAudio/README.md), [head_bridge](../../apps/head-bridge/README.md) | audio/PCM, clocks, simulator, discovery, WS sessions, H1 measurement and local STT adapters | native Mac runtime + typed mapper, bounded queues (client inbox limit currently 2000, media callback rather than retained frames), validated acoustic timing, permissions, authenticated pairing |
| [head protocol v1](head-protocol.md) and schema | unchanged wire protocol initially | new features behind version/capability negotiation; never old gaze/pan suggestions as motor directives |
| [ros2-link](../../apps/ros2-link/README.md) | pinned VM/image, Pi router service, probe/statistics, trace replay, version checks | isolate endpoints/auth, refresh QoS/network tests, no old 500 ms watchdog/pass thresholds treated as requirement |
| [sim-env](../../apps/sim-env/README.md), phase1 freshness tests | replay traces, regression harness, failure injection, resource instrumentation | replace default resume policy B and simulated clock oracle; new strict state machine and real clock handshake, typed proposal, local serial stub; old model/lidar/maps historical only |
| [onboard policy](onboard-policy.md), [command freshness](../platform/historical/command-freshness.md) | learning/export/replay concepts and evidence | no legacy automatic resume, trained policy not baseline or direct actuation |
| [Historical system prompt](quillo-system-prompt.md) | short natural Spanish interaction and no invented capabilities | replace obsolete tool/permission assumptions; no prompt is an authorization boundary |
| [Head kiosk runbook](head-kiosk-runbook.md), [toolchain spike](toolchain-spike.md) | signing, foreground/kiosk and restart checks | iOS 15.6-compatible target, verify actual build/profile expiry, permission setup and restart on both devices; no erase, provisioning change or kiosk restriction without approval; touch fallback must remain accessible |
| [H1 results](head-h1-results.md), [Pi power evidence](../log/2026-12-15-pi-case-power.md) | dated bench tools/evidence | H1 physical targets pending; no AV purchase implied; integrated Pi/phone tests required |

Intended package boundaries (the isolated reference interface package already exists; this is not a list of fully deployed system packages):
`quillo_interfaces_v1`, `quillo_robot_control`, `quillo_esp_gateway`,
`quillo_robot_description`, `quillo_edge_gateway`,
`quillo_inference`, `quillo_experiments`. Keep iOS/head bridge in existing
trees; prefer adapters over rewrite. The interface package and isolated E1 reference tests already have scoped A acceptance. Continue qualification of the partial E2 subset, Pi resource/link and production trust/recovery with traction disconnected, parked AV and
accessibility, electrically qualified MCU and restrained dummy, staged
floor tests, only then any user-adjacent use with separate approval.
No commercial release dependency for synthetic experiments. No purchases,
implementations or software tests executed as part of this design.

### External technical references

- [ROS 2 Jazzy Ubuntu binary support and ROS Base](https://repo.test.ros2.org/en/jazzy/Installation/Alternatives/Ubuntu-Install-Binary.html).
- [ROS 2 Jazzy QoS compatibility and policies](https://repo.test.ros2.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html).
- [rmw_zenoh project](https://github.com/ros2/rmw_zenoh) — confirm the exact pinned version/configuration in the next implementation task; upstream release-specific source could not be retrieved in this review.
- [REP 103 coordinate conventions](https://www.ros.org/reps/rep-0103.html), [REP 105 frames](https://www.ros.org/reps/rep-0105.html).
- [Apple Core ML compute unit options](https://developer.apple.com/documentation/coreml/mlcomputeunits) — actual availability/performance on legacy iOS must be qualified.
