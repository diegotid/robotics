# Quillo Turtle Duo V1 — ROS 2 and boundary contracts

**System interface design originated 25 December 2026 · Implementation/status review 30 December 2026.** The minimum motion IDL and endpoints have scoped E1/A acceptance after 27 Dec clock-a2 validation; [later E2 Pi/edge integration](turtle-duo-e2-authority-integration.md) executes a disconnected synthetic subset. B remains OPEN / NO-GO; C/D remain OPEN. This is not a deployed production or physical runtime. [System safety verification](../platform/turtle-duo-safety.md) and [roadmap](../platform/turtle-duo-roadmap.md) define physical release and integration gates. Companion: [architecture](turtle-duo-distributed-architecture.md)
and [experiments](turtle-duo-inference-experiments.md). Rev A engineering
controls physical limits; all time/rate/size values marked as initial targets
are subject to measured qualification. No interface can arm the hardware remotely.

## TL;DR

Defines how ROS 2 components exchange authorized goals, expiring permissions, sensor data and inference results. Independent local safety can reject movement; remote arming and automatic restart are forbidden, with real integration still unverified.

**Phase 2 implementation note (26 Dec 2026):** see the
[contract lab](../../apps/turtle-duo-contract-lab/README.md),
[reference integration profile](turtle-duo-e1-profile.md) and
[executed results/open gates](turtle-duo-phase2-results.md). Package 1.1.0 adds
PairSession and AuthenticatedClockExchange while retaining all original 22
source interfaces. Both Jazzy ends compile compatible types; twelve ROS
scenarios exercise paired authenticated clock-map installation and typed stop.
A reference credential lifecycle, full eleven-type serial parser and actual
private Unix/allocated-PTY boundary are implemented. The latest complete process
campaign is **251/260 PASS, nine FAIL**; that review kept E1 open. Its then-mandatory
full-process gate is historical; the explicitly approved prospective allocation
is recorded in the [roadmap A–D gates](../platform/turtle-duo-roadmap.md#acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026). The [focused engineering review](turtle-duo-e1-engineering-review.md)
separates deterministic semantics from scheduler/physical timing and assigns
reference security obligations to E1 versus deployment enforcement to E2.
The retained 254/260 and 258/260 records remain unchanged. Clean executor teardown passes the
new regression, superseding the earlier unresolved warning only.

**27 Dec clock-a2 decision:** I approved either causally proven clock
protection order, retaining every safety limit/margin. New directed clock cases
**6/6 PASS** complete scoped E1/A acceptance; B/C/D remain open separately.
See the [current acceptance record](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance)
and [canonical two-route criterion](turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026).

The broader non-motion IDL remains a logical design; use the E1/E2 reports to identify the exact generated and exercised subset. The installed RMW does not enforce all tested
requested/offered/lifespan assumptions and lacks the tested deadline/liveliness
event APIs: explicit admission and original application/MCU timers remain
mandatory. The old unauthenticated ClockExchange type cannot install a map;
there is no permissive downgrade or released actuator endpoint. The logical
system contract below remains authoritative; the reference profile cannot
raise its safety bounds or qualify physical/production operation.

## 1. Naming, versions and data conventions

All robot-relative paths below expand to `/quillo/<robot_id>/<path>` (example
`/quillo/r1/safety/state`). Node names are scoped to this namespace. Standard
`tf` and `tf_static` may be remapped within it; use globally unique frame IDs
(e.g. `r1/base_link`) and consistent remaps for tools. Use a configured local
robot ID, no serial number. ROS standard interfaces retain their upstream names;
custom types below are proposed members of `quillo_interfaces_v1` (msg/srv/action).
A major incompatible change creates a new interface/namespace or negotiated
API major version; minor additive JSON fields require capability negotiation
where they affect behavior. ROS IDL changes require compatible build/type
support across endpoints; do not assume additive ROS fields are wire-compatible.
Pin interface build hash and protocol major in startup manifest/handshake.
Reject unknown major; incompatible motion graph stays disarmed.

SI units: meters, seconds, rad/s, m/s, radians; battery fraction 0–1
with explicit validity. Never use NaN as a command or silently clamp
malformed packets. All vectors in REP 103: x forward, y left, z up;
camera optical frames x right, y down, z forward. Image coordinates normalized
top-left for existing head messages, not mirrored; convert deliberately.
`odom → base_link` continuous approximate local pose with covariance;
no `map → odom` V1 until locale/map method validated. Static transforms from
measured mounts to upper/lower optical and sonar frames, with revision;
unmeasured transforms flagged invalid (no metric fusion). Use
`sensor_msgs/CameraInfo` only with actual calibration. Standard
`nav_msgs/Odometry` covariance reflects encoder limitations, not confidence
derived from a model. No IMU or lidar assumed.

Custom structure notation below: u8/u16/u32/u64 and i32/i64 integer widths,
f32/f64 finite floats, bool, bounded strings/arrays; UUID = 16-byte unique
identifier, all-zero reserved invalid unless explicitly described. Define
enum values in future IDL in listed order starting at 0; unknown values
reject for control, degrade to UNKNOWN for telemetry. Limits enforced at
decode and admission; no unbounded arrays/strings in critical path.
Boot UUIDs generated anew each process/controller restart (unique per boot,
not a device identifier). Sequence u64 strictly increasing per
(boot, stream, session) or u32 serial with mandatory new session before wrap.
IDs retained only as long as needed for replay protection/trace; for a single
arm epoch cap accepted goals to one for V1.

### Time model and envelope

ROS Header stamps are ROS/system time for TF interoperability and diagnostics;
they are not the authority for safety. Real motion uses steady monotonic
clocks; disable simulation time on real control. Sim graph separate domain,
namespace and physical serial absent. All custom live data use:

| Structure | Fields |
|---|---|
| `SampleMeta` | `schema_minor:u16, source_boot:UUID, stream_seq:u64, capture_steady_ns:u64, valid_for_ms:u32, clock_map_id:UUID, trace_id:UUID, capture_valid:bool`; source clock, not receipt time. Capture may mean measured event/time of state snapshot; specify below. Clock map ID references receiver-local estimate. |
| `MotionContext` | `robot_boot:UUID, mcu_boot:UUID, edge_boot:UUID, arm_epoch:UUID, grant_id:UUID, goal_id:UUID, authority_session:UUID`; all exact matches, fresh per physical arm/new grant. |
| `TimedEnvelope` (host permit/proposal) | `context:MotionContext, seq:u64, created_edge_ns:u64, ttl_ms:u16, clock_map_id:UUID, trace_id:UUID`; original monotonic creation, TTL <=250 ms, no re-stamping at relay. |

Receiver maps sender monotonically stamped time into its local steady
time using a measured offset and uncertainty. Pi obtains four timestamp
samples from authenticated edge clock exchange (see service), chooses low
RTT estimates, tracks drift/error, repeats during running (initial 2 Hz;
mapping invalid after 1 s without reliable observation; initial uncertainty
limit 50 ms, aim much smaller). Account for scheduling/asymmetric link and
sample age; conservative bound from round-trip interval and drift. Reject
clock steps, boot/map mismatch, impossible future beyond uncertainty, invalid
mappings or uncertain age. For estimated age a and error e, accept only
if a+e <= TTL and a >= -e; remaining lifetime <= TTL-max(0,a+e).
Absolute receipt deadlines on receiver steady time never increase for
same envelope. No clock exchange extends an existing envelope. Use local
silence deadline separately; expire at earliest of TTL/lease/goal/health
expiry. Clock drift/time jumps and suspended processes invalidate dependent
motion, not reset elapsed timers. Never use wall-clock NTP/chrony alone
as proof of command age. Clock exchange timestamps are captured near
send/receipt, not assumed symmetric RTT/2. For AV use the existing bridge
monotonic mapping; translate observations with uncertainty into Pi/edge
time if cross-device fusion is needed. Drop unsynced data from time-critical
fusion instead of guessing.

## 2. Motion admission, lifecycle and exclusivity

[Sequence diagram](diagrams/motion-authorization.md). Hardware
arm and software authorization are separate. A session is admitted with:

1. Hardware physically OFF/disabled at startup, UART/USB handshake and
   verified zero outputs, local sensors and clocks healthy, current
   boot IDs known. MCU detects a **new physical ARM edge** with guard
   conditions met and no command, reports random/unique `arm_epoch`
   derived from MCU boot + monotonic arm counter (UUID chosen/encoded
   by the qualified design). Pi can only observe it. Latch may allow
   driver wake, not nonzero output. MCU must not arm if prerequisites
   fail; exact circuit qualification independent. Initial ARMED_IDLE
   admission timeout <=10 s H (safe disarm if no accepted goal); no
   indefinite unattended armed state.
2. Caregiver sees current robot/mcu boot + arm epoch and selects one
   allowed intent/primitive. Authentic caregiver gateway signs a
   canonical grant with those IDs, edge boot, authority session, goal
   UUID, bounded primitive parameters, nonce/grant UUID, issue steady
   time/mapping and expiry (initial admission window <=5 s; active goal
   expires at derived hard goal deadline). Signature/MAC verification,
   key provisioning/rotation, canonical bytes and replay tests required
   before motion over network; trusted caregiver service separated from
   inference. Grant cannot authorize another goal, epoch, or widened
   bounds. UI confirmation alone cannot ARM. Pi accepts only after local
   non-motion checks; if validity cannot be established, reject.
3. Pi `motion_authority` accepts a single goal (no automatic queue),
   registers context with MCU over wired session (MCU binds physical arm
   epoch, allowed duration/distance and authorization IDs); MCU acknowledges
   registration only when armed and fresh. V1 initial primitive bounds
   <=0.5 m, <=10 s, <=0.25 m/s subject to much lower qualified mode; for
   turn <=0.5 rad per step, <=0.5 rad/s initial and outer-sweep cap.
   These are maximum design proposals, not qualification or permission.
   Start at crawl with lower bounds. Reverse disabled in user V1.
4. Edge gateway sends independent live permit at 20 Hz while a verified
   grant remains active; host death or sleep stops it. Permit contains the
   context and expiry only (no velocity). Authenticate each live permit
   with a MAC covering canonical envelope/sequence/expiry, bound to the
   caregiver gateway session (or equivalent verified endpoint authentication);
   possessing a public goal ID or observing a signed grant cannot renew it.
   Receiver silence <=150 ms
   initial and origin TTL <=250 ms. Pi computes local proposal and
   transmits only a freshly validated gated command; no periodic retransmit
   of a last nonzero packet as a new authorized command. A remote
   velocity proposal mode is experiment-only and additionally requires
   matching live permit, max age and sequence. One source selected per
   goal; switching sources requires stop, new arm and grant. No inference
   result constitutes a permit.
5. The local gate checks mode, hardware status freshness, valid ranges in
   required swept sector, wheel feedback, goal bound/remaining time, full
   context, grant and permit expiry, numeric/range constraints and local
   stop. Reverse and non-planar components rejected. It bounds acceleration,
   speed and outer swept-edge speed (actual radius required). MCU
   independently checks the serial session, goal envelope, local sensors,
   local caps and lease. Safety veto is always valid; permissive data
   alone never sufficient.
6. On success, cancel, expiry, any fault, physical OFF, bumper, green stop
   during movement or lost health: zero/inhibit, invalidate software grant,
   disarm latch and retire goal. Hardware state must confirm stop/inhibit;
   never report physically stopped solely from issued zero. If stop cannot
   be confirmed report UNKNOWN/FAULT and require physical OFF/inspection.
   Terminal action result issued once, no retry/resume. Subsequent
   movement requires healthy new physical ARM edge and new caregiver grant.
   Clock recovery or ROS lifecycle activation does not count as rearm.

States (Pi mirrors local observation, not physical owner):
`DISARMED` → `ARMED_IDLE` → `EXECUTING` → `DISARMED` on normal finish;
any fault → `FAULT_LATCHED`; cancel/stop → inhibit and `DISARMED` or
`FAULT_LATCHED` depending on reason. `UNKNOWN` when MCU state missing
is non-permissive. Fault clearing requires local checks and a new physical
arm after reset, not a remote service. Initial no automatic arm after normal
completion either; proposal chosen for conservative V1.

## 3. QoS and topic directory

Profiles below use keep-last, explicit depth, volatile unless noted;
BE=best effort, R=reliable, TL=transient local. Deadline D and lifespan L
in ms are proposed requested/offered values for test (dash=default).
Liveliness=automatic initially; use tested lease/event diagnostics for
critical streams (candidate 150 ms motion permit, 3000 ms AV heartbeat).
Do not rely on middleware liveliness or deadline events for enforcement:
monotonic app timers and MCU checks are mandatory, even if a policy is
not implemented by selected RMW. Keep critical readers/writers compatible.
No latched/replayed commands, grants, button events or motor authorization.
Slow telemetry may be lost; critical fault is locally latched and repeated
in state. Use action standard status semantics only for UI, independently
track goal closure and physical state.

| Topic (relative) | Type | Writer → reader | Target rate / QoS | Meaning and validity |
|---|---|---|---|---|
| `safety/state` | SafetyState | esp_gateway → gate, authority, edge | 20 Hz + changes; BE1, D100/L150 | hardware snapshot, stale >100 ms initial inhibits; repeat full latch/fault bits |
| `safety/events` | SafetyEvent | esp_gateway/authority → edge recorder | on change, R16 | event audit; no safety dependency; repeated state canonical |
| `sensors/range_status` | RangeSet | esp_gateway → controller/fusion | 10–20 Hz aggregate, BE1 D100/L150 | each beam original age; per-beam age <= qualified revisit bound (initial 300 ms), not aggregate sample stamp |
| `sensors/range/<zone>` | sensor_msgs/Range | adapter → visualizer | each new valid beam up to ~4 Hz, BE1 | convenience view only; invalid/no echo explicitly via RangeSet; no +inf treated as clear |
| `drive/wheels` | WheelFeedback | esp_gateway → controller/diagnostics | 20 Hz, BE1 D100/L150 | counts, speed, age/validity |
| `odom` | nav_msgs/Odometry | esp_gateway adaptor → controller/fusion | 10–20 Hz, BE1 D100/L200 | wheel-only approximate |
| `tf` | tf2_msgs/TFMessage | state adapter → fusion | 10–20 Hz, compatible TF QoS | dynamic odom transform, no safety dependence |
| `tf_static` | tf2_msgs/TFMessage | static broadcaster → clients | on startup/calibration, R1 TL | geometry revision, only static late-join data |
| `input/button` | ButtonEvent | esp_gateway → interaction_manager via edge_gateway | edge, R8 L1000 | contextual press/stop event, dedup; MCU handles motion stop independently |
| `motion/permit` | MotionPermit | edge_gateway → authority | 20 Hz, BE1 D100/L250 | independently authorized heartbeat with TimedEnvelope; silence <=150 ms |
| `motion/remote_proposal` | MotionProposal | designated test controller → gate | 20 Hz, BE1 D100/L250 | disabled baseline; original creation required, experimental source only |
| `motion/status` | MotionStatus | authority → edge/UI | 10 Hz + changes, BE1 D200/L300 | state, goal/session, counters, last status; never permission |
| `motion/stop_request` | StopRequest | caregiver/interaction gateway → authority | immediate R4 L250 | supplemental inhibit, never remote arm; action cancel also supported |
| `head/<role>/state` | HeadState | edge_gateway (from head_bridge) → interaction, Pi charge | 1 Hz, BE1 D2000/L3000 | health/capabilities/battery/thermal/clock validity |
| `perception/<role>/faces` | FaceSet | edge_gateway → fusion | <=15 Hz, BE1 L500 | source capture time, empty/no face distinct from unavailable |
| `perception/<role>/observations` | ObservationSet | edge_gateway → fusion | <=5 Hz proposed, BE1 L500 | target/object hypotheses, provider-specific uncertainty |
| `perception/<role>/camera_info` | sensor_msgs/CameraInfo | calibration adapter → fusion | on profile change, R1 TL | only validated actual calibration; revision paired with observations |
| `perception/<role>/image/compressed` | sensor_msgs/CompressedImage | optional edge-only adapter → experiment recorder/fusion | off, 0.5–2 fps, BE1 L500 | explicit consent/synthetic only; separate edge experiment domain; not routed to Pi |
| `perception/scene` | SceneEvidence | fusion → task policy | <=5 Hz, BE1 L500 | time-bounded non-safety evidence, coverage/uncertainty |
| `interaction/state` | InteractionState | interaction_manager via edge_gateway → UI/recorder | on change + 1 Hz, BE1 L3000 | session/game status, no transcripts |
| `power/charge_state` | ChargeState | charge_supervisor → UI | 1 Hz + changes, BE1 L3000 | UNAVAILABLE until qualified hardware |
| `diagnostics` | diagnostic_msgs/DiagnosticArray | nodes → recorder/UI | 1 Hz, BE5 | short key/value metrics, no secrets/audio/text |
| `inference/metric` | InferenceMetric | edge_gateway → recorder | one/request, BE16 | placement/cold/warm/result code/stage durations, no payload |

Local-only proposals and motor output are **not routable ROS topics**:
`reactive_controller` invokes in-process `MotionProposalLocal` and
`velocity_gate` validates then sends `GatedCommand` over bounded private
Unix-domain socket (authenticated peer credentials + file permissions,
one writer, nonblocking latest-slot semantics; reject wrong context).
Never expose a standard raw `cmd_vel` to ESP gateway. For future Nav2
remap its Twist/TwistStamped to edge-only adapter, stamp at generation
and attach exact active action/session; stale queued input with no
trusted origin timestamp is rejected, not re-stamped. Validate expected
type on installed Nav2; no Nav2 in baseline. A read-only zero/nonzero
command audit can be emitted into simulation/diagnostics without becoming
an actuator channel.

### Message schemas (normative logical fields)

All timestamps/TTL/trace use SampleMeta or TimedEnvelope as stated. The bounded fields below define the logical system schema. The generated and exercised E1/E2 subset is identified by its pinned interface manifests and reports; the table does not imply that every listed system type is generated or deployed.

| Type | Fields and interpretation |
|---|---|
| SafetyState | SampleMeta, robot_boot UUID, mcu_boot UUID, arm_epoch UUID (zero if no arm), state enum UNKNOWN/DISARMED/ARMED_IDLE/EXECUTING/FAULT_LATCHED, stop_on bool, physical_armed bool, drive_enabled bool, bumper_closed_mask u8, bumper_valid_mask u8, driver_fault bool, watchdog_ok bool, local_fault_bits u32, last_cmd_seq u32, last_cmd_age_ms u16, pack_valid bool, pack_v f32, stopped_confirmed bool. MCU sampled time converted with uncertainty, stale status cannot enable. Four NC bits FL/FR/LR/RR pending physical assignment. |
| SafetyEvent | SampleMeta, MotionContext (zero absent IDs), source enum HARDWARE/MCU/PI/EDGE, reason enum below, fault_bits u32; no reliance on delivery. |
| RangeSet | SampleMeta, array of four RangeReading {zone enum FRONT_CENTER/FRONT_LEFT/FRONT_RIGHT/REAR (verify actual), valid enum UNKNOWN/VALID/NO_ECHO/OUT_OF_RANGE/FAULT/STALE, range_m f32 (0 placeholder if invalid), sampled_mcu_tick_us u64, receiver_age_upper_ms u16, min_m f32, max_m f32}; report each sample age, not fabricated free distances. |
| WheelFeedback | SampleMeta, left_ticks/right_ticks i64, left/right_speed_m_s f32, valid_mask u8, direction_known_mask u8, feedback_age_ms u16, no_progress bool, optional measured-current-valid flags and current A. Single-channel counts do not guarantee signed motion. |
| ButtonEvent | SampleMeta, event_id UUID (stable per edge), button enum GREEN/PHYSICAL_ARM_STATUS/OFF_STATUS (latter status-only), edge enum PRESS/RELEASE, context enum PARKED/MOVING/UNKNOWN, stop_requested bool. Debounce locally, one press one event; if moving or unknown treat as stop first, never replay as game selection after reconnect. |
| MotionPermit | TimedEnvelope, key_id bounded 32, auth_tag bounded byte array <=64 (standard MAC over canonical version + envelope); no velocity/resume flag; authenticated exact grant/session; scope exact goal only. |
| MotionProposal | TimedEnvelope, source enum REMOTE_TEST (local controller uses equivalent local schema), v_m_s f32, omega_rad_s f32, key_id bounded 32, auth_tag <=64 (separate designated controller credential covering envelope and motion fields); bound only after validation. |
| GatedCommand (local IPC) | MotionContext, gate_boot UUID, seq u64, created_pi_ns u64, deadline_pi_ns u64, v_m_s f32, omega_rad_s f32, goal_remaining_ms u32, remaining_distance_m f32, remaining_turn_rad f32, flags inhibit/zero; expiry is min of each original upstream authorization, current local evidence and goal bound. Only gate writer; zero/inhibit dominates. |
| MotionStatus | SampleMeta, MotionContext, state enum, active_primitive enum NONE/FORWARD_SEGMENT/TURN_IN_PLACE, elapsed_ms u32, traveled_m f32 plus valid, turned_rad f32 plus valid, last_permit_age_upper_ms u16, last_serial_ack_age_ms u16, stopped_confirmed bool, reason, counters (accepted/stale/order/invalid/expired/clock_fault/goal_rejected). |
| StopRequest | SampleMeta, request_id UUID, target_robot_boot UUID or zero for conservative stop-only, reason enum; authenticate gateway; dedup but never ignore first legitimate stop; never energizes. |
| HeadState | SampleMeta (receipt plus original clock status), role EYES/MOUTH, connection_id UUID, connected bool, capabilities bounded strings[<=24], battery_valid bool, fraction f32, battery_state UNKNOWN/UNPLUGGED/CHARGING/FULL, thermal UNKNOWN/NOMINAL/FAIR/SERIOUS/CRITICAL, fps f32, mic_open bool, video mode, clock_synced bool, clock_error_ms f32, app/proto versions bounded 32 chars. No device ID. |
| FaceSet | SampleMeta at capture, role, connection_id, camera_id enum UPPER/LOWER, calibration_rev bounded 48 chars, image_w/h u16, mirror bool (must be false for fusion), availability UNKNOWN/ACTIVE/DISABLED/FAILED, faces[<=10] {track_id u32 scoped to camera/connection, box x/y/w/h f32 normalized, yaw_deg f32+valid+signed flag, roll_deg f32+valid, confidence f32+valid}. Empty active list is observed no face; no new sample is unknown after TTL. |
| ObservationSet | SampleMeta, camera_id, input_frame_seq u64, connection_id, calibration_rev, provider_id bounded 48, model_digest bounded 64, observations[<=16] {class_id bounded enum configured vocabulary, box normalized, confidence f32+valid, bearing_rad f32+valid, range_m f32+valid, range_sigma_m f32+valid}; provenance, never authoritative clearance. |
| SceneEvidence | SampleMeta, input_refs[<=8] (camera ID, connection, seq), tracks[<=16] {ephemeral ID, target class, bearing and uncertainty, range optional, age_ms, confidence+valid}, coverage UNKNOWN/PARTIAL/ESTIMATED, calibration rev, fusion valid flag. No persistent face identity or unsupported depth. |
| InteractionState | SampleMeta, interaction_epoch UUID, phase IDLE/ACTIVITY/WAIT_CHOICE/FEEDBACK/HELP/DEGRADED/MOTION, activity_id allowlisted 32 chars, last_event UUID, available modalities bitmask, current cue ID bounded 32, error reason. No raw speech/text. |
| ChargeState | SampleMeta, channels[2] {role, mode UNAVAILABLE/OFF/CHARGING/FAULT, requested bool, output_feedback_valid bool, actual_on bool, current_valid bool, current_a f32, reason}, rail_valid bool, voltage_v f32; no charge control via inference. |
| InferenceMetric | SampleMeta, request/attempt UUIDs, task enum, provider/model/policy versions, placement PHONE/PI/EDGE/REMOTE/MOCK, status enum below, queue_ms, compute_ms, transfer_ms and total_ms f32 + validity flags, bytes in/out u32, deadline_missed, cold bool, data_class enum, selection_reason enum. No input/output content. |

Reason enum (extend via versioning): NONE, COMPLETE, CANCELLED,
PHYSICAL_OFF, BUMPER, DRIVER_FAULT, POWER_FAULT, WATCHDOG, GREEN_STOP,
STALE_PERMIT, LINK_LOSS, CLOCK_INVALID, SERIAL_LOSS, PROTOCOL_INVALID,
WRONG_CONTEXT, REPLAY, SENSOR_UNKNOWN, OBSTACLE, NO_PROGRESS, OVERSPEED,
GOAL_LIMIT, RESOURCE_PRESSURE, REQUIRED_PHONE_LOST, INFERENCE_UNAVAILABLE,
NOT_ARMED, UNAUTHORIZED, INTERNAL_ERROR, STATUS_UNKNOWN.
Any unknown reason on control is fault/INTERNAL_ERROR. Stop events
observation/reporting are not substitutes for independent stop circuitry.

## 4. Actions and services

`motion/execute_primitive` (`ExecutePrimitive.action`, server Pi authority,
client caregiver gateway): Goal = MotionContext plus `Grant` described
below, primitive enum FORWARD_SEGMENT/TURN_IN_PLACE, distance_m,
angle_rad, max_v_m_s, max_omega_rad_s, max_duration_ms, required_modalities
bitmask, calibrated footprint_revision string. Exactly one primitive,
unused dimensions zero, finite/in-range, no arbitrary route or unrestricted
goal. Consecutive goals need separate authorization. Reject busy, invalid
grant/context, wrong state, insufficient sensor/clock/physical validity,
unknown mode, or stale data; no queue. Feedback = MotionStatus, remaining
bounds and age (up to 10 Hz). Result = terminal enum SUCCEEDED/CANCELLED/
ABORTED plus reason, elapsed/traveled/turned with validity and
stopped_confirmed. A normal result requires confirmed safe termination;
otherwise ABORTED/STATUS_UNKNOWN. Cancel accepted only for matching goal,
immediate inhibit. ROS action goal status is not a hardware authorization.
Default action services R/volatile with bounded queues; feedback/status
QoS compatible with client; no replay of grants or re-execution on late
join. Retain sanitized terminal IDs in memory for current epoch; restart
invalidates epoch/boot. No direct Nav2 action or arbitrary `Twist` binding.

Grant logical fields: MotionContext, allowed primitive + exact bounds,
required_modalities, footprint/policy revision, caregiver_key_id (opaque,
bounded 32), issued_edge_steady_ns, admission_deadline_edge_ns, clock_map_id,
grant_nonce UUID, signature bytes (<=128). Initial admission <=5 s,
active deadline <= accepted max_duration measured monotonic and truncated
by permit. MAC/signature covers canonical versioned bytes of **all**
semantic fields including IDs and bounds. Initial approved local gateway
holds its credential, not model/phone. Select standard crypto library,
canonical encoding and key lifecycle during implementation; no custom crypto.
If no qualified authenticated grant transport, disallow network motion.

Other services (short, bounded, authenticated as appropriate):

| Relative name | Interface / owner | Request → response; constraints |
|---|---|---|
| `clock/pair` | PairSession.srv / edge_gateway (isolated reference) | profile/credential epoch, exact locally selected boots/session/map/challenge and Pi proof → accepted/edge proof; local OFF maintenance selects identities, no remote enrollment or ARM; see reference profile |
| `clock/exchange` | AuthenticatedClockExchange.srv / edge_gateway (isolated reference) | profile/epoch, exact paired boots/session/map, nonce/t0 and MAC → authenticated echoed binding, t1/t2 and MAC; Pi records t3 locally; 500 ms RPC cap, stale/replay rejection; legacy ClockExchange remains a type-only compatibility fixture and cannot install authority |
| `system/capabilities` | GetCapabilities.srv / authority (read-only) | schema version → boot IDs, role/caps, qualified mode/bounds, configuration revision; no arm or permission |
| `motion/query_state` | GetMotionState.srv / authority | goal_id or zero → current/terminal MotionStatus; stale reports non-permissive |
| `motion/request_stop` | RequestStop.srv / authority | request_id, reason → accepted, latched/inhibit_requested, current state; idempotent and supplemental, response not proof of stop |
| `interaction/select_activity` | SelectActivity.srv / edge gateway | interaction_epoch, allowlisted activity ID, event ID → accepted/reason; requires parked/non-motion context and dedup |
| `interaction/cancel` | CancelInteraction.srv / edge gateway | interaction_epoch, request ID → accepted/reason; closes mic, cancels playback, no motor arm |
| `power/set_charge_policy` | SetChargePolicy.srv / charge supervisor | parked-only request id, enable bool, low/high fraction (range constrained), channel preference → applied policy/reason; authenticated caregiver, no direct switch command; unavailable if hardware not qualified |
| `inference/get_capabilities` | GetInferenceCapabilities.srv / edge gateway | task enum → bounded list of health/location/schema/version, no credentials or private inputs |

No remote ARM, reset safety latch, set PWM, bypass sensor, relax qualified
limits, open mic without scoped local consent, or set provider via arbitrary
URL. Parameter updates influencing motion permitted only maintenance mode,
physical OFF and config review; new configuration revision and requalification.
Services use R volatile keep-last <=8, timeout and request UUID; callers must
not retry side-effecting motion. Inference requests and AV playback are native
RPC/session interfaces, not ROS services carrying large media.

## 5. Pi ↔ ESP32-S3 serial protocol boundary (design proposal)

Wired USB CDC/UART selected by actual board, not Wi-Fi/micro-ROS agent.
Baseline 115200 baud if UART (measure throughput and jitter; 8N1 ~11.5 kB/s
useful maximum before framing; USB CDC rate semantics differ). Use COBS + zero
delimiter, fixed binary little endian, max decoded frame 192 bytes (including
CRC), explicit length and version; CRC-32C over decoded header+payload,
typed fields, no dynamic allocation in control loop. Example envelope:
`version:u8, type:u8, payload_len:u16, session:u8[16], seq:u32, payload,
crc:u32`. Reject unknown version/type, CRC/length mismatch, oversized,
wrong session, wrap before handshake, duplicate/out-of-order and partial
frame timeout; malformed data does not refresh lease. The isolated [reference profile](turtle-duo-e1-profile.md) implements a
version-2 laboratory codec and virtual transport; deployed board firmware,
wiring/pinout and physical link qualification remain pending. CRC protects accidental
corruption, not authentication. Exclusive USB access/system permissions are
required; physical/OS trust boundary applies.

| Frame | Direction and timing | Payload / rules |
|---|---|---|
| HELLO / HELLO_ACK | both, startup only disarmed | exchange protocol version, pi/mcu boot UUIDs, random session nonce, configured qualified bounds revision, capability bits; verify mutually, zero; new session clears goal and latch |
| STATE | MCU→Pi 20 Hz + urgent change, latest only | MCU monotonic tick, arm counter/epoch, state/fault/NC/driver/stop bits, latest command seq/age, encoder counts/speeds/validity, pack voltage/valid and stop confirmation; no fabricated state |
| RANGES | MCU→Pi 10 Hz aggregate or per measurement | up to four range values, own sample tick/time delta, validity/status; no echo unknown; original acquisition time preserved |
| EVENT | MCU→Pi on edge | source tick, event counter, reason/button/context; state repeats latch; event cannot delay control |
| CHALLENGE | MCU→Pi <=50 ms interval, while eligible | single-use challenge counter and MCU monotonic creation/expiry <=150 ms; no more than one live challenge initially; bound age and expire locally |
| REGISTER_GOAL / ACK | Pi→MCU / MCU→Pi after arm, one per epoch | context IDs (goal/grant/arm; boot/session bound by handshake), primitive, speed/turn/distance/time limits, fresh challenge, remaining authorization and revision. If frame size exceeds limit define compact binary or separate non-permissive handshake, never truncate IDs; commit only atomic valid complete goal. |
| COMMAND | Pi→MCU 20 Hz maximum target + stop | matching context by registered session and goal UUID, strictly increasing command seq, unused current challenge ID, `remaining_lease_ms:u16` <=150, v/omega f32 or qualified fixed-point values, remaining goal bounds, flags. Age and deadline checks below. Each accepted command consumes challenge; no queued duplicate refresh. |
| INHIBIT | Pi→MCU immediate priority | request reason/seq, clears permit/latch even without registered goal; if unavailable MCU lease still expires. Never energizes. |
| ACK/FAULT | MCU→Pi per registration, fault urgent; state carries latest command ack | reference seq, accepted bool/reason, local deadline/remaining and mode. ACK means accepted, not vehicle stopped. |

Serial buffer arithmetic initial worst case: 20 COMMAND × 100 B + 20
STATE × 120 B + 10 RANGES × 100 B + 20 CHALLENGE × 40 B ≈6.2 kB/s
before events and framing; actual sizes/baud and contention must be measured.
Reserve at least 30% link capacity, prioritize safety and inhibit, discard
old telemetry instead of queue growth. Fixed lengths and rates tested;
if not sufficient reduce noncritical samples or qualify a higher link rate.

**Stale serial prevention with no assumed synchronized MCU clock:** Pi
records local time at receipt of MCU challenge, associates with a single
fresh GatedCommand and computes the remaining lifetime immediately before
sending (subtract conservative link/clock/processing uncertainties).
MCU accepts only matching current unconsumed challenge and sequence/session,
and computes its local deadline **no later than challenge issuance tick +
min(remaining_lease_ms, 150 ms)** and local goal deadline. This caps expiry
even if a command arrives late; if now >= deadline reject. Pi must not issue
a command with a challenge received before the trusted local clock mapping
or beyond measured local freshness bounds; remaining lifetime never
increases through serial queuing. Pi serial gateway checks the local
command's original deadline before write and applies a conservative serial
delay bound; MCU freshness/lease and hardware watchdog still independent.
Do not reset lease from state/telemetry, ACK, repeated/challenged old command
or connection receipt. No new challenge may extend an expired goal;
registration consumes one challenge, MCU requires a new one for commands.
On expiry inhibit, clear latch, retire goal and require new physical arm;
do not re-handshake into motion. MCU checks every loop and bounds speed,
time, distance, current/feedback/coverage; challenge protocol and external
watchdog (qualified edges emitted only after valid safety iteration) require
fault-injection proof. No numeric hard-real-time performance claimed.

## 6. iPhone/head bridge and native edge boundary

Reuse [head protocol v1](head-protocol.md) exactly for existing app/server
and Python bridge/client: Bonjour `_robohead._tcp`, path `/head`,
one client per role, `hello/hello.ack`, `clock.ping/pong/set`,
heartbeat 1 Hz and 3 s timeout, sequenced JSON and 17-byte binary header.
Existing v1 max 64 KiB text, 256 KiB binary, PCM mono 16 kHz/20 ms mic,
TTS supported 16/22.05/24/48 kHz, snapshot JPEG kind 0x03 described by the protocol but
current HeadApp refuses snapshot and WebRTC on both roles (3005);
only eyes metadata capture implemented. Vision detector also not implemented. No direct ROS on phones.
Map:
- heartbeat + hello → HeadState; roles and capabilities negotiated each session;
  connection epoch assigned by bridge; no UDID/network identifiers.
- faces → FaceSet, capture time not receipt, explicit calibration profile;
  ISP unsigned yaw magnitude and null confidence respected.
- `expression.set`, `gaze.set`, `blink`, `sound.play`, `tts.begin/end/cancel`,
  `mouth.track`, `tts.playout` map interaction manager cues to existing
  bridge client. Use actual playout timing/error and conservative neutral
  fallback. No arbitrary sound ID or servo action.
- `mic.open/close/closed` with bounded session, explicit parked interaction
  request and relevant local permission; no implicit cloud capture.
  mic_open is the streaming session flag, not proof the physical input
  hardware is off; current voice-processing engine can keep it active
  through playback while sending no frames outside the session.
- `video.config` off+faces true for metadata mode only if consented;
  off disables capture, snapshots/streaming explicit and rate bounded;
  lower phone currently returns capability error (3005) for camera requests.

New work (not implemented v1 capabilities): dual-camera capture, optional
snapshot/media support, fully local gaze loop, inference worker,
calibrated frame IDs, local game, authenticated WSS. Add optional
`camera.calibration`, `inference.capabilities`, `inference.request`,
`inference.cancel`, `inference.result` only after negotiated extension
capabilities or v2 for breaking security/wire changes; no old client assuming
them. Bounded unary metadata response with request/attempt UUID and frame
reference. If unavailable, provider not registered. Use same shape as
native inference API. Do not send images as JSON/base64 on control channel.
No media retained; limit inbox and use latest frame callback; synthetic
stream separate if head WS TCP head-of-line blocks control/AV feedback.

Native Mac ↔ VM gateway: authenticated local API (logical HTTP/JSON or
equivalent Unix/VM-only connection; TLS/auth appropriate to routing). No
generic publish, arbitrary RPC, or shell. Endpoints `GET /v1/health`,
`GET /v1/robot/state` (read-only mirror), `POST /v1/events/button`
(Pi event relay dedup), `POST /v1/head/state`,
`POST /v1/perception/observations`, `POST /v1/interaction/state`,
`POST /v1/inference/metrics`, `POST /v1/intent/suggest` (only allowlisted
bounded semantic intent, no grant), `POST /v1/caregiver/confirm`
(authenticated trusted UI only; exact grant fields and human confirmation,
cannot call from model), `POST /v1/caregiver/stop` (inhibit). Direction
depends on data owner: native publishes head/perception/interaction/metrics
to VM; VM relays button/status to native; caregiver confirm handled by
privileged gateway and checked independently on Pi. Request IDs, bounded
JSON <=64 KiB, return typed status with accepted/reason, deadlines and
idempotency; HTTP 400 invalid, 401/403 unauthorized, 409 wrong epoch/busy,
413 too large, 429 bounded queue full, 503 unavailable. Never block local
control on an HTTP request.

## 7. Inference provider abstraction (independent of ROS transport)

Logical API over authenticated local HTTP or worker IPC (remote only outbound
HTTPS, consent and allowlist, no reverse connection). `GET /v1/capabilities`
returns worker_id opaque, placement, task/schema versions, deployed model
digests, input modes/size/shape, max concurrent/queue, available modality,
supported locale, health/thermal/memory, estimate and clock basis, data
locality and actual cost class; broker tracks last health and expiry (initial
1 Hz or process supervisor, stale >3 s). Worker cannot self-assert privacy
permission or paid budget.

`POST /v1/infer` request:
`schema_major, schema_minor, request_id, attempt_id, trace_id,
interaction_epoch, task, input_kind, input_ref/input_payload, source_capture_id,
source_capture_age_upper_ms, deadline_budget_ms, priority, locale,
output_schema, allowed_model_digest, data_class, policy_revision`.
Bound request bytes, inputs by task; default JSON metadata <=64 KiB,
snapshot JPEG <=256 KiB; mic PCM default 15 s <=480 kB (hard 30 s 960 kB)
as bounded streaming/chunked bytes, not base64 JSON. Reject unknown schema,
role, mismatched digest, expired input, oversized or nonallowed data.
Each attempt's local timer uses remaining budget minus transfer/uncertainty;
broker maintains absolute requester steady deadline, authoritative late-drop.
Optional `DELETE /v1/infer/<attempt_id>` cancel; idempotent,
worker cancellation best effort. One live request per interactive modality,
max 1–2 pending offline batch experiments; latest-frame replacement;
no unbounded token/media queues. Apply output size/topic constraints.

Response: request/attempt/trace/epoch, schema/task, provider/model digest,
input_ref, typed status OK/UNAVAILABLE/TIMEOUT/CANCELLED/INVALID/
OVERLOADED/POLICY_DENIED/LOW_CONFIDENCE, quality/confidence/validity with
defined task metrics, result variant, queue/compute/transfer/timing metadata.
Task variants:
- FACE/OBJECT: bounded boxes/classes, uncertainty/provenance, no identities.
- STT: text <=2048 UTF-8 bytes, locale and optional confidence; not logged.
- TTS: mono agreed PCM stream, sample rate/cue ID, end/cancel; max 15 s
  initial; playout measured separately.
- DIALOGUE: bounded Spanish text <=2048 bytes, no tool execution.
- INTENT: allowlisted enum SAY/CUE/REQUEST_HELP/PROPOSE_FORWARD/
  PROPOSE_TURN/NONE + bounded parameters; NO direct execution or grant.
- TEST_POLICY: bounded planar proposal strictly shadow/simulation until
  qualified and explicitly enabled by new motion source/goal protocol.
Only validated latest response advances interaction; require same
interaction_epoch, request and current attempt, model/schema, input age,
deadline and semantic validation. No duplicate/late side effects.
Privacy classes SYNTHETIC, PUBLIC_TEST, LOCAL_METADATA, LOCAL_SENSITIVE:
only first two eligible for remote by default; local metadata might still
be personal and does not imply consent to upload. No paid budget; no fallback
to cloud without explicit approval. Broker returns unavailable when no
admissible provider. Revocable permission checked at dispatch and result
consumption, discard on revocation. Metrics carry counts/timings only.

## 8. Contract acceptance checklist (before real motion)

**Gate allocation (27 Dec 2026):** the [roadmap](../platform/turtle-duo-roadmap.md#acceptance-dimensions-ad-owner-approved-gate-amendment-27-dec-2026)
is canonical. E1/A closes only on the documented reference semantics and
targeted positive/negative evidence, including the IR-S1–S4 checklist in
Phase 2. R12 follow-up (27 Dec 2026): I selected the exclusively wrapped
profile-1 grant/permit form (kinds 3/4) used under the checked pair; see the
[reference profile](turtle-duo-e1-profile.md#canonical-bytes-and-version-negotiation).
No legacy MAC fallback or IDL/schema change. Native semantic corrections and
post-change Linux/Jazzy integration have scoped evidence. The explicitly approved
[clock-a2 criterion](turtle-duo-e1-profile.md#clock-fault-acceptance-clock-a2--owner-approved-27-dec-2026)
permits either causal protection order: original-clock-bound preventive lease
expiry, or detected abrupt clock trust loss during a still-valid lease with
actual inhibit application. Both require real fault effect, inhibition, actual
failure detection, retirement, invalid-authority rejection and no automatic
resume after recovery. No safety limit/margin changes. New directed 6/6 PASS
complete **A acceptance for the isolated reference profile**, independently of
B/C/D. Historical 35/39, ordering FAILs and the full 251/260 remain unchanged.
See the [A decision](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance).
Preserve every original upstream deadline
through dispatch, explicitly support/reject safety-relevant fields and retire
goals locally even if inhibit transmission fails. The reference profile and
[A results](turtle-duo-phase2-results.md#27-december-2026--dimension-a-semantic-and-functional-closure-attempt)
record the supported synthetic implementation and outstanding evidence.

E2/B and deployment integration must qualify actual Pi/edge workload,
clock/transport gaps, credential lifecycle and service/device/middleware ACLs,
trusted caregiver/maintenance and recovery; isolated preparation may overlap
A, but accepted motion-capable integration requires A. E9/C qualifies actual
ESP lease and independent hardware watchdog/electrical disable within the
unchanged applicable 150 ms limits; physical integration D remains a separate
mode-specific release. All process-matrix evidence and criteria remain intact,
including failed controls and late virtual cutoffs; neither Colima success nor
a deterministic deadline proves an independent physical cutoff. No actual
physical motion or production authority is released by this amendment.

- Generate/compile IDL in pinned Jazzy environments, matching type hashes;
  conformance corpus for custom structs, NaNs, bounds, version, integer
  wrap, wrong ID, malformed binary and request limits. Exercise offered/
  requested ROS QoS, action cancellation/results and discovery.
- Validate strict authorization state machine with fake MCU, physical state
  edge simulation and replay: no spontaneous motion at boot, no actuator
  topic, untrusted peer can't create permit/grant or subscribe privileged
  IPC, duplicate goals/cancel and stale frames cannot restart; reset
  across every component order, held ARM through fault no rearm.
- Measure effective clocks, offset/drift/asymmetry, ROS gaps, serial
  backpressure/challenge latency, MCU local lease and external heartbeat
  independently; test bad frames, delayed valid packets, suspended host.
- Qualify actual control hardware and human-independent dummy braking and
  sensor coverage before floor use; prove local OFF even during overloaded
  inference, rail failure and disconnected Wi-Fi. Test green stop local
  while disconnected, no replay into parked activity.
- Head v1 compatibility corpus, two phones actual permissions/profile,
  safe-state capture off, clock error, thermal/charge telemetry null,
  role capabilities, no media/log persistence, explicit auth and isolated
  transport. No lower camera assumed.
- Validate bounded native broker requests, permission revocation,
  deadline/cancel/fallback and unavailable providers. Metrics reconcile
  failures, no execution of model-generated code or motor messages.
- Record evidence in [experiment plan](turtle-duo-inference-experiments.md).
  The unimplemented system interfaces remain proposed. The accepted E1 reference subset and the partial disconnected E2 implementation have only the scope and evidence recorded above; neither implies full-system or physical qualification.
