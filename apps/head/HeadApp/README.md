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

`hello` carries the role, the marketing name (`iPhone 7`, `iPhone 6s`), the iOS version, only the capabilities that work (`display.eyes` or `display.mouth`) and `profile_expires`, the `YYYY-MM-DD` (UTC) of the embedded provisioning profile (`null` in the simulator and in App Store builds). The heartbeat reports battery and thermal state; `fps` is 0, `mic_open` false and `video` off (from `MediaStatus.idle` until the camera and microphone exist).

**Log.** `AppLog` writes every line to `LogRing` (HeadCore: 1000 lines, in memory only, tested with `swift test`) and to the system log. `log.request` returns the newest `max_lines` lines at or above `min_level`. Lines at `warn` or above are also sent live as `log`, at most 10 per heartbeat (the rest stay in the ring), so a flood cannot saturate the link. Nothing logs audio, images, names or identifiers; keep it that way when adding lines.

**Pieces 5 and 6.** `SafeStateResponder` (`MediaHooks.swift`) is where the microphone, the utterance and the camera will stop: pass an instance to `HeadSessionHost(responders:)` and it runs on the transport queue before the face changes, for `safe_state`, the link timeout and a closed connection. `HeadSessionHost(mediaStatus:)` feeds `fps`, `mic_open` and `video` to the heartbeat. Both are empty today.

`at` and `start_at` follow section 4.3 through `CommandTiming` (HeadCore): before the first `clock.set` they run on reception; a time more than 1 s in the past is dropped silently; more than 10 s ahead is answered with `error 1004`. The face model uses `PhoneClock`, the same clock as the transport, so a converted time is directly a model time.

## Files

| File | Purpose |
| --- | --- |
| `HeadSessionHost.swift` | `SessionHost`: hello, heartbeat, commands, safe state, log |
| `AppLog.swift`, `MediaHooks.swift` | Log front end over `LogRing`; `MediaStatus` and `SafeStateResponder` for pieces 5 and 6 |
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

## Verified and not verified

Verified automatically: `CommandTiming` and `LogRing` (`HeadCore` tests: wrap-around, filters, limits, clock conversion, live lines, concurrent appends) and the delivery of the driver to the host (`HeadTransport` tests). The app target has no tests.

Verified by hand on 14 December 2026, built with Xcode 26.3 on the iMac and run on the iPhone 7 (`eyes`) and the iPhone 6s (`mouth`) with `examples/face_check.py` from the MacBook Pro: Bonjour discovery, `hello` (role, model, capabilities, `profile_expires`), clock sync (error under 8 ms), `expression.set`, a scheduled command, a command in the past (dropped), `gaze.set`, `blink`, `mouth.track`, `safe_state` (`neutral`), link closed by the bridge (`sleepy`) and the heartbeat. The author watched both screens and saw what the script lists. The local network permission must be accepted first; until then nothing is advertised.

Not verified: the `1004` answer to a command more than 10 s ahead (the bridge refuses to send one; covered only by `CommandTimingTests`); the link timeout without a closed connection; the visible offset of a scheduled command against `clock.set`'s `error_ms`, measured; behaviour with the screen locked or the app in the background (the idle timer is off, nothing else is done).

## Known limits

- After a safe state the face stays in `neutral` or `sleepy` until the bridge sends an `expression.set`; a `gaze.set` alone does not bring the expression back.
- The camera, microphone, speaker and video are not implemented; their commands are refused as listed above.
- Live `log` lines leave with the heartbeat, so they arrive up to `heartbeat_ms` late and only while the clock is synchronized (the heartbeat starts at the first `clock.set`). Before that, and after the link is lost, lines wait in the ring.
- `dropped` in a `log.dump` counts lines overwritten by the ring, not lines left out by `max_lines` or `min_level` (D15).
- A command refused in `ack` or `error` is the app's choice where the protocol leaves the code open (`2002` for closing a session that does not exist, `2003` for `sound.play`, `3005` for the rest).
