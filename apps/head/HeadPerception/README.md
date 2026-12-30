# HeadPerception

> **Current — 24 Dec 2026.** Existing perception component; camera role and coverage remain open. See [the current project direction](../../../README.md).

## TL;DR

HeadPerception isolates camera profiles, permission/state logic and face metadata from actual camera hardware; final camera roles and coverage are unverified.

Pure Swift logic for the camera and face detection of the head app (piece 5). No AVFoundation and no UIKit: it runs under `swift test`. The app target (`HeadApp`) owns the camera and calls this package with plain values.

## What is here

| File | Purpose |
| --- | --- |
| `CameraProfile.swift` | 640 x 480 at 15 fps and the yaw/roll sign convention (D18) |
| `PerceptionStateMachine.swift` | Off, waiting for permission, starting, running; which `video.config` is answered how (3001, 3002, 3005) |
| `FaceSanitizer.swift` | Clamps and filters what the detector gives: pixels or normalized, NaN, duplicates, at most 10 faces |
| `FaceReportPolicy.swift` | When to send: change, 500 ms keep-alive, at most 15 per second, one empty list at the end (D17, D19) |
| `FaceFrame.swift` | Builds the `faces` body, clock handling, frame-rate meter for the heartbeat |
| `PerceptionPipeline.swift` | Sanitizer, policy and meter together |
| `OverlayLayout.swift` | Box position for the debug overlay |

## Privacy

Nothing here receives an image. The input is a list of boxes, an anonymous track id and two angles.

## Test

```sh
swift test
```

**Status review — 30 December 2026:** [HeadApp's 15 December record](../HeadApp/README.md#verified-and-not-verified) subsequently reports package tests and eyes-role ISP metadata on a real phone. Lower-role capture, snapshots, calibrated coverage and mounted acceptance remain pending. No new test is claimed.

**Initial implementation note (retained):**

Expected values in the tests were worked out by hand; the package has not been run yet on a machine with Swift. Anything that needs the camera is described in `apps/head/HeadApp/README.md`.
