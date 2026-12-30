# Two-phone face (Dec 14th 2026)

> **Evidence — 24 Dec 2026.** Dated milestone; preserves the original two-phone bench demonstration, not final Turtle Duo integration. See [the current project direction](../../README.md).

[Index](README.md) · Previous: none · Next: [Compute thermal and power check](2026-12-15-pi-case-power.md)

**Hardware:** iPhone 7 (eyes) and iPhone 6s (mouth), no servos · **Status:** done for the screens; motion and audio come later

## TL;DR

14 Dec bench milestone: both reused iPhones displayed synchronized eyes and mouth under Mac control; no motion or final Turtle Duo integration was established.

## Original dated record — preserved

This entry records that milestone, including the next steps known then. It is not a live implementation or acceptance checklist; consult the [current Turtle Duo roadmap](../platform/turtle-duo-roadmap.md) for present gates and status. Original observations and media below are unchanged.

## Goal

Draw the robot's eyes on one iPhone and its mouth on the other, and check that the Mac can drive both screens as one face in the layout chosen for the head ([`multi-screen-head.md`](../design/historical/multi-screen-head.md)).

## What was done

The starting point was H0, the toolchain spike: the Swift app, built on my iMac with Xcode 26.3 for iOS 15, ran on both phones, hit a breakpoint, and reopened after unplugging and restarting ([`toolchain-spike.md`](../software/toolchain-spike.md)). The head layout was already fixed: two landscape phones stacked, the iPhone 7 on top for eyes, camera and microphone, and the iPhone 6s below, rotated 180°, for the mouth.

Next I wrote the drawing code as a separate package, `HeadFace`, with the expression model, the geometry of the eyes and mouth, and a timeline that schedules changes on the common clock. The app draws the eyes on the upper phone and the mouth on the lower one. I chose the colours and the set of expressions in the same pass. The first runs exposed two problems: the face stopped redrawing because the drawing closure did not depend on the timeline's date, and the pupils crashed the app when drawn with canvas layers and clipping. I replaced them with pre-clipped polygons. The app then began applying the commands it receives from the Mac, through a session that maps them onto the face model.

I checked the face by hand on both phones, running a script from the MacBook Pro. It covers discovery over Bonjour, the `hello` handshake, clock sync, expressions, gaze, blinking, mouth tracking, the safe state and a closed link.

<p align="center">
  <img src="media/2026-12-14-two-phone-face.jpg" alt="Two iPhones stacked in landscape: the upper one shows two blue eyes with pupils, the lower one shows a white smile, rotated 180 degrees" width="420">
</p>

## Result

Both phones show their part of the face at the same time. The eyes are on the upper phone and the mouth on the lower one, rotated 180°, as the stacked layout requires. I watched both screens and saw the expected behaviour for each command in the script.

## Problems

I fixed two faults in the drawing code: the frozen face and the pupil crash. The `HeadFace` tests cover the geometry and the timeline, but nothing automated covers the screens, so those checks were done on the devices.

## Not yet done

Latency and synchronisation between the phones are not measured yet. Audio and the speaker are outside this milestone.

## References

- [`multi-screen-head.md`](../design/historical/multi-screen-head.md): head layout and expressions
- [`head-protocol.md`](../software/head-protocol.md): the commands the phones receive
- [`apps/head/HeadApp`](../../apps/head/HeadApp/README.md): the app and the check script
