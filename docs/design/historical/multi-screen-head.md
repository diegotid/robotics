# Two-phone head: design reference

> **Historical — 24 Dec 2026.** Original stacked-screen moving-head design. Face concept and renders are useful references; servo geometry, mass and mounts are superseded. See [the current project direction](../../../README.md).

## TL;DR

Original two-phone moving-head geometry documented expressions, mounts, estimated mass, tilt and pan; only the face concept carries forward without revalidating its mechanics.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Scope of the first version (23 December 2026).** The first version builds the tilt axis only: the pan servo, bearing, plate and ring are not built, and the base turns to look at someone (`v1-scope.md` (23 Dec scope, pending publication)). Everything below about pan, ±90° and the pan stage is the design to add later, not part of the first build.

Status: preliminary design reflected in [`renders/blender/robot_render.py`](../../../renders/blender/robot_render.py) (default layout `H`), **not printed or measured**. Date: 12 December 2026. It serves as input for other tasks: center of mass, neck, cabling, servo torque, height budget. The reasoning behind the architecture is in [`android-face.md`](android-face.md); costs are in [`bom.md`](../../platform/historical/bom.md) (block C). Cabling is in [`head-cabling.md`](head-cabling.md) and the brief for the printed frame in [`head-frame-brief.md`](head-frame-brief.md). Roles, camera, audio, power and kiosk of the two phones are designed in [`iphone-head-sensors.md`](iphone-head-sensors.md).

**Change of 12 December 2026.** The earlier three-screen head (two upright phones plus an LED-matrix mouth) is replaced by **two landscape iPhones stacked**, with the mouth drawn on the lower screen and that phone rotated 180°. The old geometry, its renders and the options considered are summarized in [Decision record](#decision-record). The file keeps its name so existing links still work.

Render coordinate convention: mm, Z up, +X robot front, +Y left, −Y right. The vertical axis of the robot is X = 0, Y = 0. "E" marks an unmeasured estimate.

## Summary

Two phones in **landscape**, one above the other, on a single main frame (spine) with one arm per phone. The head has two degrees of freedom: **tilt** (servo on the axis at z = 224) and **pan** (servo inside the body, under the lid; see [Pan](#pan-horizontal-turn)). The base turns only when the target is beyond the pan range.

- **Upper phone = iPhone 7 (master).** It draws the two eyes (round, Ø40 mm) and carries the front camera, microphone and speaker. Its top edge points to +Y.
- **Lower phone = iPhone 6s.** It draws the mouth on its screen. It is **rotated 180°** with respect to the upper one: its top edge, and so its front camera, point to −Y.
- **6 mm** between the phones. No LED matrix, visors or cap in this pass.
- Head size: **138.3 mm wide**, z 253–393.2 mm. Total robot height **393.2 mm**, within the 400 mm limit of `custom-base.md` with a 6.8 mm margin.

### Decisions in force (12 December 2026)

1. **Layout H:** two landscape iPhones stacked (7 on top for eyes, camera, mic and speaker; 6s below, rotated 180°, for the mouth). No LED matrix, visors or cap.
2. **Two degrees of freedom:** tilt ±20° (servo at z = 224, on the pan stage) and pan ±90° (servo inside the body under the lid, bearing at lid level, physical stops). A **180° servo is enough** for the pan. The base turns only beyond the head's range.
3. **Cabling:** two right-angle Lightning cables pointing backward, printed plug clamps, a channel behind each phone, a detachable connector at the neck and a free span below the stage for the twist. Phase 4 is power-only plus Wi-Fi; data and charge on one cable is an open risk ([`head-cabling.md`](head-cabling.md)).
4. **Frame:** printed by a service (PETG or ASA/ABS), 2–3 iterations; the final design is a separate task ([`head-frame-brief.md`](head-frame-brief.md)).
5. **BOM:** block C core ~€73–148 for the first version (tilt only; about €18–43 more with the pan servo and bearing; estimates); microphones, speaker, own printer and USB hub are contingency items outside the totals ([`bom.md`](../../platform/historical/bom.md)).
6. **Stereo depth** from the two phones stays ruled out; use a body depth camera if needed.

## Decision record

| Option | Geometry | Why it was set aside, or chosen |
| --- | --- | --- |
| Previous design | Upright phones 40 mm apart, 128 × 32 mm LED mouth 20 mm in front | Eyes were tall ovals (about 30 × 52 mm) on tall screens and read as a crab. The mouth covered only the lower edge |
| B | Upright phones 10 mm apart, round Ø44 eyes, 160 × 64 mm LED mouth (5 × 2 modules) covering the lower half, half-tube cap | Strong character, but 10 modules (about €25–35 in listings, undated, without shipping), a controller and wiring, more mass in front, the narrowest stereo baseline (~77 mm), and an 8 mm mouth arm through a 10 mm gap |
| **H (chosen)** | Two landscape phones stacked, eyes on the upper one, mouth on the lower one rotated 180° | No new hardware, lighter head (no matrix), compact, smoother mouth, and the widest camera spacing of the three (~142 mm, diagonal). Less "character" than a pixel mouth; if it is missed, a matrix can be added later without changing the rest |

Side-by-side sketches of eight variants: [`renders/face-options/face-options.png`](../../../renders/face-options/face-options.png), made by `make_face_options.py` in the same folder (flat front views, not Blender renders). The discarded layouts can still be rendered with `--layout B` and `--layout current` (see [How to render](#how-to-render)).

Two things to know about the choice:

- **The mouth is on the phone that does not make sound.** The iPhone 7 (upper) plays the voice; the 6s (lower) stays muted. The sound does not come from the mouth. Timing is handled by the protocol (see [`head-protocol.md`](../../software/head-protocol.md), `mouth.track`).
- **Stereo depth is still ruled out.** The two front cameras would now be ~142 mm apart, but they are different sensors without trigger sync and over Wi-Fi ([`iphone-head-sensors.md`](iphone-head-sensors.md#split-of-functions)). The wider spacing only matters if that is revisited. If depth is needed, use a depth camera on the body (OAK-D Lite, optional in `bom.md`).

## Geometry (mm)

| Element | Dimensions | Position |
| --- | --- | --- |
| Fabric neck | Ø60 × 24, 2 folds; the servo sits inside | z 224–248 |
| Tilt axis | at body lid level | z = 224, x = 0 |
| Main frame (spine) | 20 × 20 × 119.65 | x ±10, y ±10, z 248–367.65 |
| Phone arms (2) | 26 × 44 × 16 each | x 0–26, y ±22; lower z 278.55–294.55, upper z 351.65–367.65 |
| Lower phone (iPhone 6s, mouth) | 138.3 (Y) × 67.1 (Z) × 7.1 | x 26–33.1, y ±69.15, z 253–320.1. Rotated 180° |
| Upper phone (iPhone 7, eyes, camera, mic, speaker) | 138.3 (Y) × 67.1 (Z) × 7.1 | x 26–33.1, y ±69.15, z 326.1–393.2 |
| Gap between the phones | 6 | z 320.1–326.1 |
| Active screen (4.7"), each phone | 104 (Y) × 58.5 (Z) | plane x 33.35; lower z 257.3–315.8, upper z 330.4–388.9 |
| Eyes (default) | Ø40, centers at y ±29 | z 359.65 (center of the upper screen) |
| Mouth | drawn, up to ~90 × 40 | center of the lower screen, z 286.55 |
| Front camera, upper phone | ~8.5 mm from the end of the top edge (from memory, **measure**) | y +60.65, z 359.65 |
| Front camera, lower phone | same, at the opposite end (the phone is rotated 180°) | y −60.65, z 286.55 |

Phone dimensions: iPhone 6s at 138.3 × 67.1 × 7.1 mm (143 g) and iPhone 7 at 138.3 × 67.1 × 7.1 mm (138 g). The outline is the same, so the script uses one value: `PH_W, PH_H, PH_T = 67.1, 138.3, 7.1`. **Measure the real phones** and adjust these constants if they differ; the active area, the camera and the Home button positions are from memory (E).

The active area leaves about 4.3 mm free along each long edge of a phone (67.1 − 58.5 = 8.6 mm in total), which sets the maximum lip of any retention piece in front of the screen (see [Retention](#retention)).

Eyes: the visible area of the upper screen is 104 × 58.5 mm. The script keeps them inside it: y between ±6.6 and ±51.4 mm and z within ±29.25 mm of the screen center, which allows the enlarged eyes of `surprise`.

## Retention

The earlier designs held the phones from above (cap or visors) and from below (a tray). With landscape phones the long edges are the top and the bottom of each phone, and the short ends carry the Lightning port, speaker and Home button. [R] Hold each phone with **rails along its two long edges** and leave both short ends free, with a lip of 2.5 mm at most. The 6 mm between the phones is a printed bar that serves both rails. Not modeled or designed yet; this pass has no cap, visor or tray.

## Mass and center of mass (all E)

| Element | Mass (g) | Approximate CM (x, z above the axis) |
| --- | --- | --- |
| iPhone 7 (upper) + iPhone 6s (lower) | 281 (138 + 143) | (29.5; +98) |
| Printed spine, arms and rails, hardware | 50–80 | (10; +75) |
| Tilt servo | 25–60 | on the axis |
| Fabric neck | 15–30 | (0; +12) |
| **Head (without neck or servo)** | **~330–360** | **~(26; +94)** |

The LED matrix (30–50 g) is gone, and the visors and cap too. The head CM rises about 7 mm and moves about 2 mm closer to the axis compared with the previous design.

Readings for other tasks:

- **It still exceeds the ≤ 300 g criterion** of `playbook-screen.md`: the two iPhones add up to 281 g. Weigh a prototype before choosing a servo.
- **Tilt servo torque.** For a mass of about 0.345 kg with CM at (26; +94) mm, the static moment is m·g·(x·cos θ + z·sin θ): ~0.9 kg·cm at rest and ~1.95 kg·cm at 20° of tilt. With double margin, ~4 kg·cm; keep the recommendation of a servo of **~5 kg·cm or more** (E).
- **Effect on the global CM.** The combined vertical CM is (M·z_b + m·318) / (M + m), with z_b the base CM and 318 mm the head CM above the ground (224 + 94). With a 3.5 kg base at 100 mm and a 0.345 kg head the result is ~120 mm (it was ~122 mm; starting E values, replace with real ones).
- **Horizontal offset.** The head CM sits ~26 mm in front of the axis. Add it to the tip-over calculation when braking.
- **Pan stage (new).** The pan servo sits in the body (not counted in the head mass). The rotating stage carries the tilt servo, the head and the neck sleeve: ~0.45 kg (E). Its inertia about the vertical axis is ~8×10⁻⁴ kg·m² (E: head ~0.35 kg with CM ~26 mm off-axis plus the width of 138 mm). Torque is not the limit; the choice is driven by bearing, backlash and shaft strength (see [Pan](#pan-horizontal-turn)).

## Tilt range (tilt servo on the pan stage)

- The axis is at body lid height (z = 224). The lower edge of the lower phone is the first part to approach the body when tilting forward: its front corner (x = 33.1, 29 mm above the axis) reaches the lid at about **41°** (geometric estimate). The previous design touched at about 24°. Limit the range to about **±20°** in software, as before.
- Backward there is no contact with the body; check clearance with the cabling.
- The upper camera is ~136 mm above the axis, so at 20° it moves ~46 mm in X (it was ~54 mm). It also sits 60.65 mm to one side of the axis; both go into the extrinsics.

## Pan (horizontal turn)

**Decision of 12 December 2026 (supersedes "turn by the base" in [`android-face.md`](android-face.md)).** The head turns on a vertical axis through the centre of the lid, so the robot can look sideways without driving the wheels.

| Item | Proposal | Status |
| --- | --- | --- |
| Axis | Vertical, at (0, 0), through the lid; **below** the tilt axis (the pan stage carries the tilt servo) | [R] |
| Servo | Inside the body under the lid, shaft pointing up through a hole in the lid. There is no room above the lid: the neck is 24 mm tall and the height margin is 6.8 mm | [R] |
| Turntable | Printed ring and plate on a thin-section or thrust bearing at lid level (static `pan_ring`, Ø62–80 in the render); the servo shaft only transmits torque, the bearing takes the weight and the moment of the head | [R] |
| Range | **±90°** with **physical stops** (printed lugs), so a software fault cannot over-twist the cables. A **180° servo is enough** (decided 12 December 2026): ±90° is its full travel, so set the printed stops just inside the servo's own end stops and check on the real unit that it reaches ±90° | [R] |
| Control | The ESP32 [A] drives tilt and pan; the controller, not the agent, validates the limits and speed (principle 2). The servo supply sits behind the physical stop | [A] |
| Gaze | The head covers yaw up to **±45°** (the range of `gaze.set`); the base turns only beyond that (tunable) | [A] |
| Neck | The fabric sleeve is fixed to the rotating stage and its lower skirt overlaps the static ring with ~2 mm clearance. The tilt servo is inside the sleeve and turns with it | [R] |
| Cables | Pass through a central bore (Ø25 mm or more) and twist in a free span of **≥ ~80 mm** below the stage (E); see [`head-cabling.md`](head-cabling.md) | [R], needs a cycle test |

Notes:

- **Pinch points.** Keep ≥ 3 mm between the sleeve skirt and the ring, and between the stage and the lid cut-out, so fabric and fingers cannot be trapped.
- **Camera extrinsics.** The chain becomes `base_link → head_pan_joint → head_tilt_joint → head_link`; calibration has two joints now ([`iphone-head-sensors.md`](iphone-head-sensors.md)).
- **Stability.** A panned head moves the CM ~26 mm sideways; recompute tip-over with the pan angle ([`tip-over-stability.md`](tip-over-stability.md)).
- **Render.** `--pan DEG` poses the head (see [How to render](#how-to-render)).

## Fabric neck

- The neck covers the tilt servo and the cable bundle. It turns with the pan stage; the spine passes through its opening and sweeps about 8 mm at ±20° in the upper part of the neck (24 mm above the axis). The fabric does not twist: only its lower skirt slides over the static ring.
- Dimensions: Ø60 × 24 mm with 2 folds of ~9 mm pitch. With an inner opening of Ø48, the spine (Ø~28 on the diagonal) has clearance.
- Cable routing: the head bundle (2 Lightning cables plus the tilt servo lead) runs down the spine, through the neck and the pan bore into the body. Reserve a gap of **Ø20 mm or more** (E) with a service loop. The detailed design is in [`head-cabling.md`](head-cabling.md). The model does not draw the interior.
- Changes to the neck are made in `neck_profile()` and in the `neck_collar_*` lines of the script.

## Cabling and power

Full design in [`head-cabling.md`](head-cabling.md); summary:

- The Lightning ports sit on the bottom edge of each phone, which is now a **short side**: the upper phone's port is on the −Y end, the lower phone's on the +Y end. The cables leave sideways and must turn back to the spine. A **right-angle (90°) low-profile Lightning cable** pointing backward, a printed clamp and a channel behind each phone are needed; there is room at the sides, but a printed cover is probably wanted to hide them.
- Dedicated 5 V supply with 2–3 outputs, ~4–6 A in total (E; see C7 in `bom.md`). Outside the Pi USB ports. Each phone output has **Apple charge signaling** (or "auto-detect") and its own **charge switch** commanded by the robot, so the batteries are kept between 40 and 80 % ([`iphone-head-sensors.md`](iphone-head-sensors.md#5-power-and-thermal)).
- **Ventilation:** leave an air gap between the back of each phone and the spine, and vents in the rails; the phones run screen, camera and charging continuously.
- "Stop" and "Talk" buttons on the body, not on the head.
- Navigation camera (B3): **not modeled**. The cameras drawn (`cam_up`, `cam_low`) are the front cameras of the phones. Only the iPhone 7 camera is used; the iPhone 6s only shows the mouth.

## Audio

- **Audio comes out of the iPhone 7** (master, upper): microphone and speaker of the same phone, for echo cancellation. There is no body speaker: C2 is not bought and the render does not draw the front grille (the `--grille` option adds it).
- **Sound output:** the iPhone 7 bottom speaker sits on the short edge at the −Y end and faces sideways (the earpiece is at the +Y end). Nothing covers it now, which removes the mouth plate at 20 mm that reflected sound to the microphone, but the sound leaves the side of the head, not the front. Measure level, direction and echo in a room.
- The iPhone 6s stays **muted** and its microphone off, so the iPhone 7 has a single echo to cancel.
- **If it is not enough:** add C2 together with the XVF3800 (C1), which accepts an external speaker as echo reference.
- **Principle 5:** the immediate response must be resolved locally by the iPhone app, without depending on the WLAN.

## Home buttons and kiosk

The Home buttons are no longer hidden: the upper phone's is at the −Y end and the lower phone's at the +Y end. The kiosk decision is unchanged: **Guided Access on the bench, supervised Single App Mode on the robot** ([`iphone-head-sensors.md`](iphone-head-sensors.md#kiosk-mode), [`head-kiosk-runbook.md`](../../software/head-kiosk-runbook.md)). Single App Mode does not depend on Home, so nobody needs to press it. If accidental presses are a concern, cover each button with a printed plug that can be removed. Removing a phone from its rails now replaces the removable mouth plate for battery inspection and emergencies.

## Expressions

They are drawn on the two phones at once: eyes on the upper one, mouth on the lower one. The script calls them by name: `happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`.

| Expression | Eyes (upper phone) | Mouth (lower phone) |
| --- | --- | --- |
| happy | open round eyes | smile |
| sad | eyes with eyelid sloping outward | frown |
| surprise | larger round eyes | filled oval "O" |
| sleepy | half-closed eyes | short line |
| wink | one eye open, the other an "^" arc | big smile |
| listening | slightly larger eyes, gaze shifted toward +Y | small oval |
| angry | eyes with eyelid sloping inward | line with corners down |

Proposed mapping to the face states in `phases.md` (to be confirmed): idle → `happy` or `sleepy`, listening → `listening`, speaking → `happy`, error or stop → `sad`. In the script the mouth shapes are `SCREEN_MOUTH` (strokes and ellipses). While the voice plays, the mouth opening follows the level track sent with `mouth.track`.

The lower phone is rotated 180°, so its app draws the same picture with the opposite landscape orientation; no mirroring is involved.

## How to render

From `renders/blender` (the default layout is `H`). To rebuild every image of the chosen design in one run:

```
/Applications/Blender.app/Contents/MacOS/Blender -b -P robot_render.py -- --save-blend --expressions
```

It writes `robot_preview.png`, `robot_final.png`, `robot_face_<name>.png` for the seven expressions, `robot_expressions.png` and `robot.blend`. Other options:

```
... -- --preview-only                    # quick test of the main view only (480 x 320)
... -- --only-expressions --preview-only  # quick test of the expressions
... -- --expression sad                   # expression of the main render
... -- --layout B                          # discarded option B (files get the suffix _B)
... -- --layout current                    # previous design (files get the suffix _current)
... -- --pan 45                            # head panned 45° to the left (-90 to 90; files get the suffix _pan+45)
... -- --palette teal                      # first colorway instead of the default "sand" (files get the suffix _teal)
... -- --face-style visor                  # flat glowing face instead of the default comic one (files get the suffix _visor)
```

The default look is the "Nordic Sand" colorway (cream fabric, taupe body and bumper, coral accent and mouth) with the comic face: cream eyes with a pupil and a glint, and a filled smile. The colors are in `PALETTES` at the top of the materials section of `robot_render.py`; they are base colors, so tune them after the first preview.

For layout `current`, `--no-visors` and `--cap` still work (the half-tube cap with a 10 mm visor). Layout `B` uses the cap by default (`--visors` for separate visors). Layout `H` has neither.

The script checks the geometry before the final render (height 393.2 mm, 6 mm between phones, cameras at opposite ends, eyes and mouth inside their screens) and stops with code 2 if something does not fit.

## Pending

- Render the new layout in Blender and review the look of the seven expressions (the geometry was checked without Blender, but no image exists yet).
- Measure the real iPhones (iPhone 7 and iPhone 6s) and adjust the script constants if they differ from the specifications.
- Measure the front camera position on each phone (needed for the camera extrinsics in `iphone-head-sensors.md`).
- Design the retention rails, the side covers for the cables and the Home-button plugs: see [`head-frame-brief.md`](head-frame-brief.md).
- Weigh a prototype and recalculate CM and torque; choose a tilt servo (≥ ~5 kg·cm).
- Choose the pan servo and bearing; confirm the ±90° range with stops and the cable twist life (cycle test in [`head-cabling.md`](head-cabling.md)).
- Solve the right-angle Lightning cables at the short ends (verify the 26 mm of free space behind each phone).
- Check the tilt range (~±20°) against the body lid.
- Render the panned head (`--pan 45`, `--pan -90`) and check for collisions with the lid.
- Measure the volume, direction and echo of the iPhone 7 speaker facing sideways.
- Decide whether the 7 or the 6s goes on top if the sideways sound or the camera height is a problem.
- Model the navigation camera and the neck interior if other tasks need them.
