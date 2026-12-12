# Multi-screen head: design reference

Status: preliminary design reflected in [`renders/blender/robot_render.py`](../../renders/blender/robot_render.py), **not printed or measured**. Date: 12 December 2026. It serves as input for other tasks: center of mass, neck, cabling, servo torque, height budget. The reasoning behind the architecture is in [`android-face.md`](android-face.md); costs are in [`bom.md`](../platform/bom.md) (C3–C9). Roles, camera, audio, power and kiosk of the two phones are designed in [`iphone-head-sensors.md`](iphone-head-sensors.md).

**Update of 12 December 2026:** the second phone is an **iPhone 6s**, not an iPhone 6. Dimensions, masses, torque and the render script are updated to the Apple specifications of the iPhone 6s and 7 (identical outline); the renders in `renders/blender/` predate this 0.1 mm change and must be regenerated (see [How to render](#how-to-render)).

Render coordinate convention: mm, Z up, +X robot front, +Y left, −Y right. The vertical axis of the robot is X = 0, Y = 0. "E" marks an unmeasured estimate.

## Summary

Three screens on three branches of a single main frame, Wall-E style: two phones upright (**iPhone 7 and iPhone 6s**) and a 128 × 32 mm LED matrix as the mouth. Only the main frame moves (tilt); the branches are fixed to it and the horizontal turn is done by the base. Each phone has a visor that wraps its upper corners and drops 10 mm.

Geometry decisions (given by the design):

- Phones upright, **40 mm between them**.
- Mouth center **40 mm above the tilt axis**, and LED plane **20 mm in front of** the screen plane.
- The phones sit low enough that their Home button and lower edge are **behind the mouth**.
- Total robot height: **397.3 mm**, within the 400 mm limit of `custom-base.md` with a 2.7 mm margin.

## Geometry (mm)

| Element | Dimensions | Position |
| --- | --- | --- |
| Fabric neck | Ø60 × 24, 2 folds; the servo sits inside | z 224–248 |
| Tilt axis | at body lid level | z = 224, x = 0 |
| Main frame (spine) | 20 × 20 × 92 | x ±10, y ±10, z 248–340 |
| Eye branches (2) | 26 × 30 × 16 | x 0–26, y ±(10–40), z 314–330 |
| Mouth branch | 35.1 × 28 × 16, passes through the 40 mm gap between phones | x 10–45.1, y ±14, z 256–272 |
| Phone (iPhone 6s and 7) | 67.1 × 138.3 × 7.1 | x 26–33.1, y ±(20–87.1), z 253–391.3 |
| Active screen (4.7") | 58.5 × 104 | centered at z 322.15 (z 270–374), plane x 33.35 |
| Visor (per phone) | 6 mm thick bar over the top edge, extends 19 mm in front of the screen | x 24–52.1, z 391.3–397.3 |
| Visor legs | 1.4 mm (inner side) and 2.4 mm (outer), drop 10 mm | z 381.3–391.3 |
| Mouth plate | 128 × 32 × 8 (32 × 8 LEDs, 4 mm pitch; four 8 × 8 modules) | x 45.1–53.1, y ±64, z 248–280 |
| Home button of each phone | Ø~11, center ~9 mm from the lower edge (E) | y ±53.55, z ≈ 262: behind the mouth |

Phone dimensions: iPhone 6s at 138.3 × 67.1 × 7.1 mm (143 g) and iPhone 7 at 138.3 × 67.1 × 7.1 mm (138 g). The outline is the same, so the script uses one value: `PH_W, PH_H, PH_T = 67.1, 138.3, 7.1`, with `PH_Y = 20 + PH_W / 2` (53.55 mm) so the gap between the phones stays at 40 mm. Compared with the earlier iPhone 6/7 value (67 × 138.2 × 7) everything above the phones rises 0.1 mm and everything in front of them moves 0.1 mm forward. **Measure the real phones** and adjust these constants if they differ; the active area and the Home button position are from memory (E).

**Cap slot.** The script keeps 0.2 mm of clearance per side, so the slot follows the phone: **67.5 × 7.5 mm** (it was 67.4 × 7.4 for a 7.0 mm phone). Tighten it only if the print service guarantees ±0.1 mm.

Usable area to draw the eyes: z 282–374 on each screen. The lower part of the screen (z 270–280) sits behind the mouth only in its inner zone (|y| < 64), and the rest shows as black background.

## Mass and center of mass (all E)

| Element | Mass (g) | Approximate CM (x, z above the axis) |
| --- | --- | --- |
| iPhone 6s + iPhone 7 | 281 (143 + 138) | (29.5; +98) |
| 4-module LED matrix | 30–50 | (49; +40) |
| Printed spine, branches, visor and hardware | 50–80 | (10; +70) |
| Tilt servo | 25–60 | on the axis |
| Fabric neck | 15–30 | (0; +12) |
| **Head (without neck or servo)** | **~365–415** | **~(28; +87)** |

The iPhone 6s adds 14 g over the iPhone 6 used before. The head CM barely moves: the extra mass sits at the phone CM, close to the head CM. The two phones are no longer symmetric in mass (143 g on one side, 138 g on the other): the lateral CM offset is ~0.5 mm (E), negligible.

Readings for other tasks:

- **It exceeds the ≤ 300 g criterion** of `playbook-screen.md`: the two iPhones add up to 281 g and with printed parts and the LED matrix the head is around 365–415 g. Weigh a prototype before choosing a servo.
- **Tilt servo torque.** For a mass of about 0.415 kg with CM at (28; +87) mm, the static moment is m·g·(x·cos θ + z·sin θ): ~1.2 kg·cm at rest and ~2.3 kg·cm at 20° of tilt. With double margin, a servo of **~5 kg·cm or more** (E): unchanged.
- **Effect on the global CM.** The combined vertical CM is (M·z_b + m·311) / (M + m), with z_b the base CM and 311 mm the head CM above the ground (224 + 87). With a 3.5 kg base at 100 mm and a 0.415 kg head the result is ~122 mm (starting E values; replace with real ones).
- **Horizontal offset.** The head CM sits ~28 mm in front of the axis. Add it to the tip-over calculation when braking.

## Tilt range

- The axis is at body lid height (z = 224), so the mouth (lower edge at z 248) is the first part to touch the body when tilting forward. With the LED plane at x = 53 mm, the lower edge reaches the lid at about **24°** of forward tilt (geometric estimate). Limit the range to about **±20°** in software.
- Backward there is no contact with the body, but the visor sweeps behind the axis; check clearance with the cabling.

## Fabric neck

- The neck only covers the servo and the cable bundle: the spine passes through its opening and sweeps about 8 mm at ±20° in the upper part of the neck (24 mm above the axis). It does not rotate with the base or flex noticeably.
- Dimensions: Ø60 × 24 mm with 2 folds of ~9 mm pitch. With an inner opening of Ø48, the spine (Ø~28 on the diagonal) has clearance.
- Cable routing: the head bundle (2 Lightning cables, power and signal for the LED matrix) runs down the spine to the neck. Reserve a gap of **Ø20 mm or more** (E) with a service loop. The model does not draw the interior.
- Changes to the neck are made in `neck_profile()` and in the `neck_collar_*` lines of the script.

## Cabling and power

- The Lightning ports of the phones sit on their lower edge (z 253), with only ~5 mm to the top of the neck. An **angled low-profile Lightning cable** or an opened channel is needed.
- Speakers and lower ports also sit behind the mouth: leave the lower part open so the sound can exit.
- Dedicated 5 V supply with 2–3 outputs, ~4–6 A in total (E; see C7 in `bom.md`). Outside the Pi USB ports. Each phone output has **Apple charge signaling** (or "auto-detect") and its own **charge switch** commanded by the robot, so the batteries are kept between 40 and 80 % ([`iphone-head-sensors.md`](iphone-head-sensors.md#5-power-and-thermal)).
- **Ventilation:** leave an air gap between the back of each phone and the spine, and vents in the cap; the phones run screen, camera and charging continuously.
- "Stop" and "Talk" buttons on the body, not on the head.
- Navigation camera (B3): **not modeled**. The cameras drawn (`cam_L`, `cam_R`) are the front cameras of the phones, for faces. Only the iPhone 7 camera is used; the iPhone 6s and the mouth only show images.

## Audio

- **Audio comes out of the iPhone 7** (master): microphone and speaker of the same phone, for echo cancellation. There is no body speaker: C2 is not bought and the render does not draw the front grille (the `--grille` option adds it).
- **Sound output:** the lower speaker of the iPhone 7 (stereo with the earpiece) sits on the lower edge, behind the mouth. The iPhone 6s (mono speaker) stays **muted** and its microphone off, so the iPhone 7 has a single echo to cancel. The two-bracket tray leaves that edge free. Measure the volume in a room and the distortion caused by having the mouth at 20 mm.
- **If it is not enough:** add C2 together with the XVF3800 (C1), which accepts an external speaker as echo reference.
- **Principle 5:** the immediate response must be resolved locally by the iPhone app, without depending on the WLAN.

## Hidden Home button

On iPhone 6s and 7, Guided Access is activated and exited with a triple press of Home, which here sits behind the mouth. Options:

1. Configure Guided Access before assembly, with no way out of it without removing the mouth.
2. Make the mouth plate removable or hinged.
3. Use supervised mode with Apple Configurator, which does not depend on Home (erases the device).

**Decision (12 December 2026): option 3**, supervised **Single App Mode** set from Apple Configurator on the iMac, as designed in [`iphone-head-sensors.md`](iphone-head-sensors.md#kiosk-mode): the app reopens by itself after a restart and Home is not needed. Guided Access is used only on the bench, before assembly. Option 2 is kept as a cheap extra: a mouth plate held by two screws, for battery inspection and emergencies. This decision unblocks printing the branches.

## Expressions

They are drawn on the three screens at once: left eye, right eye and mouth. The script calls them by name: `happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`.

| Expression | Eyes | Mouth (8 × 32 matrix) |
| --- | --- | --- |
| happy | open ovals | smile |
| sad | ovals with eyelid sloping outward | inverted arc |
| surprise | large ovals | "O" |
| sleepy | half-closed ovals | short line |
| wink | one eye open, the other an "^" arc | big smile |
| listening | slightly larger ovals, gaze shifted toward +Y | small oval |
| angry | ovals with eyelid sloping inward | line with corners |

Proposed mapping to the face states in `phases.md` (to be confirmed): idle → `happy` or `sleepy`, listening → `listening`, speaking → `happy`, error or stop → `sad`. The mouth patterns (`MOUTH_*`) are defined in 16 columns and widened to 32; the script accepts custom 8 × 32 patterns.

## How to render

From `renders/blender`:

```
/Applications/Blender.app/Contents/MacOS/Blender -b -P robot_render.py -- --save-blend
... -- --expression sad                   # expression of the main render
... -- --expressions                       # also, close-ups of the 7 expressions and a contact sheet
... -- --only-expressions --preview-only   # quick test of the expressions
... -- --no-visors                         # head without visors (391.3 mm total height)
... -- --cap                               # half-tube cap with a 10 mm visor, instead of visors (397.25 mm)
```

### Half-tube cap (`--cap` option, not printed)

A single printed part shaped as a half tube, 178 mm long, that covers the top edge of both phones and replaces the visors. It holds the phones, fixes the 40 mm between them and gives shade. Until confirmed otherwise, the visor covers the whole front (the 178 mm).

| Element | Dimension (mm) |
| --- | --- |
| Arched tube (profile with axis along Y) | 11.5 wide (x 23.8–35.3), outer radius 5.75 and slot radius 3.75; y ±89.3; z 383.3–397.25 |
| Slot per phone | 67.5 × 7.5 (0.2 mm clearance per side, E); depth 8 |
| Rear and side walls | 2 thick |
| Closed ends | 2 mm stop at each end (y ±87.3 to ±89.3) |
| Partitions | 2 mm, next to the inner edge of each phone (|y| 17.8–19.8) |
| Front lip | 2 thick, only 4 high (z 387.3–391.5), so it does not cover the camera |
| Visor | 10 mm in front of the tube, 2 thick (z 389.5–391.5), over the camera and along the whole front |
| Lower tray (behind the mouth) | bar x 10–22 plus two brackets 4 mm wide and 3 thick at the ends of each phone; the rest of the lower edge stays free for the Lightning port, speaker and microphone |

Total height with cap: **397.25 mm**. The cap holds the phone from above; the tray prevents it from sliding down. With 0.2 mm clearance per side the fit may be loose: try a foam or TPU strip. The position of the front camera (~8.5 mm from the top edge) is from memory; **measure** before printing.

Visors: they help somewhat against reflections and give an eyebrow look, but they add 6 mm of height, weight and parts, and they do not hold the phones. Without them the robot is 391.3 mm tall and the phone retention has to be solved with a clip or a rear plate. Status: being tested without visors; decide after seeing the render.

The script checks the geometry before the final render (height 397.3 mm, 40 mm between phones, mouth 40 mm from the axis and 20 mm in front, Home behind the mouth, eyes inside the visible area) and stops with code 2 if something does not fit. Outputs: `robot_final.png`, `robot_face_<name>.png`, `robot_expressions.png` and, with `--save-blend`, `robot.blend`. The renders in `renders/blender/` were produced before the iPhone 6s update (0.1 mm smaller phones); run the script again in Blender to regenerate them and to confirm that all checks pass.

## Pending

- Re-run the script in Blender with the iPhone 6s/7 values and regenerate the renders (not done yet).
- Measure the real iPhones (iPhone 7 and iPhone 6s) and adjust the script constants if they differ from the specifications.
- Measure the front camera position on each phone (needed for the camera extrinsics in `iphone-head-sensors.md`).
- Weigh a prototype and recalculate CM and torque; choose a servo (≥ ~5 kg·cm).
- Solve the low-profile Lightning cable and the 5 mm below the phones.
- Check the tilt range (~±20°) against the body lid and the visor.
- Model the navigation camera and the neck interior if other tasks need them.
