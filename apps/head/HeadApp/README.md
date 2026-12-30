# HeadApp

> **Current — 24 Dec 2026.** Existing app and bench documentation. Final phone-role assignment and physical integration are open. See [the current project direction](../../../README.md).

## TL;DR

The iPhone app renders the face and integrates camera, audio and network packages; bench functionality exists, but final phone roles, mounted performance and integration need validation.

The iPhone app of the head: it draws its half of the face ([`HeadFace`](../HeadFace)), sees faces with the camera ([`HeadPerception`](../HeadPerception)), speaks and listens ([`HeadAudio`](../HeadAudio)) and obeys `head_bridge` over the network ([`HeadTransport`](../HeadTransport)). Protocol: [`head-protocol.md`](../../../docs/software/head-protocol.md). Build rules (iOS 15.6, Xcode 26.3 on the iMac): see the private development setup note.

## What the bridge can do today

| Message | Eyes phone | Mouth phone |
| --- | --- | --- |
| `expression.set` | draws the eyes | draws the mouth |
| `gaze.set`, `blink` | applied | ignored |
| `mouth.track` | ignored | applied |
| `safe_state`, link timeout, link lost | `neutral` after the command, `sleepy` after a timeout or a closed link; the mouth track stops | same |
| `mic.open`, `mic.close` | microphone session, frames `0x01` of 20 ms (see [Audio](#audio-piece-6)) | refused (`3005` / `2002`): microphone disabled by design |
| `tts.begin`, frames `0x02`, `tts.end`, `tts.cancel` | plays the voice, `tts.playout` | `tts.begin` refused (`3005`); `tts.cancel` stops the mouth track and is acknowledged |
| `sound.play` | plays a local sound | refused (`3005`) |
| `video.config` (not `off`) | `snapshot` and `webrtc` refused (`3005`) | refused (`3005`) |
| `log.request` | `log.dump` from the ring buffer (1000 lines) | same |

`hello` carries the role, the marketing name (`iPhone 7`, `iPhone 6s`), the iOS version, only the capabilities that work (`display.eyes` or `display.mouth`, the camera, and `mic` and `speaker` on the eyes phone) and `profile_expires`, the `YYYY-MM-DD` (UTC) of the embedded provisioning profile (`null` in the simulator and in App Store builds). The heartbeat reports battery and thermal state; `fps` is the real capture rate (0 while the camera is off), `mic_open` is true only while a microphone session is open (the session, not the hardware: see [Audio](#audio-piece-6)) and `video` is off.

**Log.** `AppLog` writes every line to `LogRing` (HeadCore: 1000 lines, in memory only, tested with `swift test`) and to the system log. `log.request` returns the newest `max_lines` lines at or above `min_level`. Lines at `warn` or above are also sent live as `log`, at most 10 per heartbeat (the rest stay in the ring), so a flood cannot saturate the link. Nothing logs audio, images, names or identifiers; keep it that way when adding lines.

**Piece 5 (camera).** `PerceptionController` is the first `SafeStateResponder` and the source of `fps` in the heartbeat. **Piece 6 (audio).** `AudioController` is the second one: `HeadSessionHost(responders:)` calls it on the transport queue before the face changes, for `safe_state`, the link timeout and a closed connection, and it closes the microphone and cancels the utterance. `HeadLink` merges its `micOpen` into `MediaStatus` for the heartbeat.

`at` and `start_at` follow section 4.3 through `CommandTiming` (HeadCore): before the first `clock.set` they run on reception; a time more than 1 s in the past is dropped silently; more than 10 s ahead is answered with `error 1004`. The face model uses `PhoneClock`, the same clock as the transport, so a converted time is directly a model time.

## Files

| File | Purpose |
| --- | --- |
| `HeadSessionHost.swift` | `SessionHost`: hello, heartbeat, commands, safe state, log |
| `AppLog.swift`, `MediaHooks.swift` | Log front end over `LogRing`; `MediaStatus` and `SafeStateResponder` for pieces 5 and 6 |
| `AudioController.swift`, `AudioHardware.swift` | Microphone, voice and local sounds. `AudioController` carries out the effects of `AudioMachine` (HeadAudio package); `AudioHardware` is the only file that talks to AVFoundation for audio |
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

**Current project inspection — 30 December 2026:** `HeadApp.xcodeproj/project.pbxproj` already references and links `HeadPerception`. This static inspection is not a new successful app build.

**Original package-linking instruction (historical, retained).** The Xcode project does not list the new package yet: in Xcode use *File > Add Package Dependencies > Add Local...*, choose `apps/head/HeadPerception` and add the product `HeadPerception` to the `HeadApp` target. Until then the app does not compile.

**Before Single App Mode.** Accept the camera prompt once on the bench (`python -m head_bridge faces`); the prompt cannot be answered in kiosk mode.

## Audio (piece 6)

The microphone, the voice and the local sounds live on the eyes phone. The logic is in the [`HeadAudio`](../HeadAudio) package (tested with `swift test`); `AudioHardware.swift` is the only file that talks to AVFoundation for audio. The mouth phone never creates an audio session or an engine: every audio command is refused with `3005`, and `tts.cancel` only stops its mouth track. The voice is drawn there with `mouth.track`, which the bridge times from the `started_at` of the `tts.playout` of the eyes phone; the mouth phone needs no sound.

**Start-up.** Nothing runs: no audio session, no engine, no timer, no tap. The microphone is closed and `mic_open` is false. The engine is built when the bridge first asks for audio (`mic.open`, `tts.begin`, `sound.play`) and stopped after 5 s of nothing to do.

| What | How |
| --- | --- |
| Session | `playAndRecord`, mode `voiceChat`, `defaultToSpeaker`, voice processing on the input node (echo cancellation, gain control, noise suppression for everything that plays in the engine). Until the microphone permission is granted the engine runs `playback` only, so a sound never shows the prompt |
| Microphone | `mic.open` starts a tap on the input node, converts to 16 kHz mono s16le and sends `0x01` frames of 20 ms (640 bytes) with `seq` per session and `t_us` in the common clock. `max_ms` counts from the moment the capture runs and is capped by `mic_max_ms` (15 s by default). Closes by itself on timeout, `safe_state`, link loss and interruption. Frames are checked against the session and its deadline before each send, and are not sent before the first `clock.set` |
| Voice | One player node per sample rate (16, 22.05, 24 and 48 kHz) in the same engine as the sounds, so the echo canceller hears everything that plays. 120 ms are held back before the start; the first sample is scheduled 40 ms ahead, so `started_at` is known. `tts.playout` goes out at the start (`ended_at: null`) and at the end or cancel, with the real `underruns` and `cancelled` |
| Local sounds | `chime`, `blip`, `confirm`, `sorry`, `tick`: sine notes rendered at start-up, no audio files. Four voices, so sounds overlap. They go through the same engine. They are not touched by the safe state and play with the link down (*Setup > Audio* plays them with no bridge) |
| Interruptions | Call, alarm, Siri, another app, a route change that moves the audio, a configuration change or a media services reset: `mic.closed` `interrupted` if a session was open, utterance cancelled, one `error` `3004`, engine dropped. Nothing reopens by itself |
| Logs | Counts and times only: per utterance (frame received, handed to the player, planned and measured start, underruns, clock error) and per microphone session (capture to hand-over). No audio, text, names or identifiers; port **types** only (`Speaker`), never port names |

**iOS 15 limit: no control of the ducking.** Voice processing lowers other audio while the microphone is in use, and the API to configure that (`voiceProcessingOtherAudioDuckingConfiguration`) is iOS 17. The robot's own sounds can sound quieter than through the bare speaker. See [`HeadAudio/README.md`](../HeadAudio/README.md#limits-of-ios-15).

**Microphone hardware.** With voice processing the input hardware runs while the engine runs, even when no frame is sent. `mic_open` reports the **session**. That is why the engine stops when idle. The first sound after an idle period pays the engine start-up.

**Current project inspection — 30 December 2026:** the project already references and links both `HeadAudio` and `HeadPerception`. The microphone permission text still describes “press Talk”; the current accessible interaction design must not assume a speech input or interpret that text as a physical green-button implementation. No project setting or device was changed by this review.

**Original package-linking instruction (historical, retained).** The Xcode project does not list the new package yet. In Xcode (on the iMac, 26.3) use *File > Add Package Dependencies > Add Local...*, choose `apps/head/HeadAudio` and add the product `HeadAudio` to the `HeadApp` target. `HeadPerception` needs the same if it is not linked yet. Until then the app does not compile. The microphone permission text (`NSMicrophoneUsageDescription`) is already in the project settings; it still says "press Talk": reword it if the prompt should explain the bridge.

### Phone checklist (piece 6)

Nothing here is covered by `swift test`. Do it on the iPhone 7 (`eyes`) built from the iMac, with the bridge client (`HeadClient.mic_open`, `tts_begin`, `tts_audio`, `tts_end`, `tts_cancel`, `sound_play`) or the setup panel. Read the app log with `log.request` or Xcode's console. Do not measure latency or run the 5-minute echo test: that is piece 7.

1. *Setup > Audio > Play chime* with no bridge connected: it sounds. Repeat after unplugging the bridge mid-session (link lost): it still sounds.
2. First `mic.open`: the permission prompt appears and the `ack` follows the answer (the bridge waits up to 30 s). Deny it once: `ack` `3002`. Allow it in Settings and try again.
3. `mic.open` with `max_ms` 5000: frames arrive (`0x01`, 640 bytes, `seq` from 0, `t_us` growing 20 000 per frame, about 50 per second), `heartbeat.mic_open` is true, then `mic.closed` `timeout` at about 5 s and the frames stop at once. Play the PCM on the Mac and hear clean speech at 16 kHz.
4. A second `mic.open` while one is open: `ack` `2001`. `mic.close` of a wrong session: `2002`.
5. `safe_state` and a cut Wi-Fi with the microphone open: it closes, `mic_open` goes false, no frame arrives afterwards.
6. `tts.begin` at 16, 22.05, 24 and 48 kHz with a tone or a recording of your own: it plays on the bottom speaker without clicks, `tts.playout` arrives twice (`ended_at` null, then the end) and `underruns` is 0 with frames sent at real-time pace. Send frames in bursts faster than real time: still no underrun. Pause the stream mid-utterance for 600 ms or more (`audio_check.py pause --hole-ms 600`): `underruns` 1 and an audible cut. A hole of 300 ms is absorbed (see Verified).
7. `tts.cancel` mid-utterance: it stops at once, `ack` `ok`, `tts.playout` with `cancelled: true`. Frames sent afterwards raise no error; a frame sent with no utterance raises `2004` (at most once a second).
8. Echo and volume (by ear only; the measurement is piece 7): speak while the robot talks with the microphone open and look at what comes back; set the phone volume and check that the voice and the sounds are loud enough with voice processing on. Note which way the sound leaves the phone.
9. Interruptions: set an alarm on the iPhone 7 (these phones have no SIM and no Apple account, so they never receive a call, and Siri must stay off on both: the robot's own brain answers, not Siri) while the microphone is open and while the voice plays: `mic.closed` `interrupted`, the utterance cancelled, one `error` `3004`, and `mic.open` is refused with `3004` until it ends. After it ends, `mic.open` works again. Plug and unplug a Lightning headset: the same.
10. Engine idle: leave it for 10 s after the last sound. The log shows `engine idle, stopping it` and the orange microphone dot is off. Then play a sound and note how long the first one takes.
11. Mouth phone (iPhone 6s): `mic.open`, `tts.begin` and `sound.play` come back `3005`; no microphone dot, no audio session.

## Verified and not verified

**Reading the dated bench history:** the records below retain their original dates, controls and limitations. A later observation may supersede an earlier “not verified” for that exact check; neither establishes mounted Turtle Duo acceptance. The initial package-linking instructions above describe the original integration step, not evidence that the present Xcode project is still missing a dependency. Inspect the authorized current project/setup before changing it. The [H1 record](../../../docs/software/head-h1-results.md) still lacks the required physical H1 measurements.

Verified automatically: `CommandTiming` and `LogRing` (`HeadCore` tests: wrap-around, filters, limits, clock conversion, live lines, concurrent appends) and the delivery of the driver to the host (`HeadTransport` tests). The app target has no tests.

Verified by hand on 14 December 2026, built with Xcode 26.3 on the iMac and run on the iPhone 7 (`eyes`) and the iPhone 6s (`mouth`) with `examples/face_check.py` from the MacBook Pro: Bonjour discovery, `hello` (role, model, capabilities, `profile_expires`), clock sync (error under 8 ms), `expression.set`, a scheduled command, a command in the past (dropped), `gaze.set`, `blink`, `mouth.track`, `safe_state` (`neutral`), link closed by the bridge (`sleepy`) and the heartbeat. I watched both screens and saw what the script lists. The local network permission must be accepted first; until then nothing is advertised.

Verified by hand on 14 December 2026 with `examples/log_check.py`, on the same two phones: `log.request` with the default and with `min_level=debug`, `max_lines=5` (lines in order, `t` on the common clock, `dropped` 0), the app's own lines (connection, `hello.ack`, `clock.set`, a late command dropped, `mic.open` refused, `safe_state`), a live `log` for a warning within one heartbeat, and a heartbeat with battery, `thermal` `nominal`, `fps` 0, `mic_open` false, `clock_synced` true and `video` off.

Piece 5, 15 December 2026: `swift test` (`HeadPerception`, `HeadTransport`, `HeadCore`) and the bridge `pytest` (346 passed, 1 skipped) pass; the app was built on the iMac and run on the iPhone 7 (`eyes`) with `python -m head_bridge faces`. Seen by hand: the camera prompt and activation (green dot), `faces.isp` in `hello` after the first activation, `fps` 15 in the heartbeat, `faces` at about 15 Hz with boxes that follow the face, an empty list once when the face leaves, new `track_id` when it returns, `yaw` in steps of 0, 45 and 90, `roll` of -30 when the head was tilted, and the camera off when the bridge sends `faces: false`. Signs measured: ISP `roll` positive toward the left shoulder; ISP `yaw` is positive to both sides (magnitude only, direction unknown); the app inverts `roll` to follow the protocol (`AngleConvention.frontISP`, not yet re-checked after the change). Not yet seen: the 3002 answer after denying the permission, the camera stopping in safe state and on link loss, the `mouth` refusal on the iPhone 6s, the debug overlay. Still to check on the iPhone 7: the permission prompt and the 3002 answer after denying it (reset in Settings), the real `fps` in the heartbeat, that the picture is upright with the boxes on the right faces (orientation `landscapeLeft` and the sign of `yaw`/`roll` are deduced, not measured), that the camera stops in safe state and on link loss, that `faces.isp` appears in `hello` after the first activation, and the rate of `faces` (at most 15 Hz).

Piece 6, 19 December 2026: `swift test` in `HeadAudio` passes (118 tests). Built on the iMac and run on the iPhone 7 (`eyes`) and the iPhone 6s (`mouth`) with `examples/audio_check.py`. Seen by hand: the permission prompt and its answer (checklist 2), and with the permission switched off in Settings `mic.open` gives `3002` with no session opened; the one-session rule (`2001`, `2002`; checklist 4); 239 frames in a 5 s session and 739 in a session capped at 15 s by `mic_limit`, no `seq` gaps, `t_us` in steps of 20 000 µs, `mic.closed` `timeout` and `mic_open` false afterwards (3); a cut link with the microphone open closes the session, the next `mic.open` is accepted, and `safe_state` with the microphone open gives `mic.closed` `safe_state`, no frame after it and `mic_open` false (5); tones at 16, 24 and 48 kHz heard, two `tts.playout` messages, `underruns` 0, also for a 15 s tone at 24 kHz sent at an exact real-time pace (6; the same tone sent with fixed 20 ms sleeps, about 9 % slower than real time, gave 9 underruns: the sender was at fault, not the phone); a hole in the stream of 600 and 1000 ms gives `underruns` 1 and a cut that was heard, while 300 ms gives 0 and no cut, twice (the player holds about 0.5 s of audio ahead of the sender; see `HeadAudio`); `safe_state` while a tone plays cancels it in 363 ms (`cancelled: true`, `underruns` 0); an alarm during a tone cuts it, `tts.playout` `cancelled: true`, and `mic.open` is refused with `3004` while it rings (9); `tts.cancel` stops at 470 ms, `cancelled: true` (7); the speech of a 10 s session saved on the Mac with `--save` and played back: very clear, levels up to 0.21 while speaking, 489 frames, no `seq` gaps (3, intelligibility); the five sounds and `2003` for an unknown id (1, with the bridge connected); an alarm during a session gives `mic.closed` `interrupted`, and `mic.open` works after it (9, alarm part); the engine stops 5 s after the last use and the orange dot goes off (10); the iPhone 6s refuses `mic.open` with `3005` and leaves no session (11). The first run exposed that iOS posts a configuration change about 100 ms after a conversation engine starts; the fix is in `AudioHardware` and the log line `engine formats settled…` confirms it ran. Measured, for piece 7: capture to hand-over 27.5 min, 79.3 mean, 132.2 max ms; clock error 6.6 ms.

Not verified in piece 6: `3004` for a `mic.open` made while an alarm is ringing; interruption while a voice plays; a headset plugged and unplugged (only the unit tests cover it; nobody plugs one into the assembled robot); (a call cannot happen: no SIM, no Apple account; Siri stays off); the prompt answered "Don't allow" (only the permission switched off in Settings was tried); echo, volume and the direction of the speaker; the pauses mid-utterance that must give `underruns` 1; Setup > Audio buttons with no bridge; the time the first sound takes after the engine was idle.

**Historical pre-camera/audio checklist (retained):** `PerceptionController` and `AudioController` now implement `SafeStateResponder`, and `HeadLink` supplies `MediaStatus`. The initial “nothing implements them yet” below is superseded as an implementation statement; it remains part of the original checklist and does not qualify every physical behavior.

Not verified: a ring that has actually wrapped around on a phone (only in `LogRingTests`); `SafeStateResponder` and `MediaStatus` with a real camera or microphone (nothing implements them yet); the `1004` answer to a command more than 10 s ahead (the bridge refuses to send one; covered only by `CommandTimingTests`); the link timeout without a closed connection; the visible offset of a scheduled command against `clock.set`'s `error_ms`, measured; behaviour with the screen locked or the app in the background (the idle timer is off, nothing else is done).

## Known limits

- When the app leaves the foreground (Control Center, the Clock app, a notification that takes the screen), iOS suspends it, the bridge link is lost and the app listens again on a new port when it returns. Tests must start with the app in the foreground and read the port again (*Setup > Bridge link port* or `python -m head_bridge discover`). This is the behaviour of the transport (piece 3), not of the audio code. A ringing alarm or a call interrupts the audio even with the app in the foreground.
- After a safe state the face stays in `neutral` or `sleepy` until the bridge sends an `expression.set`; a `gaze.set` alone does not bring the expression back.
- Video streaming is not implemented. The camera is used only for faces; `snapshot` and `webrtc` are refused (3005). Audio limits (no ducking control on iOS 15, microphone hardware on while the engine runs, engine start-up cost on the first sound) are in [Audio](#audio-piece-6) and in [`HeadAudio`](../HeadAudio/README.md#limits-of-ios-15).
- Face detection is the ISP only (`faces.isp`). `faces.vision` is not implemented and never declared; decide after checking on the phone whether the ISP gives `yaw`. The exposure-time cap from the sensor design note is not applied.
- `yaw` from the ISP is a magnitude in steps (0, 45, 90 seen): it says whether the person faces the camera or is turned, not to which side. It can also jump back to 0 when the face is not frontal; `roll` showed -30. Both come in coarse steps. Treat both as hints, not as measurements.
- `confidence` is always `null` (D20) and `videoOrientation` gives a deprecation warning on newer SDKs.
- Live `log` lines leave with the heartbeat, so they arrive up to `heartbeat_ms` late and only while the clock is synchronized (the heartbeat starts at the first `clock.set`). Before that, and after the link is lost, lines wait in the ring.
- `dropped` in a `log.dump` counts lines overwritten by the ring, not lines left out by `max_lines` or `min_level` (D15).
- A command refused in `ack` or `error` is the app's choice where the protocol leaves the code open (`2002` for closing a session that does not exist, `2003` for an unknown sound id, `3005` for the rest, `2001` for a `tts.begin` while an utterance is active: see D23 to D33 in the [conformance notes](../conformance/README.md)).

## H1 bench variant (piece 7)

Debug builds accept the launch argument `--h1-keep-audio-warm`, which passes
`engineIdleStopMs: nil` to `AudioController`. Without it, and always in Release,
the existing 5 s idle stop remains. This is a local bench switch, not a protocol
command or a persistent setting. A `warm-nil` label in the bridge does not enable
it. Build/install through the iMac gate and verify the actual launch before
measuring. Procedures and the pending hardware results are in the
[H1 runbook](../../../docs/software/head-h1-measurement.md) and
[results table](../../../docs/software/head-h1-results.md).
