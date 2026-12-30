# Materials and origin of each part

> **Historical — 24 Dec 2026.** Materials for the original Blender design, not a Turtle Duo material list. See [the current project direction](../../../README.md).

## TL;DR

Historical render inventory identifies purchased, fabricated and decorative parts of the original model; it is neither the current material list nor manufacturing evidence.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Reference render: [`robot_final.png`](../../../renders/blender/robot_final.png), generated with [`robot_render.py`](../../../renders/blender/robot_render.py) (proposal B · neck and head). The image shows the two-phone head (layout `H`, the default). Script options: `--layout` (`H`, or the discarded `B` and `current`), `--expression`, `--expressions` (head, see `multi-screen-head.md`), `--cap` and `--no-visors` (only for the discarded layouts), `--axle-x` (drive axle position, see `tip-over-stability.md`) and `--grille` (body speaker grille, not modeled by default).
A part is each piece that changes color relative to its neighbors or sticks out of the shape, such as the bumper.

## Origin legend

| Label | Meaning |
|---|---|
| **Purchased** | Bought already in that form. |
| **3D printed** | Printed. Unless stated otherwise, the material is matte PETG. |
| **Self-built** | Assembled, cut or covered by hand from parts or raw material. |
| **Flexible** | Flexible material shaped by hand (fabric, sheet). |

The **Basis** column indicates where the decision comes from: a document in the repo (`bom.md`, shell canvas) or **proposal** when it is my suggestion with no backing in the repo and therefore to be confirmed.

## Structure and shell

| Part | Material in the render | Physical material | Origin | Basis |
|---|---|---|---|---|
| Chassis Ø280 × 70 mm | `PETG_chassis`, #2a3538, matte (roughness 0.55) | PETG | 3D printed, in several segments: most home printers have a bed of about 220–256 mm | `bom.md` A1 considers aluminum plates, ABS or plywood as an alternative; PETG by proposal |
| Accent ring (z 120–124) | `PETG_accent`, #3f8f88, matte | Teal PETG, or a decorative strip | 3D printed | Proposal |
| Frame under the fabric (not visible) | `Cavity`, #050808, matte black | PETG | 3D printed, in parts | `B-capsule`: "PETG printed in parts, covered in fabric" |
| Fabric capsule, Ø280 × 100 mm | `Fabric_body`, #8fa9ab, roughness 0.92, fabric sheen, 1.6 mm weave | Matte fabric over the frame | **Flexible**: you cover the printed frame by hand | `B-capsule` |
| Transparent lidar band, z 130–160 | `Lidar_band_transparent`, transmission 1.0, roughness 0.06 | Polycarbonate sheet or transparent PETG, slightly smoked | **Flexible**: a sheet you curve by hand, or a strip printed in transparent PETG | Proposal |
| Speaker grille (front), only with `--grille` | `PETG_dark`, #202a2d, matte | PETG with Ø3 mm holes; the speaker (C2) goes behind | 3D printed; the speaker is **purchased** | Proposal; not modeled by default, because audio comes out of the iPhone 7 |
| Rear ventilation | `PETG_dark`, #202a2d, matte | PETG with slots | 3D printed | Proposal |

## Neck and head

| Part | Material in the render | Physical material | Origin | Basis |
|---|---|---|---|---|
| Pleated neck, Ø60 × 24 mm, 2 folds | `Fabric_neck`, #2a7f79, 1.4 mm weave | 4-way stretch fabric with elastane, matte finish | **Flexible**: you cut, sew and fold it by hand | `B-bellows`, `B-section` (tension ring); shortened from 80 to 24 mm; total height 393 mm ([`multi-screen-head.md`](multi-screen-head.md)) |
| Neck collars | `PETG_dark`, #202a2d, matte | PETG, with a perimeter clip to hold the fabric | 3D printed | `B-bellows`: "frame printed in PETG, with perimeter clip" |
| Tilt servo (inside the neck, not visible) | — | One tilt servo | **Purchased** | `bom.md` C4 |
| Pan servo (inside the body under the lid) and ring (`pan_ring`); **not built in the first version** | `PETG_slate`, #4b6367 (ring) | Servo with metal gears and a turntable bearing; printed PETG ring and plate at lid level | **Purchased** + 3D printed | `bom.md` C4, C8; [`multi-screen-head.md`](multi-screen-head.md#pan-horizontal-turn) |
| Main frame (20 × 20 spine) and two arms (one per phone) | `PETG_dark`, #202a2d, matte | PETG | 3D printed (service) | `bom.md` C8; [`multi-screen-head.md`](multi-screen-head.md) |
| Retention rails along the long edges of each phone, cable covers and Home-button plugs | Not modeled | PETG or ASA/ABS, with a foam or TPU strip if the fit is loose | 3D printed (service) | Pending design; `multi-screen-head.md#retention`. The visors, the half-tube cap and the lower tray of the earlier layouts are only drawn with `--layout B` or `--layout current` |
| Two landscape phones stacked: iPhone 7 (upper) and iPhone 6s (lower, rotated 180°), 138.3 × 67.1 × 7.1 mm each | `Phone_body`, #0b1214, semi-gloss | The iPhones I already own | **Purchased** (already owned) | `bom.md` C3 |
| Eye screen (upper phone, active area of 104 × 58.5 mm in landscape) | `Screen` and `LED_face`, emissive | Phone screen; the eyes are software, with seven expressions (`happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`) | Not a material | `bom.md` C3 |
| Mouth screen (lower phone) | `Screen` and `LED_face`, emissive | Phone screen; the mouth is software and follows the same seven expressions | Not a material | `bom.md` C3; replaces the LED matrix (C6, discarded) |
| Front cameras (one per phone, at opposite ends) | `Sensor_IR`, #111416, glossy | Those of the phones | Included in the phones | `android-face.md`; the navigation camera (B3) is not modeled |

## Running gear

| Part | Material in the render | Physical material | Origin | Basis |
|---|---|---|---|---|
| Drive wheels: axle position | — | Axle at x = +60 mm, 60 mm in front of the global CM; the caster sits at x = −110 (`--axle-x` option, 0 = previous position) | — | [`tip-over-stability.md`](tip-over-stability.md) |
| Treaded tires | `Tire`, #161a1b, matte rubber (roughness 0.8) | Rubber of 10–12 mm thickness | **Purchased** with the wheel | `B-wheels`, `bom.md` A3 |
| Rim | `PETG_slate`, #4b6367, matte | Ø78 mm rim | **Purchased** with the wheel | `B-wheels` |
| Hub and screws | `PETG_dark` and `PETG_chassis` | Hub with a 6 mm D-shaft | **Purchased** with the wheel | `B-wheels` |
| Axle | `PETG_slate` | Axle of the JGB37-520 gearmotor with Hall encoder | **Purchased** | `B-wheels` |
| Caster wheel, Ø30 × 50 mm post | `PETG_dark`, #202a2d, matte | Caster wheel or ball caster on a post | Caster **purchased**; post **3D printed** | `bom.md` A4; post by proposal |
| Bumper, soft block | `TPU_bumper`, #34454a, matte rubber (roughness 0.6) | Flexible TPU, with 2–3 microswitches behind | 3D printed in TPU; microswitches **purchased** | `bom.md` A11; TPU by proposal |
| Bumper mount | `PETG_dark`, #202a2d, matte | PETG | 3D printed | Proposal (part added in the render to join it to the chassis) |
| Edge sensors (underside, 45°, 135°, 225°, 315°) | `Sensor_IR`, #111416, glossy, with `PETG_slate` bezel | ToF or IR sensors facing the floor (3–4) | **Purchased**; the bezel or housing is 3D printed | `bom.md` B4 |

## What is not a real part

- **Red lidar band** (`Lidar_red_matte`, #c2553f): the real lidar is an LD19 of about Ø40 × 40 mm, **purchased** (`bom.md` B1). The red ring band in the render is a visual liberty. If that band is wanted physically, it would be a ring printed in red PETG.
- **Floor and background** (`Studio`, #d6dbdc): studio set dressing.

## Pending render notes

- To review: the booleans, the materials and the look of the seven expressions of the two-phone head (not rendered yet).
- The iPhone dimensions (67.1 × 138.3 × 7.1 mm, active area, camera and Home position) are a placeholder: measure the real ones.
- The Home buttons, the Lightning ports and the iPhone speakers sit at the short ends of the phones and are not drawn in the render.
- The top lid of the capsule comes out black with radial streaks instead of fabric; it looks like a UV problem at the lid pole.
- The lidar band looks dark brown and not matte red, because the glass and the black core hide the red band.
