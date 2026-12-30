# Robot face: a recycled Android as the head

> **Historical — 24 Dec 2026.** Earlier alternative, not the selected fixed two-iPhone face. See [the current project direction](../../../README.md).

## TL;DR

Historical recycled-Android face proposal assessed kiosk, networking, sensors and multi-screen alternatives; the selected design instead reuses two iPhones.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Status: preliminary design, **not tested on hardware**. Date: 11 December 2026. **Note of 12 December 2026:** the head now uses two iPhones (iPhone 7 and iPhone 6s), designed in [`iphone-head-sensors.md`](iphone-head-sensors.md); this document remains the reference for the Android alternative and for the general criteria. Complements [`playbook-screen.md`](../../decisions/historical/playbook-screen.md). Context: [`custom-base.md`](../../platform/historical/custom-base.md) (block C) and [`bom.md`](../../platform/historical/bom.md) (C1, C2, C3).

**Note of 23 December 2026.** The first version has no pan servo, so the original decision below (pan done by the base, tilt only on the head) applies again for now; the pan servo of [`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn) is a later option (`v1-scope.md` (23 Dec scope, pending publication)).

## Decision

Use a **recycled Android phone** as the complete head: screen, microphone with echo cancellation, speaker and front camera. **Kotlin** app with a WebView and **Lock Task Mode**. The PlayBook stays only as a screen or is discarded (no `getUserMedia`).

## Division of functions

| Function | Where | Note |
| --- | --- | --- |
| Screen, animated face | Android | Local WebView in the app |
| Microphone and speaker | Android | All audio goes through the phone to keep an echo reference. If a body speaker also plays, the phone cannot cancel it |
| Face camera | Android | People detection. It moves with the servos |
| Navigation camera | Body (USB, B3) | AprilTag and close-range perception |
| XVF3800 and external speaker (C1, C2) | Do not buy | Until the iPhone 7 audio is tested (volume, echo); only if it proves insufficient. Verify |

Fix `materials.md`, which already drew the phone camera as the robot camera.

## Link with the robot (principle 5)

The immediate sound response must not depend on the WLAN. Options:

1. The app reacts to the sound stimulus on its own (local).
2. Wired link: *USB tethering* or `adb reverse`, no WLAN. It needs a powered hub if charging and data share the same cable.

The face receives commands from the robot over rosbridge/WebSocket.

## Kiosk mode

1. **Lock Task Mode** with the app as *device owner*: `adb shell dpm set-device-owner <package>/<receiver>`.
2. App as launcher (HOME intent), automatic start at power-on and immersive mode.
3. Settings: keep the screen on while charging, no lock, no notifications or updates.
4. Physical buttons: they cannot be fully disabled without root. Cover them in the 3D-printed shell.

### Requirements to set *device owner*

- The device **must have no accounts** configured (neither Google nor manufacturer) when running the command. The usual approach is to factory reset and skip the account in the setup wizard.
- USB debugging enabled. Some manufacturers (for example Xiaomi) also require enabling security debugging. Verify per model.
- Some models with manufacturer skins reject the command. This only shows up when testing.

### Resetting an owned device

It is normally possible, with these caveats:

- **Factory reset protection (FRP):** if the phone has a Google account and is reset from recovery without removing it first, it asks for that account at boot. Remove the account before resetting, or keep its credentials.
- **Carrier-locked or managed (MDM) devices:** if one belonged to a company or has a work profile, do not use it. Check before starting.
- **Data:** copy or discard what is on it; the reset erases everything. This repository must not contain photos, accounts or personal settings.
- **Locked bootloader or ROM:** they do not prevent the reset or *device owner*; they only prevent alternative ROMs, which are not needed here.

## Power

- Dedicated 5 V buck converter of 2–3 A, outside the Pi (its USB ports limit current).
- Flexible cable with a service loop and strain relief at the joint; angled connector.
- Estimated consumption 3–8 W with screen, WiFi and camera (**estimate, measure**). Add it to the budget in `custom-base.md`.
- **Battery:** inspect for swelling before powering on or charging, and discard the unit if it is swollen. Continuous charging at 100 % degrades it; use a charge limit if the model offers one.

## A larger face without more weight

Order of preference:

1. **Pan with the base** (superseded: the head now has its own pan servo, see [`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn)). With differential wheels, the base turns and the head only needs tilt. It allows a heavier screen.
2. **Mask or frame** 3D-printed around the phone; the head looks bigger and only the eyes show.
3. **Lightweight screen** of 5–7" over HDMI or DSI to the Pi (the phone audio and microphone are lost).
4. **Fresnel magnifier** (experiment only). It weighs about 10–40 g (estimated), but it needs spacing from the screen (more depth and moment on the head), shifts the image with viewing angle, distorts the edges, reflects and magnifies the pixel. Useful only up to ~1.3–2×.

## Alternative architecture: two eyes and a mouth

Status: proposal, untested. One small phone per eye, mounted in a 3D-printed frame that replaces the mask. The mouth was first an LED matrix (C6 in the BOM, discarded on 12 December 2026); the chosen design draws it on the lower of two stacked phones, see [`multi-screen-head.md`](multi-screen-head.md).

### Advantages

- **Proportion:** the frame sets the head size, not the screen diagonal. The borders between screens act as eye sockets.
- **Gaze:** independent pupils and convergence when an object comes closer.
- **Duplicated sensors:** two cameras and two separated microphones would allow estimating depth and locating sound. An uncalibrated, unsynchronized extra; do not use for navigation.

### Complications

1. **Synchronization.** Blink and gaze must coincide; a few tens of ms are already noticeable (estimate). The robot sends the same timestamped event to both phones over WebSocket and each one animates locally. Over *USB tethering* the jitter drops compared with the WLAN.
2. **A single audio master.** Echo cancellation requires the microphone and speaker of the same phone. One phone acts as audio master; the other and the mouth only show images.
3. **Weight and cables.** Two small phones add up to about 250–300 g (estimate; weigh the real ones), spread to the sides, which raises the moment of inertia when turning. Each phone needs its own charge: a 5 V converter with 2–3 outputs and about 4–6 A in total (estimate; this corrects the 6–10 A figure given earlier; measure).
4. **Maintenance.** Reset, *device owner* and app on each phone. A single Kotlin app with `eye-left`, `eye-right` and `master` modes reduces this.

### Mouth

**Superseded.** The mouth is drawn on the screen of the lower phone ([`multi-screen-head.md`](multi-screen-head.md)). The 8×32 LED matrix (MAX7219 or similar) and the 2–3" SPI screen considered here were discarded: more parts, a controller and wiring for a mouth that a phone screen draws more smoothly.

### Minimal test (fixed frame, no servos)

1. Mount both phones in a temporary frame and set *device owner* on both.
2. Send the same timestamped blink event and record both screens together at 120 fps (or the maximum available) to measure the offset.
3. Repeat over WLAN and over *USB tethering*.
4. Test gaze with convergence on an object at 30, 60 and 120 cm.
5. Pass if: blink offset with no difference visible to the eye, believable gaze at those distances and total weight ≤ 300 g. If not, go back to a single phone with a mask.

## Horizontal turn by the body

> **Superseded on 12 December 2026.** The head now has its own pan servo inside the body, under the lid, with ±90° of range ([`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn)). The base turns only for angles beyond the head's range. The text below is the original reasoning, kept as a record; the "What needs care" points about safety and odometry still apply to the base turns that remain.

Original decision: the horizontal turn (pan) is done by the base, which rotates in place with its differential drive. The head has only a tilt servo.

### What gets simpler

- One servo fewer and a head with a lighter mechanism.
- The pan axis is the one that tangles cables the most; without it, only one flexing axis remains, with a bundle that does not twist.
- The head microphones and cameras stay fixed relative to the body horizontally: sound localization and the navigation camera (B3) point in the same direction.

### What needs care

1. **Slower and noisier than a servo.** Split the gaze: on-screen pupils for small angles, body turn only above a threshold (for example 20–30°; initial value, adjust) and with hysteresis so it does not oscillate.
2. **Safety.** The turn is motion and the controller validates it, not the agent (principle 2). Only with the robot stopped, no obstacles nearby and outside dock maneuvers. Same Collision Monitor and edge-sensor limits as for the rest of the motion.
3. **Odometry.** Turns in place add drift; the EKF with IMU absorbs it, but it must be measured on carpet and on smooth floor.
4. **Wear and noise of the drive motors.** Measure in real use.

## Frame (earlier three-screen version)

Status: preliminary design, not printed or tested. Printing is outsourced to a service (no own printer); plan for 2–3 iterations. An entry-level printer is alternative C9 in the BOM.

**The geometry in this section is superseded by [`multi-screen-head.md`](multi-screen-head.md):** instead of a flat frame with three housings, the main frame is a spine with two arms, one per phone, and the two phones are stacked in landscape with 6 mm between them. What follows (material, cable routing, tests) holds except where it conflicts with that document.

- **Part (earlier version):** a single printed part (or two halves) with three housings: two for the phones and one for the LED matrix.
- **Material:** PETG or ASA/ABS rather than PLA, because of the heat from the phones while charging (unverified recommendation).
- **Retention:** tabs and a screw, with removable phones so the battery can be inspected or a phone replaced without discarding the frame.
- **Openings:** camera, microphone and speaker of the master phone left uncovered; ventilation; access to the USB-C port of each phone.
- **Cable routing:** a rear channel that gathers the cables from the three housings into a single bundle and takes them out through the tilt axis, with a service loop and strain relief. Angled USB-C connectors so they do not stick out.
- **Bundle:** 2 USB-C charging cables (plus data if tethering is used), all in a single detachable connector at the base of the head so the head can be removed without unplugging each cable.
- **Center of gravity:** tilt axis as close as possible to the head center of gravity to minimize servo torque.
- **"Stop" and "Talk" buttons:** on the body, not on the head. The stop cannot depend on the head.

Frame test: weigh the assembly, check that the tilt range does not strain the bundle, and repeat flex cycles (for example hundreds of cycles; starting value) before accepting it.

## Alternative: iPhone 6s and iPhone 7

Status: **this alternative became the current path** and is designed in detail in [`iphone-head-sensors.md`](iphone-head-sensors.md), which takes precedence over this summary. The second phone is an iPhone 6s, not the iPhone 6 assessed first.

| Aspect | iPhone 6s | iPhone 7 |
| --- | --- | --- |
| Size and weight | 138.3 × 67.1 × 7.1 mm, 143 g | 138.3 × 67.1 × 7.1 mm, 138 g |
| Maximum iOS | 15.8.x (the unit is on 14.4 and must be updated) | 15.8.x (the unit is on 15.8.8) |
| Front camera | 5 MP, 720p video | 7 MP, 1080p video |
| Hardware HEVC encoding | no (H.264 only) | yes |
| Speakers | mono | stereo |
| Development tooling | Xcode 26.3 on an iMac with macOS 15 (Xcode 27 does not debug iOS 15) | same |

- **Role:** iPhone 7 as audio and camera master; iPhone 6s only as a screen, muted and with its microphone off.
- **Native app:** Swift in Xcode 26.3, iOS 15 deployment target (SwiftUI and UIKit both available). Echo: `AVAudioEngine` with voice processing, all sounds through the same engine.
- **Signing:** paid Apple Developer Program (decided); profiles last about a year.
- **Kiosk mode:** supervised Single App Mode from Apple Configurator (decided); Guided Access only on the bench.
- **Link with the robot:** WebSocket over the WLAN now; `usbmuxd` over the Lightning cable from the SBC later. USB tethering requires a mobile plan.
- **Battery:** almost ten years old; check health and swelling, and replace before mounting.

## Device selection

Score each candidate with the table in `playbook-screen.md` and these filters:

| Criterion | Target |
| --- | --- |
| Android | ≥ 9 (minimum 8) |
| Diagonal | 6–7" |
| Weight | ≤ 250–300 g |
| Port | USB-C preferred |
| Battery | Healthy, no swelling |
| Accounts and locks | No MDM or carrier lock; resettable |
| Camera and microphone | Working |

Inventory pending (model, diagonal, weight, Android version, port, battery condition). Do not include serial numbers, IMEI, accounts or personal data.

## Minimal test (1–2 h, no purchases)

1. Reset the candidate, skip accounts, enable USB debugging and set *device owner* with an empty app.
2. Show the web face full screen in Lock Task, with no exit through gestures or system buttons.
3. Capture the microphone with `VOICE_COMMUNICATION` while the speaker plays and measure how much echo survives.
4. Measure WebSocket latency over WLAN and over *USB tethering*.
5. Measure consumption with the screen on and camera and WiFi active.
6. Pass if: kiosk with no escapes, tolerable echo, wired latency < 100 ms on average and ≥ 25 fps stable. If not, try another device.

## Pending

- Verify the real echo cancellation of the phone against the XVF3800.
- Confirm `device owner` on each candidate model.
- Measure consumption, weight and the tilt servo limit.
