# HeadFace

> **Current — 24 Dec 2026.** Existing face component; physical layout and final visual styling remain open. See [the current project direction](../../../README.md).

## TL;DR

HeadFace produces expression, gaze, blink and mouth-animation geometry in pure Swift; rendering and final physical styling belong to the app and integration work.

Swift package with the logic of the faces of the iPhone head app: what each expression looks like, how one expression turns into another, where the eyes look, when they blink and how the mouth follows the voice. It draws nothing: it returns numbers and points, and the app fills them. The commands come from [`head-protocol.md`](../../../docs/software/head-protocol.md) (`expression.set`, `gaze.set`, `blink`, `mouth.track`).

| Rule | Value |
| --- | --- |
| Swift tools version | 6.2, Swift 6 language mode |
| Platforms | iOS 15 and macOS 12. No API newer than that, not even behind `#available` |
| Imports | Foundation and `HeadCore`. No SwiftUI, no UIKit |
| Tests | XCTest, run on the Mac with `swift test` |

## Run the tests

```sh
cd apps/head/HeadFace
swift test
```

## Design

- **Look.** The "Cómic" row of the reference sheet (`generated_images`, not tracked): round eyes with a pupil and a highlight, flat mouth shapes. Recoloured in the Nordic Sand colourway shown in an unpublished render: the eyeball is always white `#FFFFFF` (as in the reference, and so is the closed "^" eye of the wink), the mouth is coral `#EF9E7E` (where the reference is mint), the pupil is dark brown `#2B1F1A`, the highlight pale sand `#FBEFE6`, the screen near-black `#0E0D0C`. The colours live in the app (`NordicSand.swift`), not here. Fidelity to the reference is approximate on purpose.
- **Every shape is a bag of numbers.** An eye is an ellipse cut by a tilted lid, with a pupil inside (`EyeShape`: size, lid cover, lid slope, shut, arc, pupil size and resting offset). A mouth is a band along a centre line (`MouthShape`: width, thickness, curve, corner drop, roundness, skew). The eight expressions are tables of those numbers in `ExpressionLibrary`.
- **Transitions are blends.** `Timeline` moves from the current numbers to the new ones with an ease-in-out curve over `transition_ms` (defaults: 150 ms expressions, 80 ms gaze, 150 ms blink). A new command in mid-transition starts from what is on screen. A command with a future start keeps the old motion running until then. Nothing jumps.
- **Wink.** The screen-left eye (the robot's right) flattens while a "^" arc fades in.
- **Gaze.** The gaze moves the pupils inside the eyeballs (up to 60 % of the free travel, never leaving the eye) and the eyeballs only a little (±1.5 % of the width, ±2 % of the height), and `converge_m` pulls the pupils toward the nose. The lid clips the pupil. Positive yaw (robot's left) moves the pupils to the right of the screen, which is the robot's left for a person facing it. `listening` adds a 4° lean toward +Y. Expressions also set the resting pupil (sad and angry look down and inward, sleepy looks down).
- **Mouth and voice.** `mouth.track` levels (0–1, one every `step_ms`) are interpolated and smoothed (30 ms attack, 100 ms release). The mouth opens into a taller oval as the level grows and returns to the expression when the track ends or `clearMouthTrack()` is called.
- **Blink.** `blink` closes both eyes with a sine profile. `autoBlink` (on by default) adds one every 2.5–6 s; it is an app choice, not part of the protocol.

## How the app uses it

```swift
let model = FaceModel()
model.apply(expressionSetBody, startAt: nil)        // ExpressionSet from HeadCore
model.apply(gazeSetBody, startAt: nil)
model.apply(blinkBody, startAt: nil)
model.apply(mouthTrackBody, startAt: localStart)     // seconds on model.clock

let frame = model.frame(at: model.clock())           // once per video frame
let eye = FaceGeometry.eyePolygon(frame.leftEye, side: .left, blink: frame.blink, height: h)
```

`at` and `start_at` are common-clock milliseconds in the protocol. Convert them to the model's clock (monotonic seconds) with the offset from `clock.set` before calling `apply`; `nil` means now. The model is not thread safe: call it from the main thread. `HeadCore.CommandTiming` does the conversion and the 1 s past / 10 s future rules; the app gives the model the same clock as the transport, so the result is directly a model time.

`apps/head/HeadApp` has the SwiftUI side: `FaceView` (a `Canvas` driven by `TimelineView`), `FaceStore` (role, demo loop), `HeadSessionHost` (applies the bridge's commands to the model) and a setup panel opened by pressing and holding the screen for 1.5 s. See its [README](../HeadApp/README.md).

## Verified and not verified

**Status review — 30 December 2026:** the initial notes below describe what had and had not been checked when this package was written. [HeadApp's 14 December bench record](../HeadApp/README.md#verified-and-not-verified) subsequently records builds and observed expressions/gaze on both phone roles. It does not qualify Turtle Duo mounts, acoustic timing, every rendering limit or the final visual styling; no test was rerun for this review.

**Initial implementation notes (retained):**

Verified automatically: `HeadFaceTests` (timeline and easing, progressive transitions, interrupted and scheduled motions, wink, blink, gaze limits, mouth track, geometry). The shapes were checked on a Python preview of the same numbers, not on a phone.

Not verified: none of the Swift code was compiled where it was written. The first `swift test` and the first build with Xcode 26.x on the iMac are the real checks. Not seen on a real iPhone 7 or 6s: colour, brightness, size of the shapes on the physical screen, frame rate on the A9, and whether iOS turns the lower phone's interface by itself (the setup panel has *Rotate picture 180°* if it does not).

## Known limits

- The numbers in `ExpressionLibrary` are a first tuning; expect to adjust them with the phones in the frame.
- The protocol does not say how the eyes react to `thermal` or to low battery; nothing is drawn for them.
- Sign of the gaze yaw on screen is an assumption (see Design); check it with the real head.
