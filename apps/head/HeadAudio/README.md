# HeadAudio

> **Current — 24 Dec 2026.** Existing audio component and tests; final mounted audio roles and performance remain open. See [the current project direction](../../../README.md).

## TL;DR

Pure Swift audio logic implements framing, playback buffering, interruptions and timing probes; AVFoundation integration and mounted audio performance require separate verification.

Swift package with the logic of the audio of the eyes phone that does not touch the system: the 20 ms framer of the microphone, the microphone and utterance state machines, the playback buffer with underrun accounting, the interruption policy, the catalog of local sounds and the latency probes. The specification is [`head-protocol.md`](../../../docs/software/head-protocol.md) (sections 4.4, 5, 6, 7 and 8). The code that talks to AVFoundation is in [`HeadApp`](../HeadApp) (`AudioHardware.swift`, `AudioController.swift`).

| Rule | Value |
| --- | --- |
| Swift tools version | 6.2, Swift 6 language mode (the Xcode 26 level; nothing from Swift 6.3 or 6.4) |
| Platforms | iOS 15 and macOS 12. No API newer than that, not even behind `#available` |
| Imports | Foundation and `HeadCore` only. No AVFoundation, no UIKit |
| Tests | XCTest, run on the Mac with `swift test` |
| Dependencies | `HeadCore` (local). Nothing external |

## Run the tests

```sh
cd apps/head/HeadAudio
swift test
DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer swift test   # the toolchain of the app build
```

**Not run where this was written.** The code and the tests were written without a Swift compiler. The first `swift test` on the MacBook Pro is the real check, and the first build on the iMac (Xcode 26.3) is the second. Expect small compile errors before a green run.

## Contents

| File | Purpose |
| --- | --- |
| `AudioMachine.swift` | The coordinator: commands, system events, safe state and timer in; effects out (`send`, `startCapture`, `scheduleSpeech`, `playSound`, `resetEngine`...). Roles: the mouth phone refuses everything with `3005` |
| `MicrophoneMachine.swift` | One microphone session at a time, closed at start-up, `max_ms` capped by `mic_max_ms`, closed by itself on timeout, safe state, link loss and interruption. `acceptsFrames` is the last check before a frame leaves |
| `MicFramer.swift` | 16 kHz mono `Int16` in any chunk size, `0x01` frames of 20 ms (640 bytes) with `seq` per session from 0 and `t_us` |
| `UtteranceMachine.swift` | One utterance at a time: `tts.begin`, `0x02` frames, `tts.end`, `tts.cancel`. Prebuffer, underruns, stall watchdog, `tts.playout` times and the measurement points |
| `AudioInterruption.swift` | What the system can tell the audio (call, route, configuration, media services reset) and which route changes end the audio |
| `SoundCatalog.swift` | The ids of `sound.play`, the synthesizer that renders them (no audio files), and the voice allocator |
| `EnginePolicy.swift` | Which profile to start the engine with and when an idle engine stops |
| `Timing.swift` | `RunningStats` and the one-line summaries for the log (numbers only) |
| `AudioConstants.swift` | Frame sizes and the s16le helpers |

## How the app layer uses it

The machines read no clock and do no I/O. `AudioController` (in `HeadApp`) gives `AudioMachine.handle` an event and a context (`nowUs` of the phone clock, the microphone permission, the offset of the last `clock.set`) and carries out the returned effects: `AudioHardware` for AVFoundation and the `SessionDriver` for messages. `tick` is called every 50 ms, and only while the microphone, an utterance, a sound or an engine that may stop is alive. Nothing runs at start-up.

## Behaviour (what the tests pin down)

| Situation | Result |
| --- | --- |
| Start-up | Microphone closed, no engine, no timer. `heartbeat.mic_open` is false |
| `mic.open` with a session open (or starting, or waiting for the permission prompt) | `ack` `ok: false`, `2001` |
| `mic.open`, permission denied or restricted | `ack` `ok: false`, `3002`. Not determined: the prompt is shown only here, and the `ack` follows the answer |
| `mic.open`, the audio session cannot start | `ack` `ok: false`, `3004` |
| `mic.close` of another session or with none open | `ack` `ok: false`, `2002` |
| `max_ms` | The smaller of the request and `mic_max_ms` (15 s by default). It counts from the moment the capture runs, not from the command. No frame leaves at or after the deadline, even if the timer is late. Then `mic.closed` `timeout` |
| Safe state, link timeout, closed connection | Microphone closed (`mic.closed` `safe_state` or `link_lost`), utterance cancelled with a final `tts.playout`. Local sounds are not touched |
| Interruption (call, alarm, Siri, other app), route change that moves the audio, engine configuration change, media services reset | `mic.closed` `interrupted` if a session was open, the utterance cancelled, **one** `error` `3004`, and the engine is dropped. While an interruption lasts, `mic.open`, `tts.begin` and `sound.play` are refused with `3004`. When it ends nothing reopens by itself: the bridge asks again |
| `tts.begin` while an utterance is active | `error` `2001` (decision D23), the first utterance goes on |
| Frames outside their window (no utterance, another id, after `tts.end`) | Discarded and reported with `error` `2004`, at most one per second. Frames of the utterance that was just cancelled or ended are dropped quietly |
| Invalid TTS frame (odd length, not 20 to 200 ms), repeated `seq`, buffer over 30 s | Discarded. Repeated or old `seq` is dropped, a gap in `seq` is counted as lost. Errors are rate limited |
| Playback | Audio is held back until 120 ms are waiting (or `tts.end` arrives), so a short utterance still plays. `tts.playout` with `ended_at: null` goes out when the first sample is scheduled; the final one when the last chunk finishes or the utterance is cancelled. `ended_at` is never before `started_at` |
| Underrun | A gap in what is heard: the player ran dry and more audio arrived later. After it, audio is held back until 120 ms are waiting. If the player runs dry and then `tts.end` arrives, nothing is counted |
| Utterance with no frames, `tts.cancel` before the audio starts | One `tts.playout` with `started_at` equal to `ended_at` |
| `tts.cancel` of the utterance that just ended or was cancelled | `ack` `ok: true`. Of an unknown one: `ok: false`, `2002` |
| Utterance that gets nothing for 10 s | Cancelled by a watchdog (`cancelled: true`) |
| `sound.play` | Unknown id: `error` `2003`. Known: plays at once, or at `at` (dropped if more than 1 s late, `1004` if more than 10 s ahead, played on reception before the first `clock.set`). `gain` default 1 |
| Mouth phone | `mic.open` `3005`, `tts.begin` and `sound.play` `error` `3005`. `hello` advertises neither `mic` nor `speaker` |

The sounds are `chime`, `blip`, `confirm`, `sorry` and `tick`, rendered from a few sine notes at start-up (`SoundCatalog.builtIn`). To add one, add a spec there: the tests check the id pattern, the length and that every note starts and ends at zero.

## Limits of iOS 15

- **No control of the ducking.** `AVAudioEngine` voice processing lowers the volume of the other audio that plays while the microphone is in use, and on iOS 15 that cannot be configured: `AVAudioVoiceProcessingOtherAudioDuckingConfiguration` and `isVoiceProcessingInputMuted` exist only from iOS 17, and the project does not use newer APIs. The consequence for the head is that the robot's own voice and local sounds can come out quieter than with the bare speaker when the microphone path is active. It cannot be fixed in the app on this OS; volume has to be set with the phone's volume and the `gain` of `sound.play`, and measured in the room with the mode enabled (piece 7). The echo test of piece 7 decides whether plan B (ReSpeaker XVF3800) is needed.
- **Voice processing keeps the input hardware on while the engine runs.** The orange microphone dot and the capture hardware are active whenever the conversation engine runs, even with no tap and no frames sent. So the engine is built on demand and stopped after 5 s idle (`EnginePolicy`), and `mic_open` reports the **session**, not the hardware. The price is that the first voice or sound after an idle period pays the engine start-up (not measured; it competes with the 300 ms target of the sound reflex). `AudioController(engineIdleStopMs: nil)` keeps it warm for the echo measurement, at the cost of the microphone hardware staying on.
- The permission API used (`AVAudioSession.recordPermission`) is deprecated from iOS 17 and still correct on iOS 15; it gives a warning on the new SDK.
- Before the first microphone permission is granted the engine runs in `playbackOnly` (no input, no voice processing), so that a sound never triggers the prompt. The prompt appears only on `mic.open`.

## Measurement points for piece 7

Left in place, with no audio kept (all in the phone clock, microseconds, logged as one line each, readable with `log.request`):

- **Frame received** (`firstFrameReceivedUs`), **audio handed to the player** (`firstScheduledUs`), **planned start of the first sample** (`plannedStartUs`) and the **output latency** of the session: `SpeechTimingReport`, logged at the end of every utterance with the clock error of the last `clock.set`.
- **First sample really rendered** against the plan: `AudioHardware` reads the node clocks 250 ms after the start and logs the difference (`tts first sample rendered +x ms from the planned start`).
- **Microphone, capture to hand-over**: min, mean and max time from the capture of the last sample of each frame to the moment it goes to the transport (`MicTimingReport`), per session.
- **Common clock**: `t_us` of every microphone frame and `started_at` / `ended_at` of `tts.playout` use the offset of the last `clock.set`; the log lines carry its `error_ms`. At every engine start the app logs the skew between `PhoneClock` and the audio host clock (should be well under 1 ms).

`tts.playout.started_at` is the planned start plus the output latency reported by the audio session. It is an estimate; piece 7 measures the real value and the offset between them. Seen on the iPhone 7 (20 December 2026): `ended_at - started_at` is always about 0.45 s longer than the audio sent (5 s tones: 5.44 to 5.51 s at 16, 24 and 48 kHz; a 15 s tone: 15.47 s, `underruns` 0), whatever the length. It is a fixed offset in the two timestamps, not a different playing speed. Holes in a 24 kHz stream (a tone sent in real time with a gap in the middle) showed what it is: a hole of 300 ms gave no `underruns` and no audible cut (twice), 600 and 1000 ms gave `underruns` 1 and a heard cut. With the 120 ms prebuffer the player should have run dry after about 160 ms, so it holds about 0.5 s of audio ahead of the sender. The sound therefore starts about 0.45 s after `started_at`, or the buffer in front of the player is larger than configured. Piece 7 must measure the real start and decide whether to correct `started_at` or to shrink that buffer.

## Verified and not verified

**Evidence review — 30 December 2026:** [HeadApp's 19 December record](../HeadApp/README.md#verified-and-not-verified) reports 118 HeadAudio tests and selected physical phone observations. These retain their original scope; [H1](../../../docs/software/head-h1-results.md) acoustic/echo/thermal acceptance remains pending. Do not equate reported playout timestamps or the `mic_open` session flag with acoustic onset or physical microphone isolation.

Verified by tests (when they run): the framer, the microphone and utterance machines, the coordinator with its roles, interruptions and safe state, the sound catalog and synthesizer, the engine policy, the log lines.

Needs the phone (nothing of this is covered by `swift test`): the permission prompt; that the microphone frames carry real, clean audio at 16 kHz; echo cancellation; the volume with voice processing on; which way the speaker faces; real interruptions (call, Siri, alarm, unplugging a headset); that the route stays on the built-in speaker; that the engine starts and stops as designed and how long the start takes; that the first sample is rendered when planned; that no orange dot stays on after the engine stops. The checklist is in [`HeadApp/README.md`](../HeadApp/README.md#audio-piece-6). The latency and the 5-minute echo test are piece 7.

## Known limits

- The tail of a microphone session shorter than 20 ms (up to 19.9 ms) is not sent.
- A frame whose timestamps jump by more than 10 ms drops the partial frame (`discontinuities` in the log line).
- If the microphone permission is granted for the first time while an utterance is playing (a rare first-use case), the engine is rebuilt in `conversation` and the utterance is cancelled by the stall watchdog after 10 s.
- The `2004` report and the `1004` for a full buffer share one rate limit.
- Found on the iPhone 7 (19 December 2026): about 100 ms after the conversation engine starts, iOS posts `AVAudioEngineConfigurationChange` (voice processing settling its formats) and the engine stops itself. `AudioHardware` treats a change within 2 s of a start as settling: it restarts the engine and reinstalls the microphone tap. A voice utterance whose first chunk was scheduled inside that window can lose it (the stall watchdog then cancels it); not yet seen. Later changes are real interruptions.

Piece 7 now has a [measurement runbook](../../../docs/software/head-h1-measurement.md)
and [results table](../../../docs/software/head-h1-results.md). The external
acoustic start is still pending: the earlier ~0.45 s excess in the reported
interval is not itself a measurement of speaker onset. Neither `started_at` nor
the buffer has been changed without that evidence.
