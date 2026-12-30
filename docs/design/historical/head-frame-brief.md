# Head frame: 3D-print design brief

> **Historical — 24 Dec 2026.** Original 3D-printed moving-head brief; not a Turtle Duo fabrication instruction. See [the current project direction](../../../README.md).

## TL;DR

Historical 3D-print brief specifies cradles, spine, tolerances, cooling, retention and fit tests for an unbuilt moving head; it is not Turtle Duo fabrication guidance.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Scope of the first version (23 December 2026).** The first version builds the tilt axis only: the pan servo, bearing, plate and ring are not built, and the base turns to look at someone (`v1-scope.md` (23 Dec scope, pending publication)). Everything below about pan, ±90° and the pan stage is the design to add later, not part of the first build.

**Status:** brief for the task that designs the final printable parts, 12 December 2026. The geometry below comes from the design model ([`multi-screen-head.md`](multi-screen-head.md), `renders/blender/robot_render.py`); nothing has been measured on the real phones or printed. Tags: [F] fact, [E] estimate, [R] recommendation, [?] unverified. Coordinates: mm, Z up, +X front, +Y left, origin on the vertical axis of the robot, floor at z = 0.

## Goal

Design the printable parts that hold the two iPhones in landscape on a spine, carry the tilt servo, and sit on the pan plate, so the head can be built, tested and iterated. Output: STEP and STL files, a drawing with the critical dimensions, and a fit-test coupon set.

## Manufacturing

- **Printed by a service** (decision pending my confirmation; BOM C8), PETG or ASA/ABS, 2–3 iterations [R]. An own printer (Bambu Lab A1 mini, C9, ~180 mm per side) is only a contingency.
- Largest part: the cradle, ~150 mm long, so it also fits the A1 mini [E]. No part exceeds ~180 mm.
- Print orientation, wall thickness (≥ 2.4 mm, i.e. 6 perimeters at 0.4 mm nozzle [R]) and infill are for the designer; load paths are the spine, the tilt hub and the pan plate.
- Matte dark colour as in the render (PETG_dark #202a2d; ring in PETG_slate #4b6367).

## Parts

| # | Part | Function | Key dimensions [E unless marked] |
| --- | --- | --- | --- |
| 1 | Spine | Vertical 20 × 20 member carrying both cradles; hub at the bottom for the tilt axis | x ±10, y ±10, z from 248 to ~368 (Z_UP_C + 8) in the model; hub at z = 224 |
| 2 | Upper cradle | Holds the iPhone 7, landscape, top edge toward +Y | Phone centre z = 359.65 |
| 3 | Lower cradle | Holds the iPhone 6s rotated 180° | Phone centre z = 286.55 |
| 4 | Arms (one per cradle) | Join spine and cradle through the ventilation gap | x 0 to 26, y ±22, 16 mm tall (centre ± 8) in the model |
| 5 | Tilt hub | Takes the tilt servo shaft and horn at z = 224 | Servo model pending |
| 6 | Pan plate | Rotating stage on the pan bearing; carries the tilt servo and the neck sleeve | Bore ≥ Ø25 mm for cables; collar Ø54 in the model |
| 7 | Pan ring | Static ring around the plate at lid level | Inner Ø62, outer Ø80, z 224–226 in the model |
| 8 | Stops | Physical lugs at ±90° (pan) and tilt stops at ±20° | See [Interfaces](#interfaces) |
| 9 | Plug clamps (×2) | Two-piece clamp that holds each right-angle Lightning plug | Plug and boot dimensions [?] |
| 10 | Cable channel and cover | Groove behind each phone to the spine, cable clips | Cable Ø~4–5 mm [?]; gap for the bundle Ø20 mm or more |
| 11 | End caps (×2) | Close each cradle after the phone slides in | Screwed, M2 or M2.5 [R] |
| 12 | Neck collars (×2) | Hold the fabric neck, perimeter clip | Ø54 at the base, Ø52 at the top in the model; 24 mm tall neck |

## Reference geometry

| Item | Value | Source |
| --- | --- | --- |
| Phone size (both) | 138.3 × 67.1 × 7.1 | Apple specifications [F] |
| Phone positions | x 26 to 33.1 (back to screen face) | Model |
| Gap between phones | 6 mm (shared bar) | Model |
| Head width | 138.3 mm (landscape) | Model |
| Total height | 393.2 mm; limit 400 | Model; margin 6.8 mm |
| Tilt axis | along Y, z = 224 | Model |
| Pan axis | vertical, x = y = 0, through the lid | [`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn) |
| Active screen | ~104 × 58.5 (estimate) | [?] |
| Head mass | ~330–360 g; CM ≈ (26; +94 above the axis) | [E] |

The upper phone has its top edge toward +Y (camera at y ≈ +60.65); the lower phone is rotated 180° (camera, if enabled, at y ≈ −60.65). **Lightning ports** are at the short ends: upper phone at −Y, lower phone at +Y. Home buttons are at the same ends and stay free.

## Phone slot (per cradle)

- Slot width (thickness direction) **7.5 mm** for a 7.1 mm phone, i.e. 0.2 mm clearance per side [E]; slot height (short side) **67.5 mm** for 67.1 mm; length ≈ **138.7 mm** for 138.3 mm.
- **Rails** on the two long edges. Each rail lip covers **≤ 2.5 mm** of the screen edge: the active area leaves ~4.3 mm each long side [?], so the lip must not cover pixels. Check on the real phone before locking.
- **Slide-in** from the end **opposite the plug**; an end cap closes it with screws. Lip on the plug end side stays open for the Lightning port, speaker, microphone and Home button.
- **Free openings** at the plug end: Lightning port, bottom speaker, Home button. At the other end, nothing must cover the earpiece, front camera or sensors of the upper phone; the lower phone's earpiece and camera may be covered.
- Do not put mass or tension on the screen glass. The retention is the rails plus the end cap, not adhesive.
- Avoid pressing on the buttons (volume, side/power) along the long edges: leave a pocket or a relief in the rail where they are [?: positions to measure].
- Rubber or thin foam pads between the back of the phone and the cradle are optional, for vibration [R].

## Ventilation and heat

- Leave a gap of **3–5 mm** [E] between the back of each phone and the cradle or arm over most of the back; the arms hold the phone through rails and narrow bosses, not a full plate.
- Vent slots in the cradle back. Phones run screen, camera and charging continuously: keep their temperature in check ([`iphone-head-sensors.md`](iphone-head-sensors.md#5-power-and-thermal)).
- Do not trap heat in the neck sleeve.

## Cabling

See [`head-cabling.md`](head-cabling.md). The frame must provide:

- A **plug clamp** at each plug end, with a screw.
- A **channel** behind each phone (up to ~16 mm deep between the phone back at x = 26 and the spine face at x = 10) from the plug to the spine at y = 0.
- A **bundle path** down the spine (side groove, Ø20 mm or more in total) to the tilt hub and through the pan bore.
- **Cable clips** every ~30 mm and a printed cover for the visible runs.
- The **neck bulkhead** with mounting for two inline USB-A couplers and the 3-pin servo connector (all turn with the head).

## Interfaces

| Interface | What the designer needs | Open input |
| --- | --- | --- |
| Tilt servo and horn | Servo body pocket, horn screw pattern, shaft at z = 224, range ±20° with stops | **Servo model and drawing** (~5 kg·cm or more) |
| Tilt axis support | Second pivot (bearing or bushing) on the opposite side so the servo shaft takes no bending | Bearing size |
| Pan plate and bearing | Bearing seat, shaft coupling to the pan servo horn, bore ≥ Ø25 mm, stops at ±90° | **Pan servo model** (180° is enough), bearing model |
| Lid cut-out | Hole in the body lid for the pan stage; pinch gap ≥ 3 mm between the stage and the cut-out | Lid design ([`custom-base.md`](../../platform/historical/custom-base.md)) |
| Neck sleeve | Perimeter clip on the rotating collar; lower skirt overlaps the static ring with ~2 mm clearance | Fabric thickness |
| Fasteners | M2/M2.5 for caps and clamps, M3 for structure; brass heat-set inserts for repeated use [R] | — |

## Tolerances

- 3D printing tolerance ±0.2 mm [E]: print **fit coupons** (a short slot section for each phone, a clamp for the plug) before the full cradle.
- Phone slot: tune the clearance after the coupon; the camera position changes slightly each time a phone is reseated (calibration notes in [`iphone-head-sensors.md`](iphone-head-sensors.md)).
- Clearance between rotating and static parts ≥ 0.5 mm; pinch gaps either < 1 mm or ≥ 6 mm for fingers [R: confirm with a safety review].

## Assembly and service

- The head can be removed as one piece at the neck connector.
- Each phone can be removed alone: unscrew the end cap, slide out, and release the plug clamp first.
- No glue on the phones. Fasteners reachable with a hex key or small screwdriver.
- Label the cradles "EYES" (upper, iPhone 7) and "MOUTH" (lower, iPhone 6s), so the roles are not swapped.

## Test plan

1. Fit coupons with both real phones: slot, lip, button reliefs, plug clamp.
2. Mock-up of the cradle with real phone, cable and plug: seat, pull test 10 N [A], temperature after one hour of screen and charging.
3. Full head: weigh it (target ≤ ~360 g), move it through tilt ±20° and pan ±90°, check clearances at the lid.
4. Cable cycle test ([`head-cabling.md`](head-cabling.md#tests-before-closing-the-frame)).
5. Re-run the Blender render with the final dimensions (`--pan 45`, `--pan -90`).

## Inputs the designer still needs

- Real measurements of both phones: length, width, thickness, active screen edges, position of the camera, speaker, microphone, Home button, volume and side buttons, Lightning port centre.
- Chosen tilt and pan servo models (drawings, horn patterns, mounting holes).
- Plug and boot dimensions of the right-angle Lightning cable.
- Pan bearing model and the lid cut-out design.
- Confirmation that a print service is used (and which one), with material and tolerances.

## Deliverables

- STEP of the assembly and each part, STL ready to print.
- A drawing with the critical dimensions and tolerances.
- A print instruction sheet (material, orientation, layer height, perimeters, supports).
- Fit-test coupon STLs.
- A short note listing changes to the constants in `robot_render.py`, if any.
