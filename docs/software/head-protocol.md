# Head protocol v1: app ↔ bridge

> **Current — 24 Dec 2026.** Existing head protocol reference for the implemented components. Physical phone roles, power and transport deployment need revalidation; neither face nor transport has authority to rearm the drive. See [the Turtle Duo boundary contracts](turtle-duo-ros2-contracts.md#6-iphonehead-bridge-and-native-edge-boundary).

## TL;DR

Head protocol v1 defines typed audiovisual messages, binary frames, clock/session behavior, errors and privacy invariants; phone roles and mounted deployment still need validation.

Normative specification of the existing v1 audiovisual link between each iPhone app and `head_bridge`. The current Turtle Duo design keeps the bridge native on the local edge host, with a restricted ROS/native gateway; it does not migrate the AV bridge onto the Pi by default. The wire format below is unchanged. The machine-readable and component contracts distinguish protocol fields from capabilities actually implemented. The machine-readable version of the JSON messages is [`head-protocol.schema.json`](head-protocol.schema.json); if this document and the schema disagree, fix both in the same change.

**Status reviewed 30 December 2026:** v1 has implemented Swift app-side components and a Python bridge/simulator, tested against the shared [conformance corpus](../../apps/head/conformance/README.md). [HeadApp](../../apps/head/HeadApp/README.md) records actual role support and dated phone-bench checks; mounted AV performance, authenticated pairing, dual-camera/media extensions and production integration remain unqualified. E1/A acceptance is a separate motion-contract lab result, not head or physical acceptance. The protocol originated on 12 December 2026; follow [Versioning](#versioning) for changes.

The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are used as in RFC 2119.

## 1. Roles and transport

| Item | Value |
| --- | --- |
| Server | The **app** on each iPhone. It listens on TCP and accepts WebSocket (RFC 6455) connections on path `/head` |
| Client | `head_bridge`. One bridge connects to each phone |
| Discovery | Bonjour service type `_robohead._tcp`, TXT keys `role` (`eyes` or `mouth`), `proto` (supported major versions, comma-separated, e.g. `1`), `app` (app version). The port is whatever the app advertises; no fixed port in code |
| Links | Current Turtle Duo baseline: local Wi-Fi directly between phones and the native edge bridge. A USB tunnel was a historical option, not a released V1 integration; permanently attached Lightning charge leads do not imply USB data transport |
| Concurrency | One bridge per phone. A second connection while one is active MUST be closed with code `4001` (busy) |
| Security | Existing v1 is plaintext `ws://` without authenticated pairing. Restrict it to the explicitly authorized isolated bench and synthetic/non-sensitive use. No authority credentials belong here; AV/metadata can still be sensitive. Authenticated encrypted pairing for broader deployment remains a separate unimplemented gate under the current system contracts |
| Frames | **Text** frames carry one JSON message (UTF-8). **Binary** frames carry audio or image data ([section 5](#5-binary-frames)) |
| Size limits | Text frame ≤ 64 KiB; binary frame ≤ 256 KiB. Larger frames MUST be rejected with error `1005` |

## 2. Conventions

| Quantity | Unit and convention |
| --- | --- |
| Common clock | Milliseconds of the **bridge's monotonic clock** (integer). All `t` and `at` fields use it |
| Phone clock | Microseconds of the phone's monotonic clock (`mach_continuous_time` converted to µs), used only inside `clock.pong` |
| Binary timestamps | Microseconds of the common clock (`t_us`, unsigned 64-bit) |
| Durations | Milliseconds (integer), field names end in `_ms` |
| Angles | Degrees (number), field names end in `_deg` |
| Head frame | `head_link`, ROS REP 103: x forward, y left, z up. **Yaw** positive to the left, **pitch** positive up |
| Image coordinates | Normalized 0–1, origin at the top-left of the image **as captured in landscape, upright for the robot** (the phone is mounted sideways; the app sets the capture orientation so that up is +Z), x to the right, y down, not mirrored |
| Levels | Battery and gain as 0–1 |
| Identifiers | `seq`, `session` and `utterance` are unsigned 32-bit integers. `seq` starts at 1 on each connection, increases by 1 per message sent by that side, and wraps to 1 after 4294967295 |
| Unknown fields | Receivers MUST ignore unknown fields (forward compatibility) |

## 3. Envelope

Every text message is a JSON object with these fields:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `v` | integer | yes | Protocol major version. `1` in this document |
| `type` | string | yes | Message type ([section 4](#4-messages)) |
| `seq` | integer 1–4294967295 | yes | Sender's sequence number |
| `t` | integer ≥ 0 or `null` | yes | Send time in common-clock ms. The app sends `null` until its first clock sync |
| `re` | integer | no | `seq` of the message being answered (in `ack`, `error`, `clock.pong`, `log.dump`) |
| `body` | object | yes | Type-specific content; `{}` when empty |

Example:

```json
{ "v": 1, "type": "expression.set", "seq": 42, "t": 1234567890,
  "body": { "name": "happy", "at": 1234567950, "transition_ms": 200 } }
```

## 4. Messages

### 4.1 Session

| Type | Direction | Body | Reply |
| --- | --- | --- | --- |
| `hello` | app → bridge | `role` (`eyes` \| `mouth`), `proto` (array of supported majors), `app_version` (string), `ios_version` (string), `model` (string, marketing name such as `iPhone 7`; no identifiers), `capabilities` (array, see below), `profile_expires` (ISO 8601 date or `null`) | `hello.ack` |
| `hello.ack` | bridge → app | `proto` (chosen major), `role` (confirmed role), `mic_max_ms` (1000–30000, default 15000), `heartbeat_ms` (500–5000, default 1000), `link_timeout_ms` (1000–10000, default 3000) | — |
| `heartbeat` | app → bridge | `battery_level` (0–1 or `null`), `battery_state` (`unknown` \| `unplugged` \| `charging` \| `full`), `thermal` (`nominal` \| `fair` \| `serious` \| `critical`), `fps` (number ≥ 0; capture rate, 0 if camera off), `mic_open` (boolean), `clock_synced` (boolean), `video` (`off` \| `snapshot` \| `webrtc`) | — |
| `safe_state` | bridge → app | `reason` (string ≤ 128) | `ack` |
| `ack` | app → bridge | `ok` (boolean), `code` (integer, only if `ok` is false) | — |
| `error` | both | `code` (integer, [section 7](#7-error-codes)), `message` (string ≤ 256) | — |

Capability vocabulary (strings, not a list of implemented features): `camera.front`, `faces.isp`, `faces.vision`, `mic`, `speaker`, `video.snapshot`, `video.webrtc`, `display.eyes`, `display.mouth`. Current HeadApp implements eyes-role ISP metadata; `faces.vision`, snapshots and WebRTC are not implemented, and mouth camera/audio requests are refused (3005). A described binary/image field does not establish a working capture path. The iPhone 7 (upper, role `eyes`) advertises `display.eyes` plus its camera, microphone and speaker. The iPhone 6s (lower, role `mouth`) advertises only `display.mouth` while its camera, microphone and speaker are disabled by design.

### 4.2 Clock

| Type | Direction | Body |
| --- | --- | --- |
| `clock.ping` | bridge → app | `t0` (common-clock ms, integer) |
| `clock.pong` | app → bridge | `t0` (copied), `t1_us` (phone clock at reception), `t2_us` (phone clock at sending); `re` = ping `seq` |
| `clock.set` | bridge → app | `offset_us` (integer: common clock µs = phone clock µs + offset), `rtt_ms` (number), `error_ms` (number, estimated uncertainty) |

The bridge records `t3` on reception of `clock.pong` and estimates offset and round-trip time NTP-style. It sends 5 pings 200 ms apart after `hello.ack`, then one every 10 s, and sends `clock.set` with the estimate of the ping with the lowest round-trip time. The app MUST NOT execute timed commands (`at` in the future) before its first `clock.set`; until then it executes them on reception.

### 4.3 Face: eyes and mouth (robot → app)

| Type | Body | Notes |
| --- | --- | --- |
| `expression.set` | `name` (`happy` \| `sad` \| `surprise` \| `sleepy` \| `wink` \| `listening` \| `angry` \| `neutral`), `at` (ms, optional), `transition_ms` (0–1000, default 150) | Names from [`multi-screen-head.md`](../design/historical/multi-screen-head.md#expressions) plus `neutral`. Sent to both phones: the `eyes` phone draws the eyes and the `mouth` phone draws the mouth |
| `gaze.set` | `yaw_deg` (−45 to 45), `pitch_deg` (−30 to 30), `converge_m` (0.2–5, optional), `at` (optional), `transition_ms` (0–1000, default 80) | Target in `head_link` for rendered pupil position only. The `eyes` phone renders it and the `mouth` phone ignores it. Turtle Duo has fixed phones: no pan/tilt actuator or implicit base turn follows a gaze command. A separate bounded motion task would require physical ARM, a fresh authenticated caregiver grant, live edge permit and all local gates; this protocol cannot issue them. |
| `blink` | `at` (optional), `duration_ms` (80–400, default 150) | The `mouth` phone ignores it |
| `mouth.track` | `utterance` (u32), `start_at` (common-clock ms), `step_ms` (10–100, default 40), `levels` (array of 1–600 numbers, 0–1) | Mouth opening while the voice plays: `levels[i]` applies from `start_at + i·step_ms`. Only the `mouth` phone uses it; the `eyes` phone ignores it. Longer utterances are sent as several messages, each with its own `start_at` |

`at` absent means "as soon as possible". A command whose `at` is more than 1000 ms in the past MUST be dropped silently; more than 10 s in the future MUST be rejected with error `1004`.

### 4.4 Audio

| Type | Direction | Body | Reply |
| --- | --- | --- | --- |
| `mic.open` | bridge → app | `session` (u32), `max_ms` (1000–30000; capped by `mic_max_ms`) | `ack` |
| `mic.close` | bridge → app | `session` | `ack` |
| `mic.closed` | app → bridge | `session`, `reason` (`requested` \| `timeout` \| `interrupted` \| `safe_state` \| `link_lost`) | — |
| `sound.play` | bridge → app | `id` (string, `^[a-z0-9_]{1,32}$`, preloaded in the app), `gain` (0–1, default 1), `at` (optional) | — (error `2003` if unknown) |
| `tts.begin` | bridge → app | `utterance` (u32), `sample_rate` (16000 \| 22050 \| 24000 \| 48000), `channels` (1), `format` (`s16le`) | — |
| `tts.end` | bridge → app | `utterance` | — |
| `tts.cancel` | bridge → app | `utterance` | `ack` |
| `tts.playout` | app → bridge | `utterance`, `started_at` (common-clock ms), `ended_at` (ms or `null` while playing), `underruns` (integer ≥ 0), `cancelled` (boolean) | — |

Rules:

- At most **one** microphone session and **one** utterance are active at a time. `mic.open` while a session is open MUST be answered `ack` with `ok: false`, code `2001`.
- The app MUST close the microphone by itself when `max_ms` elapses (`mic.closed` with `timeout`), on `safe_state`, and when the link times out.
- The app sends `tts.playout` once when playback starts (`ended_at: null`) and once when it ends or is cancelled.

### 4.5 Perception and video

| Type | Direction | Body |
| --- | --- | --- |
| `faces` | app → bridge | `t_capture` (common-clock ms), `frame` (`w`, `h` in pixels), `faces` (array, ≤ 10, each: `track_id` (integer ≥ 0), `box` (`x`, `y`, `w`, `h`, 0–1), `yaw_deg` (−90 to 90 or `null`), `roll_deg` (−180 to 180 or `null`), `confidence` (0–1 or `null`)) |
| `video.config` | bridge → app | `mode` (`off` \| `snapshot` \| `webrtc`), `snapshot_fps` (0.5–2, default 1), `jpeg_quality` (0.3–0.9, default 0.6), `whip_url` (string, only with `webrtc`), `faces` (boolean, optional, default `false`; added 14 December 2026) |

Angles of a face: `yaw_deg` is positive when the person turns the head to their own left; `roll_deg` is positive when the person tilts the head toward their own right shoulder (REP 103 applied to the head: x forward, y left, z up). **Detector `faces.isp` (iPhone 7).** `roll_deg` has a sign, in coarse steps (30° seen). `yaw_deg` is only a **magnitude**: 0, 45 and 90 seen, always positive, whichever way the head turns. So with `faces.isp` a consumer can tell that the person is facing the camera (`yaw_deg` 0) or is turned away from it (45 or more), but **not to which side**; the sign rule above does not apply to `yaw_deg` from this detector. A detector that gives a signed yaw (`faces.vision`) follows the rule above. Treat both angles as hints (added 15 December 2026, clarification, no version change).

`faces` is sent at most at the capture rate (≤ 15 Hz) and only when the list changes or every 500 ms while faces are present. An empty list is sent once when the last face disappears. `video.config` is answered with `ack`.

**Camera for faces only (added 14 December 2026).** The field `faces` of `video.config` turns the camera on for face detection without sending any image:

| `mode` | `faces` | Effect |
| --- | --- | --- |
| `off` | `true` | Camera on, `faces` messages sent. No image leaves the phone. `heartbeat.video` stays `off`; `heartbeat.fps` is the real capture rate |
| `off` | `false` or absent | Camera stopped, face detection off |
| `snapshot` or `webrtc` | any | The camera is on for the images, and `faces` says whether `faces` messages are also sent |

The `ack` of `video.config` carries the result: `ok: true` once the camera is running (or stopped), and `ok: false` with code `3002` if the camera permission is denied or restricted, `3001` if the camera is unavailable or stopped before it started, and `3005` if the phone has no camera capability (the `mouth` phone, by design) or does not implement the mode. The first activation on a phone can show the system permission prompt; the `ack` is sent after the person answers, so the bridge SHOULD wait up to 30 s for it. A failure while the camera runs (interruption, runtime error) is reported with an unsolicited `error` message (`3001`), the camera stops and `heartbeat.fps` falls to 0.

### 4.6 Logs

| Type | Direction | Body |
| --- | --- | --- |
| `log` | app → bridge | `level` (`debug` \| `info` \| `warn` \| `error`), `subsystem` (string ≤ 32), `message` (string ≤ 1024) |
| `log.request` | bridge → app | `max_lines` (1–1000, default 200), `min_level` (default `info`) |
| `log.dump` | app → bridge | `lines` (array of `log` bodies with an added `t`), `dropped` (integer ≥ 0); `re` = request `seq` |

The app keeps a ring buffer of the last 1000 log lines in memory, not on disk. Logs MUST NOT contain audio, images, transcripts or device identifiers.

## 5. Binary frames

Little-endian, fixed 17-byte header followed by the payload:

| Offset | Size | Field | Meaning |
| --- | --- | --- | --- |
| 0 | 1 | `kind` | `0x01` microphone PCM (app → bridge), `0x02` TTS PCM (bridge → app), `0x03` JPEG snapshot (app → bridge) |
| 1 | 4 | `stream` | `session` for `0x01`, `utterance` for `0x02`, `0` for `0x03` |
| 5 | 4 | `seq` | Per-stream counter, starting at 0 |
| 9 | 8 | `t_us` | Common-clock µs of the first sample (audio) or of capture (image) |
| 17 | n | payload | See below |

| Kind | Payload |
| --- | --- |
| `0x01` | PCM s16le, 16 000 Hz, mono, **20 ms per frame** (640 bytes) |
| `0x02` | PCM s16le at the `sample_rate` of `tts.begin`, mono, 20–200 ms per frame |
| `0x03` | One JPEG image, landscape and upright for the robot, not mirrored |

Frames of kind `0x01` are only valid between `mic.open` and `mic.closed`; frames of kind `0x02` only between `tts.begin` and `tts.end` of the same `utterance`. Frames outside those windows MUST be discarded (and MAY be reported with error `2004`).

## 6. Sequences and timeouts

**Connection:**

1. Bridge connects to `/head`.
2. App sends `hello`.
3. Bridge sends `hello.ack` (or closes with `4003` if no common major version).
4. Bridge sends 5 `clock.ping`; app answers each with `clock.pong`; bridge sends `clock.set`.
5. Normal operation. The app starts sending `heartbeat` every `heartbeat_ms`.

**Liveness:**

| Side | Condition | Action |
| --- | --- | --- |
| App | No message from the bridge for `link_timeout_ms` | Enter safe state **locally**: microphone closed, camera stopped, expression `sleepy`. Keep accepting connections. Local sounds keep working |
| Bridge | No `heartbeat` for `link_timeout_ms` | Mark the head as degraded, close with `4002`, reconnect with backoff 0.5, 1, 2, 5 s (then every 5 s) |
| Bridge | Nothing to send for 1 s | Send `clock.ping` (it doubles as keepalive) |

**Safe state** (`safe_state` command or link timeout): microphone closed, active utterance cancelled, video `off`, camera stopped and face detection off, expression `neutral` (`sleepy` on timeout). It ends with the next valid command.

## 7. Error codes

| Range | Code | Meaning |
| --- | --- | --- |
| Protocol | `1001` | Unsupported protocol version |
| | `1002` | Malformed JSON or envelope |
| | `1003` | Unknown message type (the connection stays open) |
| | `1004` | Field missing, of the wrong type or out of range |
| | `1005` | Frame too large |
| State | `2001` | Microphone already open |
| | `2002` | No such microphone session or utterance |
| | `2003` | Unknown sound `id` |
| | `2004` | Binary frame outside its window |
| Device | `3001` | Camera unavailable |
| | `3002` | Permission denied (camera, microphone or local network) |
| | `3003` | Refused because of thermal state |
| | `3004` | Audio session interrupted (for example by a system sound) |
| | `3005` | Capability not present on this device |
| WebSocket close | `4000` | Normal handover (bridge restarting) |
| | `4001` | Busy: another bridge is connected |
| | `4002` | Heartbeat timeout |
| | `4003` | No common protocol version |

## 8. Safety and privacy invariants

These hold for every implementation and every version:

1. The app **never** sends motion requests. Turning the body to follow a face is decided by the agent and validated by the controller, from `faces`.
2. Microphone closed at start-up, and closed by the app itself on timeout, `safe_state` and link loss.
3. Video `off` at start-up, and the camera off too. Snapshots, WebRTC and face detection only after an explicit `video.config`. With face detection alone only metadata leaves the phone: never an image, and the app does not retain any frame.
4. Nothing is written to disk on the phone or the bridge: no audio, images, transcripts or logs with personal data.
5. No device identifiers (UDID, serial number, IMEI) in any message. Devices are identified by `role`.

## Versioning

- `v` is the **major** version. Adding optional fields, new message types or new enum values that receivers can ignore does **not** change it; document them here with the date.
- Removing or renaming a field, changing a unit or a range, or changing the meaning of a message is a **breaking change**: increase `v`, list both versions in the app's Bonjour `proto` and in `hello.proto` during the transition, and let the bridge choose.
- The schema file carries the same major version in its `$id`.

## Change log

| Date | Change |
| --- | --- |
| 2026-12-12 | Draft 1 |
| 2026-12-14 | `video.config`: optional field `faces` (camera for face detection only, no image). Reply codes of `video.config` and the safe state now mention the camera. No change of major version (optional field) |

## Historical deployment and gaze assumptions — retained context

The following original descriptions belong to the earlier head/custom-base design and are superseded by the current deployment and motion boundary above. They do not change the v1 message encoding:

> Normative specification of the link between the iPhone head app and `head_bridge` (Mac now, onboard SBC later). It makes the message list of [`iphone-head-sensors.md`](../design/historical/iphone-head-sensors.md#9-app-robot-interface-and-phased-plan) precise: units, ranges, sequences, errors and versioning.

> **Status:** draft 1. Implementations in progress: [`HeadCore`](../../apps/head/HeadCore/README.md) (Swift, app side), [`head_bridge`](../../apps/head-bridge/README.md) (Python, bridge side and phone simulator), both tested against the shared [conformance corpus](../../apps/head/conformance/README.md), which also lists the points this draft leaves open. **Date:** 12 December 2026. Changes before the first implementation are free; after it, follow [Versioning](#versioning).

> Target in `head_link`. The `eyes` phone computes the position of each pupil from it. The `mouth` phone ignores it. In the first version the head has no pan (`v1-scope.md` (23 Dec scope, pending publication)), so any yaw beyond what the pupils can show needs a base turn proposed to the controller; if a pan servo is added later, yaw within ±45° is covered by it and larger angles need a base turn. See [`multi-screen-head.md`](../design/historical/multi-screen-head.md#pan-horizontal-turn)
