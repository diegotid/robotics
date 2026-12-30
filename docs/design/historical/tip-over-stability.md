# Stability and tip-over: design reference

> **Historical — 24 Dec 2026.** Stability study of the original base. The method is reusable; its geometry and limits do not establish Turtle Duo stability. See [the current project direction](../../../README.md).

## TL;DR

Estimated stability study of the original chassis examines support polygon, centre of mass and tipping under braking/contact; actual Turtle Duo geometry and tests are separate.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Status: preliminary analysis with **estimated (E), unmeasured** masses and heights. Date: 12 December 2026. It serves as input for other tasks: placement of the drive axle, the battery and the caster wheel; acceleration limits in firmware; bumper travel; tilt test. Head geometry and masses are in [`multi-screen-head.md`](multi-screen-head.md); chassis and bill of materials are in [`custom-base.md`](../../platform/historical/custom-base.md) and [`bom.md`](../../platform/historical/bom.md).

Render convention (`renders/blender/robot_render.py`): mm, Z up, +X front. "E" marks an unmeasured estimate.

## Problem

Two drive wheels with the axle at x = 0 (centers y = ±158, Ø90) and a single caster wheel behind (x = −110). The support polygon is the triangle of drive wheels plus caster. **The front has no support**: its edge is the axle line. If the global CM falls at x ≈ 0, it sits on that edge and there is no margin. A hard stop, a bumper impact (x 138–152) or a downhill ramp makes it pitch forward.

## Formulas

With d = distance of the global CM behind the axle and h = height of the global CM:

- **Maximum deceleration before tipping:** a_max = g · d / h.
- **Downhill ramp angle that tips it:** θ = atan(d / h).
- **Load distribution with the axle a distance a in front of the CM and the caster 110 mm behind:** fraction on the caster = a / (a + 110); the rest goes on the drive wheels.
- **Braking against a rigid obstacle** with soft bumper travel s at speed v: a = v² / (2 s).
- **CM shift from moving a mass:** Δx = m · Δxᵢ / M.

## Starting data (E)

| Item | Value | Source |
| --- | --- | --- |
| Base | 3.5 kg, CM at z = 100 mm | `multi-screen-head.md` |
| Head | ~0.35 kg (330–360 g, two landscape iPhones and no LED matrix; the figures below use 0.35 kg and change by less than 1 mm), CM at z ≈ 318 mm and ~26 mm in front of the axis | `multi-screen-head.md` |
| Global CM | z ≈ 120 mm | `multi-screen-head.md` |
| Total height | 393.2 mm | `multi-screen-head.md` |
| Mass target | ≤ 5 kg | `multi-screen-head.md` |

## Reading

1. **The head is not the horizontal lever.** With 0.35 kg at 26 mm in front of the axis, it pushes the global CM ~2 mm forward (0.35 · 26 / 3.85). The head can now pan (±90°): the same ~2 mm offset can point sideways, where the track is wider (wheels at y ≈ ±158 mm), so the worst case stays the forward one. The pan stage and servo add ~0.1 kg low in the body (E), which does not change the reading. With the tilt axis at the base and ±25°, the head CM (~94 mm above the axis) advances about 37 mm more (geometric estimate): another ~3 mm. In the worst case, ~6 mm of margin lost. Moving the head back to recover them does not justify the redesign; it may still be decided for servo torque (pending decision in the head document).
2. **The head does raise the CM.** It takes it from ~100 to ~120 mm, which cuts ~20 % of the tip-over limit. The 400 mm height is fixed (the head now ends at 393.2 mm), so the base mass has to come down.
3. **The base masses dominate.** Each 1 kg of battery moved 50 mm backward shifts the CM ~12 mm, about four times what the head would give.

## Recommended decisions

1. **Battery and heavy masses rear and low.** Behind the axle and as close to the ground as possible.
2. **Axle 50–60 mm in front of the CM.** With a = 60 mm the caster carries ~35 % and the drive wheels ~65 % (E): there is plenty of traction. The tip-over limit rises to ~4 m/s² (with 6 mm lost to the head: g · 54 / 122 ≈ 4.3 m/s²) and to ~26° on a ramp (E). With only 30 mm the limit stays at ~1.9 m/s² and ~11° (E), which is little: a home ramp of ~10° is already close.
3. **Firmware deceleration limit** ≤ ~1 m/s² as a starting value (×2 margin over the limit calculated with 30 mm).
4. **Bumper travel ≥ 30–40 mm** and limited speed near obstacles. At 0.4 m/s with s = 20 mm the result is ~4 m/s²; with s = 40 mm, ~2 m/s². This is the real remaining case: an impact against a rigid obstacle.
5. **Quality caster:** ≥ Ø30 mm or a large ball. With more load on the caster it drags more when turning in place and gets stuck sooner on thresholds and carpets: check on a prototype.
6. **Front anti-tip skid: plan B.** It is not included by default. If the tilt test fails, a skid with ~5 mm of clearance above the floor is added, which costs a few euros. **Reserve the space in the front design** so it can be added without redoing the chassis.

## Tilt test (before deciding on the skid)

With the robot loaded and the real masses, tilt the chassis forward until the caster lifts or the drive wheels lose support, and record the tip-over angle.

- Criterion: **≥ 20°** at rest and braking at maximum speed without noticeable pitching. With that, no skid is needed.
- If it fails: increase d (move the axle forward, move the battery back), or add the skid.
- Repeat with the head tilted ±25°, panned 90° (side tip-over) and with the battery in its final position.

## Render

`renders/blender/robot_render.py` places the drive axle at x = +60 mm (decision 2 with a = 60 mm) and leaves the caster at x = −110. The `--axle-x N` option changes the axle position (0 = the previous one). The render does not yet show the anti-tip skid, the bumper travel or the battery.

## Pending

- Weigh the real components (battery, motors, computer, head) and recalculate the global CM and d.
- Choose the battery and its position; fix the drive axle after measuring d.
- Define the useful bumper travel and the speed limit near obstacles.
- Decide the position of the head tilt axis (see `multi-screen-head.md`), because it changes the horizontal CM in the worst case.
- Run the tilt test on a prototype; decide on the skid from the result.
- CM and tip-over limit spreadsheet with masses as parameters (not created).
