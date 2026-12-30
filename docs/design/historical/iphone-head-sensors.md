# Reused iPhones as the robot's eyes, ears and voice

> **Historical — 24 Dec 2026.** Original sensor roles, moving-head geometry and integration plan. Reuse relevant bench methods and interfaces, not the old assignment of cameras/audio or physical layout. See [the current project direction](../../../README.md).

## TL;DR

Original two-iPhone integration design covers camera, audio, latency, charging, kiosk and calibration; reusable methods survive, but the original roles and moving geometry are superseded.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Scope of the first version (23 December 2026).** The first version builds the tilt axis only: the pan servo, bearing, plate and ring are not built, and the base turns to look at someone (`v1-scope.md` (23 Dec scope, pending publication)). Everything below about pan, ±90° and the pan stage is the design to add later, not part of the first build.

Design of the setup of two reused iPhones (iPhone 7 and iPhone 6s) as sensors and actuators of the head: camera, microphone, speaker, eye screens and mouth screen. It complements [`multi-screen-head.md`](multi-screen-head.md) (geometry) and [`android-face.md`](android-face.md) (Android alternative and split of functions). There is no app code yet.

**Status:** design; nothing tested on hardware. **Date:** 12 December 2026. No personal data, device IDs or credentials.

## How to read this document

| Mark | Meaning |
| --- | --- |
| **[F]** | Fact with a source (linked in [Sources](#sources)) or a known manufacturer specification |
| **[A]** | Assumption: taken as valid until measured or confirmed |
| **[E]** | Own estimate, not measured |
| **[R]** | Design recommendation |
| **[?]** | iOS capability I am not sure about: verify before relying on it |

Each decision includes its trade-off: what is gained, what is paid and when to revisit it.

## Starting data

| Item | Value | Origin |
| --- | --- | --- |
| iPhones | 1 × iPhone 7 and 1 × iPhone 6s, factory restored, no iCloud account, connected to a Mac with Xcode | Design input (12/12/2026). `multi-screen-head.md` uses these two |
| iOS | Both iPhones on **iOS 15.8.8**. Account-free setup must be confirmed before deployment | My notes (12/12/2026) |
| Compute | Mac as host now; light onboard SBC (variant T of [`custom-base.md`](../../platform/historical/custom-base.md)) later | My notes |
| Network | Home Wi-Fi | My notes |
| Development Macs | MacBook Pro 2021 with M1 Pro, macOS 27.2.1 and Xcode 27.2, no external SSD. **iMac on macOS Sequoia 15.8.3** | My notes (12/12/2026) |
| Developer account | Paid Apple Developer Program | My notes (12/12/2026) |
| Use cases (by priority) | 1. Voice conversation. 2. Face and people perception. 3. Sound game (phase 0). Teleoperation **out** of scope | My notes |

**Correction of a premise.** iOS "Developer Mode" exists from iOS 16 onward [F]; iOS 15 has no such setting. What these iPhones have is that Xcode has "prepared them for development" (trust with the Mac and the developer disk image mounted). For this design the effect is the same, except for the tooling risk in [risk 2](#8-risks-assumptions-and-open-questions).

## Summary of decisions

| Topic | Decision | Main trade-off |
| --- | --- | --- |
| Roles | **iPhone 7 = master**, upper (eyes screen, camera for faces, microphone and speaker). **iPhone 6s = mouth screen**, lower and rotated 180° (camera optional in a later phase) | The 6s hardware is underused in exchange for a single echo to cancel and less heat |
| Perception | Face detection **on the iPhone 7 itself**; metadata leaves the phone, not video | Less model flexibility on the host in exchange for privacy, latency and bandwidth |
| Video (when needed) | **WebRTC** (H.264) published via WHIP to a media server on the Mac | More complexity than MJPEG in exchange for congestion control, low latency and a reusable standard |
| Audio | **Own channel** (PCM over WebSocket) with `AVAudioEngine` and voice processing, not WebRTC audio | Buffering and sync have to be built, but echo cancellation also covers the local sounds |
| Link | One WebSocket per phone; the app is the server and the bridge (Mac, later SBC) is the client | The phone advertises the service; the same design works over Wi-Fi and over USB |
| Kiosk | Guided Access on the bench; **supervised Single App Mode** on the robot | Supervision erases the device, but it survives restarts |
| Toolchain | Code written on the **MacBook Pro** (Xcode 27.2) under compatibility rules; the **iMac on macOS 15.8.3 with Xcode 26.3** makes the build that goes to the phones and debugs it. The **MacBook Pro** is the **host** at runtime (bridge, STT, LLM, TTS, ROS 2) and the iMac only builds; this reverses the 12/12/2026 decision and follows the host check of `phases.md` (H0). The iMac does not upgrade to macOS 27 | Two machines and a frozen toolchain, in exchange for the supported path with a debugger and no changes to either system |
| Signing | **Paid account** (decided): Ad Hoc or development profile with the two devices registered, renewed once a year | Annual renewal that needs a working iOS 15 toolchain, instead of eyes that stop opening every 7 days |
| Power | Charging controlled by the robot with hysteresis (40–80 %) and a thermal ladder in the app | More electronics in exchange for not keeping ten-year-old batteries hot at 100 % |

## 1. Role of each iPhone and physical placement

### Split of functions

| Function | iPhone 7 (master) | iPhone 6s (secondary) | Reason |
| --- | --- | --- | --- |
| Screen | Yes: draws the two eyes (upper phone) | Yes: draws the mouth (lower phone, rotated 180°) | This is the function that justifies two phones |
| Front camera | Yes: faces and people | Not in the MVP; optional in phase 4 as an auxiliary view | The 7 records 1080p with the front camera and encodes HEVC; the 6s stays at 720p and H.264 [F] |
| Microphone | Yes | **Off** | Echo cancellation only works with the microphone and speaker of the same device [F/?] |
| Speaker | Yes (stereo: bottom and earpiece) | **Muted** | If the 6s played sound, the 7 would pick it up as echo it cannot cancel |
| Local detection | Faces, audio level, battery, thermal | Battery, thermal | The 6s A9 is slower and its camera is worse |

**Trade-off.** Using both cameras would give a stereo baseline of ~142 mm [E] (diagonal: 121 mm in Y and 73 mm in Z, because the lower phone is rotated 180°; it was ~107 mm with the upright phones), but they are different sensors, with no trigger sync and going over Wi-Fi: they are not usable for reliable depth (already ruled out in `android-face.md`). The second camera adds heat, power draw and complexity for little value in the chosen use cases. Revisit if a use case needs to see to the sides.

### Mounting and orientation

Per [`multi-screen-head.md`](multi-screen-head.md) (convention: mm, Z up, +X robot front, +Y left):

- **Placement:** head, two arms of the spine, phones in **landscape**, stacked, screen facing +X, 6 mm between them. Screen plane at x ≈ 33 mm.
- **Side:** the **iPhone 7 is the upper phone** with its top edge toward +Y (robot's left), so its camera is at y ≈ +60.65 mm; the **iPhone 6s is the lower phone, rotated 180°**, so its camera (if ever enabled) is at y ≈ −60.65 mm. Fix the roles in the calibration; record the role, never the serial number.
- **Front camera (iPhone 7):** ~8.5 mm from the end of its top edge (from memory, **measure**), at z ≈ 359.65 mm above the floor and ~136 mm above the tilt axis (z = 224), 60.65 mm to the side of the axis [E].
- **Tilt:** ±20° (limit from the head document). With a 136 mm arm, the camera moves ~46 mm in X at 20° of tilt; this goes into the extrinsics (section 7).
- **Horizontal turn:** the head has a pan servo (±90°, see [`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn)). The camera is no longer fixed in yaw relative to the body: the navigation camera (B3) and the microphones of the body keep their own frame, and the head camera pose depends on both joints (see the transform chain).
- **Rear cameras:** they face the spine and are covered. Not used. [R] Do not open holes for them unless a use case appears.
- **Short ends:** the Lightning port, bottom speaker and Home button of each phone are now at a short end, uncovered (the iPhone 7 at −Y, the 6s at +Y). See `multi-screen-head.md`.
- **Mass:** the iPhone 6s weighs 143 g and measures 138.3 × 67.1 × 7.1 mm [F], versus 129 g and 6.9 mm for the iPhone 6. Head mass and servo torque are in `multi-screen-head.md`.

### Field of view

Apple does not publish the field of view of these front cameras [F]. The only published focal length is that of the iPhone 7 Plus front camera, ~32 mm equivalent; it is not confirmed that the iPhone 7 uses the same one [F].

With 32 mm equivalent [A], and the phone **in landscape** (the long side of the sensor is horizontal):

| Capture format | Horizontal FOV (long side) | Vertical FOV (short side) |
| --- | --- | --- |
| 16:9 (e.g. 1280 × 720) | ~57° [E] | ~34° [E] |
| 4:3 (e.g. 640 × 480) | ~57° [E] | ~44° [E] |

**Design consequence.** In landscape the horizontal field is wide (it was ~34–44° in portrait) and the vertical one is the narrow one. [R] Capture in **4:3** to gain ~10° vertically for free, and use the tilt (±20°) to keep faces in view: a standing adult 1.5 m away is ~39° above a camera at 0.36 m, which the tilt covers but a fixed camera would not. Let the body turn when the person leaves the frame sideways (threshold and hysteresis from `android-face.md`). Read the real value with `AVCaptureDevice.Format.videoFieldOfView` and measure it during calibration. *Trade-off:* at the same width, 4:3 gives fewer pixels per degree than 16:9, which is irrelevant for faces at 0.5–3 m.

## 2. Video pipeline

### Principle: pixels do not leave the phone unless needed

For the chosen use cases, the host does not need video. It needs to know **where the faces are**, to steer gaze and attention. [R] The iPhone 7 detects faces locally and sends only metadata (normalized box, tracking ID, face rotation, capture time).

Two local detectors, from lower to higher cost:

1. **`AVCaptureMetadataOutput` with type `.face`** [F]: detection done by the camera's image signal processor, with box, tracking ID, roll and yaw. Almost no CPU cost. [?] Confirm that the 7 front camera offers it in the chosen format.
2. **Vision framework** (`VNDetectFaceRectanglesRequest`, landmarks, tracking) [F]: richer, but it runs on CPU/GPU; the A10 has no Neural Engine [F]. Measure fps and temperature before using it continuously.

**Trade-offs for industrial Physical AI.** This is the same "where does compute run" decision as in any robot–edge architecture:

| | On the device (recommended) | On the host |
| --- | --- | --- |
| Gaze loop latency | Does not cross the network | Adds network, jitter buffer and decoding |
| Privacy | No image leaves the phone (principle 4) | There is video on the home network |
| Bandwidth and heat | Bytes per second; no encoder | 1–3 Mb/s continuous and an active encoder |
| Model flexibility | Limited to what runs on an A10 | Any model on the Mac |
| Debugging | Needs a preview mode | Everything is visible |

### Capture profiles

| Profile | Use | Resolution / fps | Codec | Bitrate |
| --- | --- | --- | --- | --- |
| **P · perception** (always, iPhone 7) | Faces on the phone; not encoded | 640 × 480 at 15 fps (4:3) [R] | — | — |
| **D · debug** (on demand) | See what the eye sees, tune calibration | 640 × 480 at 15 fps | Hardware H.264 | 0.8–1.5 Mb/s [E] |
| **H · host perception** (future) | Models that do not fit on the phone | 1280 × 960 at 15–30 fps, if the format exists [?] | H.264 | 2–4 Mb/s [E] |

H.264 and not HEVC: the 6s does not encode HEVC in hardware (it needs an A10) [F], and H.264 is the common codec of WebRTC and browsers. HEVC would only save bitrate, which is plentiful here.

Fixed camera settings [R]: format, fps (`activeVideoMin/MaxFrameDuration`), landscape orientation on the connection (upright for the robot), no mirroring in the data, stabilization off, and continuous exposure with a time cap to avoid blur. The front cameras of these models are fixed-focus [A], which favours stable intrinsics.

### Transport: comparison

| Option | What it would look like here | For | Against | Fit |
| --- | --- | --- | --- | --- |
| **WebRTC (WHIP → media server)** | The iPhone publishes with libwebrtc (prebuilt binaries supporting iOS 12 and later [F]) to a MediaMTX-type server on the Mac, which redistributes it over WebRTC to the browser and over RTSP to OpenCV/ROS | Low latency (UDP), congestion control, SRTP encryption, open standard; the host consumes RTSP without writing WebRTC code | Large binary, signaling (WHIP reduces it to one HTTP POST), more parts to maintain | **Recommended** for profiles D and H |
| **RTSP with the iPhone as server** | RTSP server inside the app | Direct consumption with `ffmpeg`/OpenCV | iOS has no built-in RTSP server; it would have to be written or depend on a poorly maintained library; no congestion control; with interleaved TCP it suffers head-of-line blocking | Not recommended |
| **SRT** | Streaming library (e.g. HaishinKit with SRT [?]) to the media server | Robust to losses, configurable latency (~120 ms by default) | Designed for video contribution, not interactivity; external dependency with a minimum iOS version still to verify | Alternative if WebRTC causes problems |
| **Custom H.264 over WebSocket** | VideoToolbox → NAL → WebSocket → decoder in Python | No dependencies, full control, you learn how a codec works | Jitter buffer, loss recovery and congestion have to be reinvented; TCP adds jitter | Good as an exercise, bad as a product |
| **MJPEG or occasional JPEGs over HTTP** | Individual JPEG frames | Trivial, viewable in the browser, each frame is independent | 3–6 Mb/s at 640 × 480 and 15 fps [E]; no congestion control | **MVP**: 1–2 JPEG/s in debug mode |

**Recommendation.** In the MVP, face metadata plus occasional JPEGs at 1–2 fps over the same WebSocket, in debug mode only. When continuous video is needed, WebRTC with WHIP to a media server on the Mac. *Why WebRTC and not RTSP:* RTSP describes sessions, but it does not solve congestion or NAT, and iOS has no native RTSP server. WebRTC is also what you would use for teleoperation in a real product, so it is the bet that transfers best. **Revisit** if the library drops iOS 15 support or if the phone gets too hot with the encoder running.

## 3. Bidirectional audio pipeline

### Capture

- **Session:** `AVAudioSession` in the `.playAndRecord` category, `.voiceChat` mode, `.defaultToSpeaker` option [F]. Without that option, audio goes to the earpiece, which can barely be heard.
- **Engine:** `AVAudioEngine` with `inputNode.setVoiceProcessingEnabled(true)` (iOS 13 and later [F]). It enables the system's acoustic echo cancellation (AEC), automatic gain control and noise suppression. The engine must be stopped when enabling it [F].
- **Output format to the host:** 16-bit PCM, 16 kHz, mono, in 20 ms frames (640 bytes) [R]. This is what a Whisper-type STT expects; it takes ~256 kb/s, trivial on a LAN, and avoids a codec. Opus only if it ever has to cross a low-bandwidth network.
- **Activation:** microphone **closed by default**; it opens with the "Talk" button on the body, as stated in [`phases.md`](../../platform/historical/phases.md). The app enforces a maximum open time (15 s [A]) even if the host does not close it, and shows the `listening` expression while listening. This way privacy does not depend on the host.
- **End of turn:** releasing the button marks the end, which removes the wait for the silence detector (see latency).

### Playback

- **Voice (TTS)** generated on the Mac and sent as PCM (22.05 or 24 kHz depending on the voice) in chunks; the app plays it with an `AVAudioPlayerNode` **in the same engine**.
- **Immediate game sounds** (principle 5): preloaded in the app and played with another `AVAudioPlayerNode` in the same engine, triggered by a local or robot event, without going through the host.
- **iPhone 6s:** always muted.

### Echo cancellation: the delicate point

1. **The echo reference is what plays through the voice processing engine.** There are signs that voice processing only cancels well what goes in and out through the same engine [?] (a single forum report). [R] Everything that plays in the head goes through a single `AVAudioEngine`. That is why WebRTC audio is **not** used: libwebrtc brings its own audio module, and mixing the local sounds into it is hard.
2. **Geometry.** The bottom speaker and the bottom microphone sit on the same short edge, at the −Y end of the head, and nothing covers them (the mouth plate that reflected sound to the microphone is gone). The sound leaves sideways, not toward the front. Measure the real echo return loss enhancement (ERLE) and the level in front of the robot.
3. **Convergence.** The canceller needs a short period before it suppresses well (more than 20 dB, according to an Apple engineer [F]). Start the engine when the app launches, not when "Talk" is pressed.
4. **Volume.** There are reports of lower volume with voice processing active [F, forum]. Measure the level in a room with the mode enabled, not with the bare speaker.
5. **Barge-in.** With AEC, the microphone can hear the person while the robot speaks. Control over the ducking of other audio only exists from iOS 17 [F], so it is not available on iOS 15.

**As built (piece 6, 16 December 2026; not yet run on a phone).** One `AVAudioEngine` carries the microphone, the voice and the local sounds, as above, with two differences from this section. (a) The engine does **not** start when the app launches: with voice processing the input hardware runs whenever the engine runs, even with no frame sent, so an always-on engine would keep the microphone hardware on and break "microphone closed at start-up". The engine starts on the first `mic.open`, `tts.begin` or `sound.play` and stops after 5 s idle; the cost is that the canceller starts cold and that the first sound after an idle period pays the engine start-up (to measure in piece 7; `AudioController(engineIdleStopMs: nil)` keeps it warm for the echo test). (b) Until the microphone permission is granted the engine runs without input, so a sound never shows the permission prompt. The ducking limit of point 5 is documented in [`HeadAudio`](../../../apps/head/HeadAudio/README.md#limits-of-ios-15).

**Plan B already planned** in [`bom.md`](../../platform/historical/bom.md): ReSpeaker XVF3800 (C1) with an external speaker (C2), which accepts the output audio as reference. The criterion to switch to it is in [phase 1](#9-app-robot-interface-and-phased-plan).

### Synchronization

Here "syncing with the video" does not mean lip sync of a broadcast (nobody watches the video). It means three things:

| What is synced | Why | Mechanism |
| --- | --- | --- |
| Mouth (iPhone 6s screen) with the voice playing on the iPhone 7 | The mouth is on a different phone from the one that plays the sound | The iPhone 7 reports the real playback start time (`tts.playout`) in the common clock; the bridge sends the iPhone 6s a `mouth.track` (level envelope) timed from that start |
| Blinking and gaze of both eyes | An offset of a few tens of ms is already noticeable [E] | Events with a future `at` in the common clock: each phone executes them on its next screen refresh |
| Faces and microphone audio | Knowing who is speaking (later) | Every audio frame and every face list carries its capture time in the common clock |

**Common clock.** The bridge is the master clock. Each phone does a four-timestamp exchange, NTP-style, every 10 s over the WebSocket itself, and estimates its offset. Target: ±5 ms over USB and ±10–20 ms over Wi-Fi [E]. Capture times are taken from the capture system clock (presentation timestamp of the `CMSampleBuffer`) and converted to the common clock.

**Trade-off of synchronized blinking.** Scheduling events with a fixed margin (e.g. 60 ms [A]) above the network jitter gives sync at the cost of latency. It is the same compromise as in any jitter buffer.

## 4. Latency

Four loops with different targets. All figures are [E] except the 300 ms target, which comes from `phases.md`.

### L1 · Sound reflex (stimulus → local sound). Target < 300 ms

| Segment | Over USB (variant T) | Over Wi-Fi |
| --- | --- | --- |
| Button and debounce on the ESP32 | 5–20 ms | 5–20 ms |
| Serial → SBC → bridge | 2–10 ms | 2–10 ms |
| Link to the iPhone | 1–5 ms | 3–50 ms (spikes of 100–300 ms with Wi-Fi power saving) |
| App → player node → speaker (buffer with voice processing) | 10–40 ms | 10–40 ms |
| **Total** | **~20–75 ms** | **~20–120 ms typical; p99 uncertain** |

**Dominated by:** Wi-Fi at its worst percentile. That is why the reflex should fire from the app itself when the stimulus is local, or go over USB in variant T.

### L2 · Gaze (face appears → the pupil follows it). Target < 150 ms p95 [A]

| Segment | Master eye (iPhone 7) | Secondary eye (6s) |
| --- | --- | --- |
| Wait for the next frame at 15 fps | 0–67 ms | same |
| Exposure, readout and ISP | 20–40 ms | same |
| Face detection (ISP metadata) | 5–30 ms | same |
| Logic and next screen refresh (60 Hz) | 5–20 ms | same |
| Event to the other eye with sync margin | — | +60 ms (fixed margin) |
| **Total** | **~30–160 ms** | **~90–220 ms** |

**Dominated by:** the capture cadence. Going to 30 fps cuts ~33 ms in the worst case at the cost of heat. If the eyes are synchronized, both wait for the margin, so the practical total is close to the 6s column.

### L3 · Conversation (end of turn → robot's first syllable). Target: measure; immediate local response < 300 ms

| Segment | Range |
| --- | --- |
| End of turn (button release; with a silence detector it would be +500–800 ms) | 0–40 ms |
| Network (last audio) | 5–30 ms |
| Local STT on the Mac | 300–800 ms |
| Local LLM: first token | 300–1500 ms |
| Completing the first sentence for the TTS | 300–800 ms |
| TTS: first audio | 100–300 ms |
| Network and playback buffer | 45–130 ms |
| **Total** | **~1.1–3.6 s** |

**Dominated by:** the model (first token plus first sentence), not the network. Mitigations: push-to-talk instead of a silence detector, streaming STT, sentence-level TTS, and an immediate sound or expression (L1) so the robot does not seem frozen.

### L4 · Debug video (glass to glass, profile D with WebRTC)

Capture 33–67 + encoding 5–15 + network 5–30 + jitter buffer 20–80 + decoding 5–10 + display 16–33 ≈ **85–235 ms**. Dominated by capture plus the jitter buffer. It is not on the critical path.

**Transferable lesson.** On a LAN, the network almost never dominates latency; the sensor cadence, the buffers added to absorb jitter and the model compute do. The network matters for its **tail** (p99), not its mean. This is useful to challenge any "we need edge because of latency" argument: first measure the full budget.

## 5. Power and thermal

### Facts and assumptions

- Batteries of ~1.7 Ah (6s) and ~2.0 Ah (7), from memory [A], about ten years old: capacity probably below 80 % and risk of swelling. *Settings > Battery > Battery Health* shows the maximum capacity [F].
- These models do **not** have an 80 % charge limit (it arrives with much newer models) [A]. The "optimized charging" of iOS 13 and later learns routines and does not help a phone that is always plugged in [A].
- iOS pauses charging if the phone is too hot or too cold [F]; Apple documents the "Charging On Hold" notice from iOS 16 onward, so the behaviour may differ on iOS 15 [?].
- Charging at 5 V; no USB-PD fast charging (it arrives with the iPhone 8) [A]. Without Apple's signaling voltages on the USB port's D+/D− lines, the phone may limit itself to ~500 mA (~2.5 W) [A], which may fall short of its consumption.
- Consumption in use, with screen, camera, detection and Wi-Fi: 2–4 W for the 7 and 1–2 W for the 6s, which only shows eyes [E]. **Measure.**

### Charging strategy [R]

| Option | For | Against |
| --- | --- | --- |
| Always plugged in (simplest) | Zero electronics | Old battery hot at 100 %: degradation and risk of swelling inside a closed head |
| **Hysteresis charging controlled by the robot** | The battery oscillates between 40 and 80 %; the robot knows the state | One charge switch per phone (MOSFET or load switch) on the 5 V board (C7 in `bom.md`), and logic on the SBC |
| Remove the battery and power directly | Removes the chemical risk | Not reliable: these phones expect a battery; it requires opening them. Ruled out |

How it works: the app reports the level (`UIDevice.batteryLevel`; it may come in 5 % steps [?]) and the charging state; the SBC cuts charging at 80 % and resumes it at 40 %. Until the SBC exists (Mac only), a normal charger and supervision.

[R] **Replace both batteries before mounting the head.** A new battery costs little compared with the risk of a swollen one inside a printed part [E]; monthly visual inspection anyway.

[R] 5 V supply with Apple charge signaling (or "auto-detect") on each output, and right-angle Lightning cables with printed plug clamps, as designed in [`head-cabling.md`](head-cabling.md).

### Thermal ladder in the app [R]

The app reads `ProcessInfo.thermalState` (iOS 11 and later [F]) and acts before the system does:

| State | Action |
| --- | --- |
| `nominal` | Normal profile |
| `fair` | Lower capture to 10 fps, brightness −20 % |
| `serious` | Stop D/H video, detection at 5 fps, ask the robot to cut charging |
| `critical` | Eyes only at minimum brightness; camera off; notify the host of "degraded head" |

Lowering brightness is the cheapest lever: on a phone with the screen always on, the backlight is one of the largest consumers [A]. Mechanical design: an air gap between the back of the phone and the spine, vents in the rails, and PETG or ASA (already in `android-face.md`).

## 6. iOS system configuration

### Development tooling

Status: **solved with the iMac** (see the decision below). The analysis of the MacBook Pro is kept because it explains why. The current state of machines, phones and accounts, with the rules for app tasks, is kept in the private development setup note (local, ignored by Git).

The main development Mac is a **MacBook Pro 2021 with M1 Pro** running **macOS 27.2.1 with Xcode 27.2**, with no external SSD. With this setup, the normal path does not work:

| Fact | Source |
| --- | --- |
| Xcode 27.x debugs on devices only with iOS 17 or later; an iOS 16 device does not even show up | Xcode 27.1 release notes and forum [F] |
| Xcode 26.x debugs on devices running iOS 15 or later | Xcode 26.5 release notes [F] |
| Xcode 26.6 requires macOS 26.2–26.x and is not supported on macOS 27 | Apple compatibility table cited in forums [F, not read directly] |
| Xcode 27 keeps iOS 15 as its minimum deployment target, so it builds for iOS 15 even though it does not debug it | Forums and secondary sources [F/?] |
| An app built with Xcode 27 with an iOS 15 target **crashed at launch on iOS 16** (missing Swift runtime symbol); unresolved in the thread | Forum, one report [F] |

**Consequence.** Xcode 27.2 will not install or debug on these iPhones, and an Xcode 27 build may not even launch on iOS 15.

**What this Mac allows.** The 2021 MacBook Pro with M1 Pro shipped with macOS 12 Monterey and is on Apple's list of Macs compatible with macOS Tahoe 26 [F], so the hardware can run macOS 26 natively or in a virtual machine. The obstacles are elsewhere: there is no external SSD, and in tests on macOS 27.2 the Tahoe installer launched from a bootable installer disk was reported as damaged and could not be used [F, one tester].

**Decision: the iMac is the iOS 15 build station (option C).** I also have an **iMac on macOS Sequoia 15.8.3**. Xcode 26.0 to 26.3 run on macOS Sequoia 15.6 or later [F], and Xcode 26.x debugs on devices with iOS 15 or later [F]. So **Xcode 26.3 on the iMac** installs, runs and debugs on both iPhones with no system changes. Xcode 16.4 (Sequoia 15.3 or later, iOS 15–18 devices [F]) is the fallback if 26.3 gives trouble.

| Item | Decision |
| --- | --- |
| Head app (Swift) | Final build, signing, install and debugging on the **iMac** with Xcode 26.3 (project created there, classic format) |
| Editing and first compile | On the **MacBook Pro** with Xcode 27.2, keeping the project in the classic format and Swift 6.2 (rules in the private development setup note); builds made there never go to the phones |
| Bridge, STT, LLM, TTS, ROS 2 at runtime | On the **MacBook Pro** (host). The iMac (8 GB of RAM, Intel) only builds and installs the app; it was proposed as host on 12/12/2026 and discarded on 21/12/2026 |
| Source code | Same Git repository on both Macs; the Xcode project must open in 26.3, so do not adopt Xcode 27-only features in it |
| iMac macOS | **Stay on macOS 15 or 26**. Turn off automatic macOS updates on the iMac: an upgrade to macOS 27 would bring Xcode 27, which cannot debug iOS 15, and Xcode 26.x is not supported on macOS 27 [F] |
| Kiosk and supervision | Apple Configurator on the iMac (2.20 runs on macOS 15.7 or later [F]) |

*Trade-off:* two machines and a frozen toolchain on the iMac, in exchange for the supported path with a debugger, without touching the MacBook Pro's disk. Known hiccup: an iPhone 7 on iOS 15.8.3 showed "iPhone is busy" with Xcode 16.1 [F, forum]; it usually means Xcode is still preparing the device, so wait and reconnect before assuming a fault [A].

Options B, V and A below are kept only as **fallbacks** in case the iMac is lost or retired:

| Option | How | For | Against |
| --- | --- | --- | --- |
| **C · iMac on macOS 15.8.3 + Xcode 26.3** [R, chosen] | See above | Supported path with a debugger; no system changes; also covers the yearly renewal | Needs the iMac to stay on macOS 15 or 26 |
| B · Xcode 27 build + Ad Hoc install | Build with Xcode 27.2 (iOS 15 target), export an Ad Hoc `.ipa` with both devices in the profile, install with Apple Configurator (2.20, macOS 15.7 or later [F]) or `ideviceinstaller` (Homebrew) | No system changes; stays on the main toolchain; half a day to test | No debugger; the reported launch crash on iOS < 17 may kill it [F]; iOS 15 support of both installers not verified [?] |
| B2 · Same, minimal Objective-C app | If the Swift app crashes at launch, repeat with an empty Objective-C app to see whether the problem is the Swift runtime | Isolates the cause in an hour | If only Objective-C works, the whole app would have to be written in it: possible, but slower and less transferable [?] |
| V · macOS 26 virtual machine + Xcode 26.6 | macOS Tahoe 26 guest (Apple's Virtualization framework, for example via UTM or VirtualBuddy) on the internal SSD; Xcode 26.6 downloaded as a file from Apple's developer site, so the guest does not need the App Store | Debugger and a builder known to work with iOS 15; no reboot; the main system is untouched; the most reliable way to run an older macOS according to Eclectic Light [F]; easy to snapshot and keep for the yearly renewal | **Unknown whether an iPhone can be passed through by USB to a macOS guest on macOS 27** [?]: macOS 27 adds USB support for virtual machines, but Apple presents it for accessories such as drives. Takes ~80–100 GB of internal disk [E] |
| A · macOS 26 on a second internal volume | New APFS volume on the internal SSD with Tahoe 26.x; install from a bootable installer on a **USB stick of 32 GB or more** formatted HFS+ (an SSD is not needed for the installer) [F] | Native speed; debugger | Several boot systems on the internal SSD are discouraged [F]; the macOS 27.2 installer problem above may block it, possibly until 27.3 [F]; rebooting to switch; risk to the main disk, so a full backup comes first |
| D · Web app in Safari | Described below | No signing or Xcode | Loses Vision, AEC control, battery and thermal data |

[R] **Phase 0 uses option C.** Options B and V are not tested now; test them only if the iMac stops being available.

**Logs beyond the debugger.** Even with a debugger on the iMac, the head will spend most of its life away from Xcode, inside a closed head. The telemetry channel of section 9 therefore includes a `log` message (level, subsystem, text) and an on-device ring buffer that the bridge can request.

### Signing and expiry

Decided: **paid Apple Developer Program**.

| Item | Value |
| --- | --- |
| Distribution method | Development profile on the bench (iMac, Xcode 26.3); Ad Hoc for the mounted robot |
| Devices | The two iPhones registered in the developer portal (quota: 100 iPhones per membership year [F]). Their UDIDs live only in the portal, **never in this repository** |
| Profile expiry | About a year [F, Apple DTS in forum]; check the real date in the portal |
| Signing certificate | Also annual [A]; when it expires, the app stops opening |
| Cost | 99 USD/year (verify the current price in euros) |

[R] Put the renewal date in the calendar a month ahead and rebuild on the iMac with Xcode 26.3 (keep it on macOS 15 or 26 until then). The app's `hello` includes the expiry date of the embedded profile so the host warns from 30 days before. Reinstalling over the network is possible after pairing by cable [A], which avoids taking the head apart.

### System settings [R]

| Setting | Value | Why |
| --- | --- | --- |
| Apple Account on the phone | None; *Find My* off | No activation lock; signing lives on the Mac |
| Automatic updates | Off | They are already on the latest available version; avoid restarts |
| Auto-Lock | Never (and `isIdleTimerDisabled` in the app) | The camera only works with the app in the foreground [A] |
| Brightness | Manual, fixed; Auto-Brightness off (*Accessibility > Display*) | Predictable and less heat; the app adjusts it |
| Night Shift | Off | Stable eye colour |
| "Do Not Disturb" Focus | Always on; notifications off | Nothing over the eyes |
| Siri and "Hey Siri" | Off | They compete for the microphone |
| Control Center in apps | Off | Fewer escapes |
| Low Power Mode | Off | It changes performance and behaviour [A] |
| Bluetooth and location | Off | Not used |
| Passcode | None on the bench; decide before mounting | The "Trust This Computer" dialog requires unlocking |
| Analytics and diagnostics | Off | Privacy |

### App permissions (Info.plist)

- `NSCameraUsageDescription`, `NSMicrophoneUsageDescription`.
- `NSLocalNetworkUsageDescription` and `NSBonjourServices` (local network, iOS 14 and later [F]). The dialog appears once; accept it before enabling the kiosk.
- `NSAppTransportSecurity > NSAllowsLocalNetworking` for `ws://` on the LAN [A].
- `UIRequiresPersistentWiFi = YES` so iOS does not turn Wi-Fi off while the app is open [A].
- `UIRequiresFullScreen`, hidden status bar, orientation fixed to landscape: `landscapeRight` on the iPhone 7 and `landscapeLeft` on the 6s (rotated 180°), chosen by role.
- No background modes: the app always lives in the foreground thanks to the kiosk.

### Kiosk mode

| Option | Survives a restart | Escape | Cost | When |
| --- | --- | --- | --- | --- |
| **Guided Access** (triple-click Home, with passcode) | No: it must be re-enabled after a restart [A] | Triple-click Home, which sits at a short end of the phone and is reachable | None | Bench and first tests |
| **Single App Mode** (Apple Configurator, supervised device) | **Yes**: the app reopens after a restart [F] | Only from Configurator | Supervising **erases** the device; updating the app requires leaving the mode | Mounted robot |
| Autonomous Single App Mode (MDM) | Yes | The app decides | Requires an MDM | Overkill here |

There are reports of Guided Access becoming unresponsive after days of use and of freezes when updating an app with the mode active [F, forums]. [R] Supervise with Apple Configurator before mounting and use Single App Mode; this also removes any need to press Home on the robot. Plan a periodic restart (weekly [A]) from Configurator with the phone connected to the Mac; cutting the charge does not restart the phone, and I have not verified that the robot can restart it on its own [?].

The step-by-step procedure (supervision, Single App Mode, maintenance windows, recovery and renewal) is in [`head-kiosk-runbook.md`](../../software/head-kiosk-runbook.md).

**Pairing conflict with variant T (12 December 2026).** The supervision option "Allow devices to pair with other computers" can only be changed by erasing the phone again [F]. If it is off, the onboard SBC (Linux, `usbmuxd`) probably cannot pair, which breaks the USB link of phase 5 [?]. [R] Leave it **on**, pair the iMac and the SBC before starting Single App Mode, and rely on touch being disabled in Single App Mode to block new "Trust" prompts; verify on the bench that an unknown Mac cannot pair [?]. Administration also needs a data path from each phone to the iMac without opening the head: the runbook proposes a service lid in the body where each phone's USB plug can be moved from the power board to the iMac.

### Network

My decision: home Wi-Fi. Risks and mitigations [R]:

- **Dedicated SSID on the home router** (not the guest network, which usually isolates clients and breaks Bonjour), on 5 GHz (both phones are 802.11ac [F]). It separates the robot from the other devices and reduces interference.
- **iOS 15 without recent security updates** [?]: treat the phones as untrusted devices; no browser, no accounts, and on their own segment if the router allows it.
- **Discovery via Bonjour**, no fixed IPs in the code or in the repository.
- **Wi-Fi power saving:** it causes latency spikes. A heartbeat every 200 ms keeps the radio awake at the cost of some power [A]; measure with and without it.
- **Variant T:** **USB** link between the SBC and each iPhone through `usbmuxd` (TCP tunnel over the Lightning cable, as the PeerTalk library does) [A, verify on iOS 15 with the current libimobiledevice version]. USB tethering requires a data plan [A] and does not help. It requires pairing once ("Trust"). **Open risk:** data and fast charging on the same Lightning cable are not verified together, and the Pi Zero 2 W has one USB data port (hub and OTG adapter needed); see [`head-cabling.md`](head-cabling.md#data-and-charging-on-one-cable).

### Alternative assessed: web app in Safari

Safari on iOS 15 gives access to the camera and microphone through `getUserMedia` with WebRTC echo cancellation [A]. *For:* no signing or expiry, no Xcode. *Against:* it requires HTTPS on the LAN (own certificate installed on the phone), there is no Vision or ISP face detection (a WebAssembly model would be needed on an A9/A10), no reliable access to thermal or battery state, and Safari may ask for permissions again. [R] Native app; the web stays as option D if options A, B and C all fail.

## 7. Camera calibration and extrinsics relative to the robot

### Intrinsics (iPhone 7; also the 6s if its camera is enabled)

1. Fix the exact capture format (4:3, 640 × 480, landscape upright for the robot, no mirroring, fixed stabilization and zoom). Any format change invalidates the calibration.
2. Calibrate with a ChArUco board and OpenCV: 30–50 images covering edges and corners, at 0.3–1.5 m. Target: reprojection error < 0.5 px [A].
3. Compare with the intrinsic matrix that iOS can deliver per frame (`isCameraIntrinsicMatrixDeliveryEnabled`) if the front camera supports it [?]; record `videoFieldOfView`.
4. Store by **role** (`eyes`, `mouth`) and format, never by device identifier.

### Transform chain (ROS REP 103/105 convention)

```text
base_link
 └─ head_pan_joint       revolute about Z, at (0, 0, 224) mm; ±90°
     └─ head_tilt_joint  revolute about Y, at (0, 0, 224) mm; ±20°; servo angle
         └─ head_link
             ├─ eyes_screen      upper phone, screen plane x ≈ 33.35 mm, z ≈ 359.65
             │   └─ eyes_camera_optical   at y ≈ +60.65 mm; z forward, x right, y down
             └─ mouth_screen     lower phone (rotated 180°), z ≈ 286.55
                 └─ mouth_camera_optical  at y ≈ −60.65 mm (only if the camera is enabled)
```

Both joint angles come from the servo commands (no encoders: hobby servos). Calibrate both zero offsets with the hand-eye procedure, with the head at pan 0 and at two or three other pan angles; with pan ≠ 0 the camera sits 60.65 mm off the axis, so the camera moves on an arc of that radius.

Nominal values from the CAD in `multi-screen-head.md`; the camera position inside the phone is measured on the real unit.

### Measured extrinsics

1. Floor jig with an AprilTag board at a known pose relative to `base_link`.
2. For 5 tilt angles (−20° to +20°) at each of 3 pan angles (−45°, 0°, +45°), capture the board and estimate its pose in the camera.
3. Solve the `head_link → camera_optical` transform and the two joint zero offsets by least squares with the servo angles (a hand-eye-type problem with two degrees of freedom).
4. Target: < 1° rotation and < 5 mm translation [A].
5. **Recalibrate after reseating a phone:** with 0.2 mm of clearance per side in the rails, each mounting moves the camera. A quick check (one capture of the board) is enough if the error is within target.

### Other calibrations

- **Screen ↔ head:** for the drawn eyes to "look" at the person, the position of each pixel in `head_link` must be known (active area 104 × 58.5 mm in landscape, 1334 × 750 px [F]). The camera sits 60.65 mm to the side of the eyes, so the conversion from a face direction to a pupil position includes that offset.
- **Time:** with an external camera or a mirror in front of the head, measure the delay between the `tts.playout` start on the iPhone 7 and the mouth movement on the 6s. This gives the real end-to-end latency of `mouth.track` and validates the common clock.
- **Audio:** speaker level at 1 m and ERLE with voice processing active.

## 8. Risks, assumptions and open questions

### Risks (by impact)

| # | Risk | Impact | Likelihood | Mitigation |
| --- | --- | --- | --- | --- |
| 1 | **Ten-year-old battery swelling or overheating** inside a printed head, always plugged in | Safety (fire), damage to the part | Medium | Replace batteries, 40–80 % charging, thermal ladder, monthly inspection |
| 2 | **Tooling:** Xcode 27.2 does not install or debug on iOS 15, Xcode 26.6 does not run on macOS 27.2.1, and Xcode 27 builds may crash at launch on iOS < 17 | Blocks everything | **Low** now: avoided by building on the iMac (macOS 15.8.3, Xcode 26.3). Comes back if the iMac upgrades to macOS 27 or is retired | Automatic macOS updates off on the iMac; fallbacks B, V and A documented in section 6 |
| 3 | **Insufficient echo cancellation or low volume** with microphone and speaker on the same short edge, facing sideways | Use case no. 1 fails | Medium | Measure ERLE and level in phase 1; plan B XVF3800 + speaker |
| 4 | **Yearly signing expiry** (paid account) and loss of the iOS 15 toolchain by then | Eyes off until rebuilt | Low if planned | Calendar reminder, expiry warning in `hello`, keep the iOS 15 toolchain (virtual machine or volume) working |
| 5 | **Narrow vertical field** in landscape (~44° at 4:3; the horizontal one is ~57°) | Loses tall people close to the robot | Medium | 4:3, tilt ±20°, head pan ±90°, body turn only beyond the head's range with hysteresis, measure the real FOV |
| 6 | **Home Wi-Fi jitter** and Bonjour failures | Eyes out of sync, slow reflexes | Medium | Dedicated 5 GHz SSID, heartbeat, USB in variant T |
| 7 | **Thermal throttling** with continuous camera and screen | Lower fps; charging paused | Medium | Thermal ladder, brightness, ventilation |
| 8 | **Fragile kiosk** (Guided Access after days) | Eyes leave the app | Medium | Supervision and Single App Mode before mounting |
| 9 | **Libraries dropping iOS 15** (WebRTC, others) | Blocks the phase 4 video | Low in the short term | Pin the version; the MVP does not depend on them |
| 9b | **iPhone 6s cannot be released** (Apple Account cannot be signed out; Activation Lock after erasing if Find My is on) | Mouth screen missing | Unknown until the cause is found | Only legitimate routes: Screen Time passcode, removing a management profile, or the account owner removing the device. If it cannot be released, do not use it: head with one phone (the eyes) and the mouth on another screen, or an LED matrix as the earlier design had |
| 10 | **Mass** +14 g from the 6s and cables | Servo torque and centre of mass | Low | Recalculate in `multi-screen-head.md` |

### Assumptions

- The iPhone 7 front camera is ~32 mm equivalent, like the 7 Plus one.
- ISP face detection is available on the front camera with the chosen 4:3 format.
- `AVAudioEngine` voice processing on iOS 15 cancels everything that plays through the same engine.
- `usbmuxd` on Linux lets the SBC open TCP to the app over the cable.
- The power and latency figures in the tables, until measured.

### Open questions

1. Can the devices be configured for account-free operation?
2. Does the iMac have ~50 GB [E] free for Xcode 26.3 and the iOS 15 device support files?
3. What battery health do the two phones report? Will they be replaced?
4. Does the router allow a dedicated SSID without client isolation and with mDNS?
5. Is microphone activation button-only, or is a wake word wanted later? (This changes privacy, power and latency.)
6. Is a browser video view needed for debugging from the start, or are occasional JPEGs enough?

## 9. App-robot interface and phased plan

### Topology

```text
              Wi-Fi (MVP)  /  USB-usbmux (variant T)
 iPhone 7 (master) ──┐
   WebSocket server  ├──►  head_bridge (Mac now; SBC later)  ──►  ROS 2 / agent
 iPhone 6s (eye)    ─┘      client, master clock, validates commands
   WebSocket server

 iPhone 7 ── WHIP (phase 4) ──► media server on the Mac ──► RTSP to OpenCV / WebRTC to the browser
```

**Why the app is the server.** The phone advertises `_robohead._tcp` over Bonjour with its role; the bridge connects. This way the same code works over Wi-Fi and over USB (with `usbmuxd` the host always initiates the connection). *Trade-off:* the phone listens on the network, so the network segment matters more (see section 6).

### Messages

**The normative specification is [`head-protocol.md`](../../software/head-protocol.md)**, with its JSON Schema [`head-protocol.schema.json`](../../software/head-protocol.schema.json): units, ranges, sequences, timeouts, error codes and versioning. This section is the overview; where they differ, the specification wins.

Envelope: JSON in text frames; audio and images in binary frames.

```json
{ "v": 1, "type": "expression.set", "seq": 42, "t": 1234567890,
  "body": { "name": "happy", "at": 1234567950 } }
```

`t` and `at` in milliseconds of the common clock (the bridge's).

| Direction | Type | Content |
| --- | --- | --- |
| robot → app | `hello.ack` | Assigned role, capture profile, parameters |
| robot → app | `expression.set` | Expression name (`happy`, `sad`… from `multi-screen-head.md`) and `at` |
| robot → app | `gaze.set` | Gaze direction in `head_link` (yaw, pitch) and `at` |
| robot → app | `blink` | `at` |
| robot → app | `mic.open` / `mic.close` | Session ID; the app enforces the maximum |
| robot → app | `sound.play` | ID of a preloaded sound and `at` |
| robot → app | `tts.begin` / `tts.end` | Utterance ID, PCM format; the audio goes in binary frames |
| robot → app | `video.config` | Mode (`off`, `snapshot`, `webrtc`) |
| robot → app | `clock.ping` | Bridge timestamp |
| robot → app | `safe_state` | Neutral eyes, microphone closed, camera off |
| app → robot | `hello` | Role, app and iOS version, capabilities, signing profile expiry |
| app → robot | `heartbeat` (1 Hz) | Battery, charging state, thermal state, fps, microphone open or not |
| app → robot | `faces` (≤ 15 Hz) | `t_capture`, list of faces: normalized box, tracking ID, yaw and roll |
| app → robot | `tts.playout` | Utterance ID and real playback start and end times |
| app → robot | `clock.pong` | The four timestamps |
| app → robot | `error` | Code and text |

The specification adds `ack`, `clock.set`, `mic.closed`, `tts.cancel`, `log.request` and `log.dump`, and the `neutral` expression.

Binary frames: 17-byte little-endian header (`kind` u8: 1 mic PCM, 2 TTS PCM, 3 JPEG; `stream` u32 with the microphone session or utterance; `seq` u32; `t_us` u64) plus payload. Microphone: PCM s16le, 16 kHz, mono, 20 ms.

**Safety and privacy rules**

- The app **never** requests motion. If the person leaves the frame, the app only publishes `faces`; the agent proposes a turn and the controller validates it (principle 2).
- No bridge for 3 s: the app switches to `safe_state` on its own (microphone closed, `sleepy` eyes), but keeps the local sounds.
- Video and JPEG off by default; nothing is stored on disk or on the host.
- `v` field and capability list in `hello` for versioning without breaking.

**In ROS 2** (when it arrives): `head_bridge` publishes `/head/faces` (`vision_msgs/Detection2DArray`), `/head/status` and `/audio/mic`, and offers a `say` action and `set_expression` and `set_gaze` services. The agent still sees only `say`, `sound` and `stop` (narrow API from `custom-base.md`).

### Phased plan

Mapping to [`phases.md`](../../platform/historical/phases.md): phases 0–2 here are **track H** (H0–H2), a parallel track that can be done now on the bench, without purchases or a robot, as the "do not buy before measuring" principle requires. Phases 3–5 here fit in project phase 4 (mounted head and voice) and later. Where this document says "phase 1" for the echo test, the project calls it the H1 echo test.

| Phase | Outcome | Acceptance criterion (verifiable) |
| --- | --- | --- |
| **0 · Tooling** (½ day) | Prerequisite: iPhone 6s signed out of its earlier Apple Account (already on iOS 15.8.8; phase 0 can start with the iPhone 7 alone). Xcode 26.3 on the iMac; empty Swift app, iOS 15 target, installed, opened and stopped at a breakpoint on both phones; the project also opens on the MacBook Pro for code review | It opens after unplugging the cable and after a phone restart; a breakpoint is hit on each phone; the profile expiry is recorded. No phase 1 work until this passes |
| **1 · MVP "the eye that listens"** (iPhone 7, on the bench) | Full-screen eye that follows faces locally; microphone on a Mac key; PCM echo or real STT on the Mac; TTS back; heartbeat | (a) The pupil follows a face with < 150 ms p95, measured by filming at 240 fps with another phone. (b) Local sound < 300 ms after the event. (c) With the robot speaking and the microphone open, the STT does not transcribe its own voice in a 5-minute test (if it does, switch to plan B). (d) 2 h plugged in without `thermalState ≥ serious` or crashes. (e) Reconnection < 5 s after cutting Wi-Fi |
| **2 · Two eyes** (adds the 6s) | Blinking and gaze synchronized with the common clock | Blink offset ≤ 1 frame (16.7 ms) in 240 fps video, over 50 repetitions over Wi-Fi |
| **3 · Mounted head** | Phones in the printed part, supervised in Single App Mode; intrinsic and extrinsic calibration; `head_bridge` in ROS 2 on the Mac | Phone restart → the app comes back on its own. Extrinsic error within target. 8 h in a row without intervention |
| **4 · Debug video** | WHIP to a media server on the Mac; browser view and RTSP in OpenCV | Glass to glass < 250 ms p95; off by default |
| **5 · Variant T** | Onboard SBC; USB link through `usbmuxd`; hysteresis charging | L1 reflex < 100 ms p95 over USB; battery between 40 and 80 % for 48 h |

## Applicability to industrial Physical AI

- **Latency budget per loop.** Separating reflex, gaze, conversation and video, with different targets, avoids discussing "latency" in the abstract. The network rarely dominates; the model or the sensor does. Useful to assess any edge compute argument.
- **On-device versus host compute.** Sending metadata instead of video improves privacy, latency and bandwidth at the same time; the price is model flexibility. It is the same axis as data sovereignty versus compute capacity.
- **Device lifecycle.** Expiring signatures, tools that drop old versions and kiosks that degrade are the home-scale equivalent of identity, fleet management and dependence on the manufacturer's SDK.
- **Toolchain island.** When the vendor's current tools drop your hardware, you keep a pinned, isolated toolchain only for that hardware and budget its upkeep. Robot fleets with an OEM SDK pinned to an older version face the same cost, so ask suppliers how long each SDK version stays supported.
- **Best-effort network.** A home Wi-Fi shows why the jitter tail matters and why critical loops are moved to deterministic links.

## Pending outside this document

Done on 12 December 2026:

- [`multi-screen-head.md`](multi-screen-head.md), [`bom.md`](../../platform/historical/bom.md) and [`android-face.md`](android-face.md) updated from iPhone 6 to iPhone 6s (mass, thickness, torque, roles, kiosk decision).
- C7 in `bom.md` includes the per-phone charge switch and Apple charge signaling.
- Protocol specified in [`head-protocol.md`](../../software/head-protocol.md) and [`head-protocol.schema.json`](../../software/head-protocol.schema.json).

Still pending: set the measured phone dimensions in the render script and regenerate the renders (see `multi-screen-head.md`).

## Sources

- Apple Developer Forums, Xcode 26 requirements and deployment: [thread 799576](https://developer.apple.com/forums/thread/799576), [thread 805506](https://developer.apple.com/forums/thread/805506).
- [Xcode 26.5 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26_5-release-notes) (debugging on iOS 15 or later).
- [Xcode 27.1 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_1-release-notes) and [thread 852639](https://developer.apple.com/forums/thread/852639) (iOS 17 or later; Xcode 26.6 with macOS 26.2).
- [Xcode 26 on macOS 27](https://developer.apple.com/forums/thread/831716) and [Xcode requirements](https://developer.apple.com/support/xcode/).
- [Xcode 27 build crashing at launch on iOS 16](https://developer.apple.com/forums/thread/847531) and [Xcode 27 minimum deployment target](https://macos-tahoe.com/blog/xcode-27-minimum-deployment-target-macos-12-ios-15-build-error-fix-2026/).
- [Latest Xcode versions](https://developer.apple.com/xcode/system-requirements) (Xcode 26.0–26.3 on macOS Sequoia 15.6 or later; Xcode 16.4 on 15.3 or later), [Xcode 26 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26-release-notes), [Xcode 16 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-16-release-notes) and ["iPhone is busy" with an iPhone 7 on iOS 15.8.3](https://developer.apple.com/forums/thread/767515).
- [macOS Tahoe compatible computers](https://support.apple.com/en-mz/122867) (includes MacBook Pro 2021 with M1 Pro).
- [Use more than one version of macOS on a Mac](https://support.apple.com/en-mide/118282), [Eclectic Light: dual boot an Apple silicon Mac](https://eclecticlight.co/2026/04/14/dual-boot-an-apple-silicon-mac-in-sequoia-or-tahoe/) and [install an older macOS on Apple silicon](https://eclecticlight.co/2026/11/06/install-an-older-version-of-macos-on-an-apple-silicon-mac/).
- [Apple Configurator on the Mac App Store](https://apps.apple.com/app/id1037126344) (2.20, macOS 15.7 or later) and [ideviceinstaller in Homebrew](https://formulae.brew.sh/formula/ideviceinstaller).
- [Apple Developer: devices overview](https://developer.apple.com/help/account/devices/devices-overview) (100 devices per family per year) and [Ad Hoc versus debugging validity](https://developer.apple.com/forums/thread/823069).
- [WWDC26 session 224, USB devices in virtual machines](https://developer.apple.com/videos/play/wwdc2026/224/) and [USB passthrough to a VZVirtualMachine](https://developer.apple.com/forums/thread/741785).
- [Apple Developer membership comparison](https://developer.apple.com/support/compare-memberships) (7 days, 3 apps) and [Expo guide](https://expo.dev/blog/apple-developer-program-explained-free-vs-paid).
- [Apple Configurator: Single App Mode](https://support.apple.com/guide/apple-configurator-mac/cadbf9c172) and Guided Access forum threads: [thread 782542](https://developer.apple.com/forums/thread/782542), [thread 703177](https://developer.apple.com/forums/thread/703177).
- [WWDC19 session 510, AVAudioEngine and voice processing](https://developer.apple.com/videos/play/wwdc2019/510/); AEC forum threads: [thread 829771](https://developer.apple.com/forums/thread/829771), [thread 721535](https://developer.apple.com/forums/thread/721535).
- [If your iPhone gets too hot or too cold](https://support.apple.com/118431) and [Charging On Hold](https://support.apple.com/104949).
- [HEVC in iOS 11 and the A10 requirement](https://www.macrumors.com/guide/hevc-video-macos-high-sierra-ios-11/); [Apple HEIF/HEVC support](https://support.apple.com/en-in/116944).
- Front cameras: [EveryMac, iPhone 6 / 6s / 7](https://everymac.com/iphone-faq/differences-between-iphone-6-iphone-6s-iphone-7.html), [DPReview, iPhone 7 Plus](https://www.dpreview.com/reviews/iphone-7-plus-camera/2).
- [Prebuilt WebRTC for iOS (stasel)](https://github.com/stasel/WebRTC).
- [libimobiledevice / ideviceinstaller](https://github.com/libimobiledevice/ideviceinstaller).
