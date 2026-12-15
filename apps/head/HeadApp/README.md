# HeadApp

The iPhone app of the head: it draws its half of the face ([`HeadFace`](../HeadFace)) and obeys `head_bridge` over the network ([`HeadTransport`](../HeadTransport)). Protocol: [`head-protocol.md`](../../../docs/software/head-protocol.md). Build rules (iOS 15.6, Xcode 26.3 on the iMac): see `docs/software/dev-environment.local.md`.

## What the bridge can do today

| Message | Eyes phone | Mouth phone |
| --- | --- | --- |
| `expression.set` | draws the eyes | draws the mouth |
| `gaze.set`, `blink` | applied | ignored |
| `mouth.track` | ignored | applied |
| `safe_state`, link timeout, link lost | `neutral` after the command, `sleepy` after a timeout or a closed link; the mouth track stops | same |
| `mic.open`, `tts.begin`, `sound.play`, `video.config` (not `off`) | refused (`3005` / `2003`), as the capability does not exist yet | same |
| `log.request` | `log.dump` from the ring buffer (1000 lines) | same |

`hello` carries the role, the marketing name (`iPhone 7`, `iPhone 6s`), the iOS version, only the capabilities that work (`display.eyes` or `display.mouth`) and `profile_expires`, the `YYYY-MM-DD` (UTC) of the embedded provisioning profile (`null` in the simulator and in App Store builds). The heartbeat reports battery and thermal state; `fps` is the real capture rate (0 while the camera is off), `mic_open` false and `video` off.

**Log.** `AppLog` writes every line to `LogRing` (HeadCore: 1000 lines, in memory only, tested with `swift test`) and to the system log. `log.request` returns the newest `max_lines` lines at or above `min_level`. Lines at `warn` or above are also sent live as `log`, at most 10 per heartbeat (the rest stay in the ring), so a flood cannot saturate the link. Nothing logs audio, images, names or identifiers; keep it that way when adding lines.

**Piece 5 (camera).** `PerceptionController` is the first `SafeStateResponder` and the source of `fps` in the heartbeat. **Piece 6.** `SafeStateResponder` (`MediaHooks.swift`) is also where the microphone and the utterance will stop: pass an instance to `HeadSessionHost(responders:)` and it runs on the transport queue before the face changes, for `safe_state`, the link timeout and a closed connection. `HeadSessionHost(mediaStatus:)` feeds `fps`, `mic_open` and `video` to the heartbeat. Both are empty today.

`at` and `start_at` follow section 4.3 through `CommandTiming` (HeadCore): before the first `clock.set` they run on reception; a time more than 1 s in the past is dropped silently; more than 10 s ahead is answered with `error 1004`. The face model uses `PhoneClock`, the same clock as the transport, so a converted time is directly a model time.

## Files

| File | Purpose |
| --- | --- |
| `HeadSessionHost.swift` | `SessionHost`: hello, heartbeat, commands, safe state, log |
| `AppLog.swift`, `MediaHooks.swift` | Log front end over `LogRing`; `MediaStatus` and `SafeStateResponder` for pieces 5 and 6 |
| `PerceptionController.swift`, `FrontCameraCapture.swift`, `TransportExecutor.swift` | Camera on and off from `video.config`, permission, ISP face metadata, `faces` messages. Logic in the `HeadPerception` package |
| `FaceDebugOverlay.swift` | Debug switch: green boxes over the screen, memory only |
| `HeadLink.swift` | Starts a `HeadServer` for the phone's role; restarts it when the role changes |
| `FaceStore.swift` | Model, role, demo loop (stops by itself when a bridge connects) and link status |
| `PhoneClock.swift`, `DeviceInfo.swift`, `DeviceStatus.swift`, `ProvisioningProfile.swift` | Clock, model name, battery and thermal cache, profile expiry |

## Bench test

1. Build and run on the phone from the iMac. Accept the local network prompt. Hold the screen for 1.5 s: *Bridge link* shows the port (`Listening as eyes on port N`).
2. From the Mac, in `apps/head-bridge` with its virtualenv:

   ```sh
   python examples/face_check.py --role eyes              # discovers over Bonjour
   python examples/face_check.py --url ws://PHONE:PORT/head   # or by address
   ```

   `examples/log_check.py` (same options) checks the log and the heartbeat: it makes the phone log a few lines, asks for them with `log.request`, triggers a live `log` and prints the heartbeat.

   `face_check.py` runs one step every 2 s: expression, gaze, blink, a timed expression (1 s ahead), a past one (dropped), the mouth track, `safe_state`, and closing the link. Run it once per phone.
3. Expected: the demo loop stops when the bridge connects; the scheduled `surprise` appears about 1 s after it is sent, not at once; after `safe_state` the face is `neutral`; after the script ends it is `sleepy`.

## Camera and faces (piece 5)

The camera starts off. `video.config` with `mode: off` and `faces: true` turns it on for face detection only (see the protocol, "Camera for faces only"); `faces: false`, the safe state, the link timeout and a closed connection turn it off. Role `mouth` never uses it (3005).

| Situation | Reply |
| --- | --- |
| Permission not asked yet | The system prompt appears; the `ack` follows the answer |
| Permission denied | `ack` with `ok: false`, code 3002 |
| No front camera, or the session cannot start | 3001 |
| No face metadata on this camera | 3005 |

Capture: front wide-angle camera, 640 x 480, 15 fps, mirroring and stabilization off, `landscapeLeft` (Home button at the robot's left side). Only the timestamp and the buffer size of each frame are read: no pixel is copied, stored or logged. Faces are anonymous `track_id` values from the ISP; nothing is identified.

Debug: *Setup > Show detected face boxes* draws the boxes with `#id yaw roll` over the screen and shows the camera status. It resets to off at every launch. `python -m head_bridge faces` prints the same data on the Mac.

**Manual step in Xcode (once).** The Xcode project does not list the new package yet: in Xcode use *File > Add Package Dependencies > Add Local...*, choose `apps/head/HeadPerception` and add the product `HeadPerception` to the `HeadApp` target. Until then the app does not compile.

**Before Single App Mode.** Accept the camera prompt once on the bench (`python -m head_bridge faces`); the prompt cannot be answered in kiosk mode.

## Verified and not verified

Verified automatically: `CommandTiming` and `LogRing` (`HeadCore` tests: wrap-around, filters, limits, clock conversion, live lines, concurrent appends) and the delivery of the driver to the host (`HeadTransport` tests). The app target has no tests.

Verified by hand on 14 December 2026, built with Xcode 26.3 on the iMac and run on the iPhone 7 (`eyes`) and the iPhone 6s (`mouth`) with `examples/face_check.py` from the MacBook Pro: Bonjour discovery, `hello` (role, model, capabilities, `profile_expires`), clock sync (error under 8 ms), `expression.set`, a scheduled command, a command in the past (dropped), `gaze.set`, `blink`, `mouth.track`, `safe_state` (`neutral`), link closed by the bridge (`sleepy`) and the heartbeat. The author watched both screens and saw what the script lists. The local network permission must be accepted first; until then nothing is advertised.

Verified by hand on 14 December 2026 with `examples/log_check.py`, on the same two phones: `log.request` with the default and with `min_level=debug`, `max_lines=5` (lines in order, `t` on the common clock, `dropped` 0), the app's own lines (connection, `hello.ack`, `clock.set`, a late command dropped, `mic.open` refused, `safe_state`), a live `log` for a warning within one heartbeat, and a heartbeat with battery, `thermal` `nominal`, `fps` 0, `mic_open` false, `clock_synced` true and `video` off.

Piece 5, 15 December 2026: `swift test` (`HeadPerception`, `HeadTransport`, `HeadCore`) and the bridge `pytest` (346 passed, 1 skipped) pass; the app was built on the iMac and run on the iPhone 7 (`eyes`) with `python -m head_bridge faces`. Seen by hand: the camera prompt and activation (green dot), `faces.isp` in `hello` after the first activation, `fps` 15 in the heartbeat, `faces` at about 15 Hz with boxes that follow the face, an empty list once when the face leaves, new `track_id` when it returns, `yaw` in steps of 0, 45 and 90, `roll` of -30 when the head was tilted, and the camera off when the bridge sends `faces: false`. Signs measured: ISP `roll` positive toward the left shoulder; ISP `yaw` is positive to both sides (magnitude only, direction unknown); the app inverts `roll` to follow the protocol (`AngleConvention.frontISP`, not yet re-checked after the change). Not yet seen: the 3002 answer after denying the permission, the camera stopping in safe state and on link loss, the `mouth` refusal on the iPhone 6s, the debug overlay. Still to check on the iPhone 7: the permission prompt and the 3002 answer after denying it (reset in Settings), the real `fps` in the heartbeat, that the picture is upright with the boxes on the right faces (orientation `landscapeLeft` and the sign of `yaw`/`roll` are deduced, not measured), that the camera stops in safe state and on link loss, that `faces.isp` appears in `hello` after the first activation, and the rate of `faces` (at most 15 Hz).

Not verified: a ring that has actually wrapped around on a phone (only in `LogRingTests`); `SafeStateResponder` and `MediaStatus` with a real camera or microphone (nothing implements them yet); the `1004` answer to a command more than 10 s ahead (the bridge refuses to send one; covered only by `CommandTimingTests`); the link timeout without a closed connection; the visible offset of a scheduled command against `clock.set`'s `error_ms`, measured; behaviour with the screen locked or the app in the background (the idle timer is off, nothing else is done).

## Known limits

- After a safe state the face stays in `neutral` or `sleepy` until the bridge sends an `expression.set`; a `gaze.set` alone does not bring the expression back.
- The microphone, speaker and video streaming are not implemented; their commands are refused as listed above. The camera is used only for faces; `snapshot` and `webrtc` are refused (3005).
- Face detection is the ISP only (`faces.isp`). `faces.vision` is not implemented and never declared; decide after checking on the phone whether the ISP gives `yaw`. The exposure-time cap from the sensor design note is not applied.
- `yaw` from the ISP is a magnitude in steps (0, 45, 90 seen): it says whether the person faces the camera or is turned, not to which side. It can also jump back to 0 when the face is not frontal; `roll` showed -30. Both come in coarse steps. Treat both as hints, not as measurements.
- `confidence` is always `null` (D20) and `videoOrientation` gives a deprecation warning on newer SDKs.
- Live `log` lines leave with the heartbeat, so they arrive up to `heartbeat_ms` late and only while the clock is synchronized (the heartbeat starts at the first `clock.set`). Before that, and after the link is lost, lines wait in the ring.
- `dropped` in a `log.dump` counts lines overwritten by the ring, not lines left out by `max_lines` or `min_level` (D15).
- A command refused in `ack` or `error` is the app's choice where the protocol leaves the code open (`2002` for closing a session that does not exist, `2003` for `sound.play`, `3005` for the rest).
