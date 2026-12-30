# Head cabling: power, data and servos

> **Historical — 24 Dec 2026.** Original powered-head cabling; fixed mounts and new wiring need separate validation. See [the current project direction](../../../README.md).

## TL;DR

Original head cabling proposal routes two Lightning leads and servo power with strain relief and service loops; fixed-face Turtle Duo requires its own wiring validation.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Scope of the first version (23 December 2026).** The first version builds the tilt axis only: the pan servo, bearing, plate and ring are not built, and the base turns to look at someone (`v1-scope.md` (23 Dec scope, pending publication)). Everything below about pan, ±90° and the pan stage is the design to add later, not part of the first build.

**Status:** proposal, 12 December 2026. Nothing here is built or measured. Tags: [F] fact, [E] estimate, [A] assumption, [R] recommendation, [?] unverified. Coordinates as in [`multi-screen-head.md`](multi-screen-head.md) (mm, Z up, +X front, +Y left).

## Summary

Two Lightning cables (one per phone) and one 3-wire servo lead go from the head to the body through the neck and the pan bore. Phase 4 uses **power-only** cables and Wi-Fi for data; USB data is a phase 5 option with an **open risk** (data and fast charging on one cable are not verified together). Each cable ends in a **right-angle Lightning plug pointing backward**, held by a **printed clamp**, runs through a channel behind the phone to the spine, and crosses the joints with a service loop. A detachable inline connector sits at the neck so the head can be removed.

## Requirements

1. The plug must stay seated under vibration, tilt, pan and a bump of the head. Lightning retention is friction only [F]: the cable cannot hang from the plug.
2. The cable must not protrude in front of the screens or beyond the head width (138.3 mm), and must not touch the speaker or microphone openings of the iPhone 7 ([`iphone-head-sensors.md`](iphone-head-sensors.md)).
3. The bundle must survive tilt ±20° and pan ±90° for the life of the robot, with no pinch point at the neck–lid interface.
4. Each phone must be removable without cutting anything (battery inspection, replacement, emergencies).
5. Power: each phone has its own charge switch (C7); the servo supply is separate (C13) and sits behind the physical stop.
6. Ventilation: keep the air gap behind each phone ([`multi-screen-head.md`](multi-screen-head.md#cabling-and-power)).

## Signals and wires

| Link | Wires | From → to | Phase | Notes |
| --- | --- | --- | --- | --- |
| Phone power, upper (iPhone 7) | Lightning cable, 5 V (charge signaling on the C7 output) | C7 output 1 → upper phone, −Y end | 4 | Power only |
| Phone power, lower (iPhone 6s) | same | C7 output 2 → lower phone, +Y end | 4 | Power only |
| Tilt servo | 3 wires (signal, 5–6 V, GND), 3-pin connector | ESP32 / C13 → tilt servo on the pan stage | 4 | Pan stage rotates with the head: the lead passes the pan bore |
| Pan servo | 3 wires | ESP32 / C13 → pan servo in the body | 4 | Does not cross any joint |
| Phone data (option) | The same Lightning cables, plus USB to the SBC | SBC → each phone, via a hub | 5 | See [Data and charging on one cable](#data-and-charging-on-one-cable) |

The pan servo and its supply stay inside the body, so only the **two Lightning cables and the tilt servo lead** cross the pan joint.

## Path (phone → body)

1. **Plug.** A right-angle (90°) low-profile Lightning cable (C10) enters the phone at its short end. The upper phone's plug is at y ≈ −69 and the lower one's at y ≈ +69 (the lower phone is rotated 180°). The cable leaves **backward (−X)**, away from the screen [R].
2. **Space.** The plug and the first centimetres of cable lie behind the phone's back face (x = 26). There are 16 mm between that face and the spine face (x = 10), and 26 mm from the phone back to the axis. Beyond the phone ends nothing limits the depth. The plug body, its right-angle boot and the bend radius of the cable are **not measured** [?]: confirm with the real cable that the plug and the cradle clamp fit in that depth.
3. **Clamp.** A printed clamp at the cradle end holds the plug body and the first ~15 mm of cable (see [Strain relief](#strain-relief)).
4. **Channel.** A groove or covered channel behind the phone, on the cradle, carries the cable along the back toward the spine at y = 0 (up to ~69 mm), then down the spine's side to the pan stage. Cable clips every ~30 mm; a printed cover hides the run [R].
5. **Spine.** Both cables join in one bundle (sleeve, C12) beside the spine and run down inside the neck.
6. **Tilt loop.** At the tilt axis (z = 224) the bundle forms a service loop with enough slack for ±20° (see [Service loops](#service-loops)).
7. **Detachable connector.** Inline USB-A couplers (C11) at the neck bulkhead, on the pan stage. Anything above it turns with the head.
8. **Pan bore.** The body-side leads pass through the central bore of the pan stage (≥ Ø25 mm) and hang in a free span of ≥ ~80 mm [E] before a fixed anchor in the body, so the pan twist spreads along a length instead of concentrating at one point.
9. **Body.** The leads reach the C7 supply and the ESP32.

## Strain relief

- The plug is held by a **printed two-piece clamp** (PETG) that grips the plug's shell and the cable jacket, with a screw. The phone's connector then takes only insertion force, not cable pull.
- Add a rubber boot or heat-shrink at the cable exit of the clamp so the bend is not sharp.
- The clamp must leave the phone removable: the phone slides out of its rail in the direction **opposite to the plug** ([`head-frame-brief.md`](head-frame-brief.md)), after unscrewing the clamp and unplugging.
- Test: pull 10 N [A] on the cable along its axis and across it without the plug moving or the phone charging flickering.

## Service loops

| Joint | Motion | Loop proposal [E] |
| --- | --- | --- |
| Tilt (z = 224) | ±20°, bundle ~25 mm off the axis in front or behind | Loop of ~60–80 mm of extra free length; keep the bend radius ≥ 15 mm [?] (check the cable's rating) |
| Pan | ±90° twist | Free span ≥ ~80 mm below the stage; ±90° over 80 mm is ~1.1° of twist per mm of cable. The physical stops at ±90° prevent any over-twist |
| Head removal | Pull the head up ~100 mm | The connector at the neck allows it; body-side leads are fixed |

These are estimates: a cycle test (below) decides.

## Data and charging on one cable

**Open risk [?].** Phase 5 (variant T) wants a USB data link to each phone (`usbmuxd`) over the same Lightning cable that charges it. The consequences are not verified:

- When a Linux host is on the data lines, the phone may negotiate 500 mA instead of the 1–2 A the signaling dividers advertise, so it may charge too slowly (see [`iphone-head-sensors.md`](iphone-head-sensors.md#5-power-and-thermal)).
- The C7 board puts Apple charge signaling resistors on D+/D−, which conflicts with a data connection on the same cable.
- The Pi Zero 2 W has **one** USB data port: a hub and a micro-USB OTG adapter (C14) are needed for two phones. Few hubs switch power per port, and the Zero 2 W is not on the uhubctl list I found.

Options, in order of preference [R]:

1. **Keep Wi-Fi** in phase 5 if the measured latency meets the L1 reflex target; do not buy C14.
2. **Data cable with charge signaling handled on the host side** (a USB hub or adapter that presents the charging signature to the phone while passing data): needs a test with the real hub.
3. Move the SBC or a hub into the head: out of scope (weight, heat).

Test before phase 5: one phone on a USB data link to a Linux SBC with an inline USB power meter, record the charge current with and without the signaling, and the thermal behaviour over an hour.

## Servo wiring

- Tilt servo: 3-wire lead through a 3-pin connector at the neck bulkhead (C11), so it detaches with the head. Signal 3.3 V from the ESP32 [A]; the servo supply is C13.
- Both servos are enabled through the **physical stop** (principle 2): the controller limits angle and speed; the stop removes servo power regardless of software.
- Physical stops on the pan plate at ±90°; tilt limits ±20° by software and printed stops.

## Tests (before closing the frame)

1. **Fit:** real cable, plug clamp and phone on a printed mock-up; plug removable and seated with the phone in its cradle.
2. **Pull:** 10 N [A] on the cable.
3. **Flex and twist cycle test:** the bundle on a test rig for tilt ±20° and pan ±90°. Target: **≥ 50,000 cycles** [A: a robot that looks around a few hundred times a day] without increased contact resistance or broken wires; the phone keeps charging at its normal rate.
4. **Pinch check:** no fabric or finger trap at the neck skirt, the pan ring or the lid cut-out with the head at any pan and tilt.
5. **Charge current:** phone charge current with the real cable and C7 signaling.

## What goes into the BOM

C10 (3 right-angle cables, one spare), C11 (inline USB-A couplers and the 3-pin servo connector), C12 (sleeve, ties, grommets and clamps), C13 (servo supply), and in phase 5 only, C14 (hub and OTG, outside the totals). See [`bom.md`](../../platform/historical/bom.md#block-c--head-and-voice-phase-4).

## Open points

- Measure the plug and boot size of the chosen right-angle cable and confirm it fits behind the phone.
- Confirm the right-angle cable exists in ~30 cm and in a flexible version; no verified price yet.
- Cycle test result (twist and flex).
- Charge current with data attached (phase 5).
- Design the clamp, the channel and the neck connector in the frame ([`head-frame-brief.md`](head-frame-brief.md)).
