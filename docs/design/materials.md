# Materials and origin of each part

Reference render: [`robot_final.png`](../../renders/blender/robot_final.png), generated with [`robot_render.py`](../../renders/blender/robot_render.py) (proposal B · neck and head). The image shows the three-screen head. Script options: `--cap`, `--no-visors`, `--expression`, `--expressions` (head, see `multi-screen-head.md`), `--axle-x` (drive axle position, see `tip-over-stability.md`) and `--grille` (body speaker grille, not modeled by default).
A part is each piece that changes color relative to its neighbors or sticks out of the shape, such as the bumper.

## Origin legend

| Label | Meaning |
|---|---|
| **Purchased** | Bought already in that form. |
| **3D printed** | Printed. Unless stated otherwise, the material is matte PETG. |
| **Self-built** | Assembled, cut or covered by hand from parts or raw material. |
| **Flexible** | Flexible material shaped by hand (fabric, sheet). |

The **Basis** column indicates where the decision comes from: a document in the repo (`bom.md`, shell canvas) or **proposal** when it is a suggestion from the author with no backing in the repo and therefore to be confirmed.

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
| Pleated neck, Ø60 × 24 mm, 2 folds | `Fabric_neck`, #2a7f79, 1.4 mm weave | 4-way stretch fabric with elastane, matte finish | **Flexible**: you cut, sew and fold it by hand | `B-bellows`, `B-section` (tension ring); shortened from 80 to 24 mm; total height 397 mm ([`multi-screen-head.md`](multi-screen-head.md)) |
| Neck collars | `PETG_dark`, #202a2d, matte | PETG, with a perimeter clip to hold the fabric | 3D printed | `B-bellows`: "frame printed in PETG, with perimeter clip" |
| Tilt servo (inside the neck, not visible) | — | One tilt servo; the horizontal turn is done by the base | **Purchased** | `bom.md` C4 |
| Main frame (20 × 20 spine) and three branches (two eye, one mouth) | `PETG_dark`, #202a2d, matte | PETG | 3D printed (service) | `bom.md` C8; [`multi-screen-head.md`](multi-screen-head.md) |
| Visors (2), with legs that drop 10 mm (script default; removed with `--no-visors`) | `PETG_slate`, #4b6367, matte | PETG or ASA/ABS | 3D printed (service) | Proposal; `multi-screen-head.md` |
| Half-tube cap of 178 mm, closed at both ends, with two slots and a 10 mm visor (`--cap` option, replaces the visors) | `PETG_slate`, #4b6367, matte | PETG or ASA/ABS, with a foam or TPU strip in the slots | 3D printed (service) | Proposal; `multi-screen-head.md` |
| Lower phone tray (with `--cap`; bar and two 4 mm brackets per phone, lower edge left free) | `PETG_dark`, #202a2d, matte | PETG | 3D printed (service) | Proposal; `multi-screen-head.md` |
| Two upright eye phones, iPhone 7 and 6 (67 × 138 × 7 mm) | `Phone_body`, #0b1214, semi-gloss | The iPhones the author already owns | **Purchased** (already owned) | `bom.md` C3 |
| Eye screens (active area of 58.5 × 104 mm) | `Screen` and `LED_face`, emissive | Phone screen; the eyes are software, with seven expressions (`happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`) | Not a material | `bom.md` C3 |
| Mouth LED matrix, 128 × 32 mm (32 × 8 LEDs), 20 mm in front | `PCB_matrix`, `LED_off` and `LED_face` | Four 8 × 8 modules with MAX7219 or similar | **Purchased** | `bom.md` C6 |
| Front cameras (one per phone) | `Sensor_IR`, #111416, glossy | Those of the phones | Included in the phones | `android-face.md`; the navigation camera (B3) is not modeled |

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

- To review: the booleans, the materials and the look of the seven expressions of the three-screen head.
- The iPhone dimensions (67 × 138 × 7 mm, active area, camera and Home position) are a placeholder: measure the real ones.
- The Home buttons, the Lightning port and the iPhone speaker sit behind the mouth and are not visible in the render.
- The top lid of the capsule comes out black with radial streaks instead of fabric; it looks like a UV problem at the lid pole.
- The lidar band looks dark brown and not matte red, because the glass and the black core hide the red band.
