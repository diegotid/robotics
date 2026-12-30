# Decision: scope of the first version

> **Historical — 24 Dec 2026.** This 23 December scope predates Turtle Duo. The fixed two-phone face, commercial chassis and local safety policy supersede its tilt servo, custom drive, lidar and navigation assumptions. See the [current Turtle Duo baseline](../../platform/turtle-duo.md).

## TL;DR

The 23 December scope cut dock, rug crossing, pan and extra sensing from the custom-base V1; the later fixed-face Turtle Duo design supersedes that scope.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Decided:** 23 December 2026. **Status:** decided for the first version. Each item says when to revisit it. The cost reasoning stays in the local budget notes; this file records only the technical scope, so the other documents can link to it.

## What the first version does not have

| Item | First version | Consequence | Revisit when |
| --- | --- | --- | --- |
| Charging dock | Not built. The base is charged by hand. The wider charging zone of [`wider-dock-zone.md`](wider-dock-zone.md) still applies to the spot where it is charged | No automatic return to charge; no dock marker, no docking approach in navigation | The robot has to run unattended for days |
| Rug crossing | The robot never crosses a rug. Rugs are keep-out zones in the Nav2 map | The 7 mm rug-edge case of [`drive-torque.md`](../../platform/historical/drive-torque.md) no longer sizes the drive. The ESP32 must detect a stall (motor current or encoder) and stop, because a 2D lidar does not see a 7 mm edge | A route of the home needs a rug to be crossed |
| Head pan | Tilt servo only (±20°). The base turns to look at someone | The head cannot turn by itself. Turning in place at about 2 rad/s (a calculation, not a measurement). No pan servo, bearing, pan plate or pan ring | The robot has to look at a speaker without turning the base |
| Navigation camera, IMU, floor edge sensors | Not bought. The iPhone 7 camera is used; yaw comes from wheel odometry and the lidar; the earlier operating envelope excludes level changes | No second camera, no gyro correction of turns, no drop detection | A needed view is not covered; odometry plus lidar drifts in turns or the robot tips; the route gains a level change |

## What changes in the hardware

- **Motors:** 12 V gearmotor with encoder at about 66 rpm (Aslong GB37-520B class) instead of 100 rpm. About 0.31 m/s without load with 90 mm wheels. Rated torque, stall current and encoder type are not confirmed and must be measured on arrival.
- **Caster:** small, since no rug edge has to be crossed. Its height must match the drive wheels.
- **Lidar:** the STL-06N is the lowest-cost candidate, subject to the checks in the local notes (supply, UART levels, pinout, cable, mounting height, scan data on real hardware). The fallbacks are the D500 kit and an LD19.
- **Battery:** a 12.8 V 6 Ah LiFePO4 pack is an accepted option, with about 77 Wh against 128 Wh for 10 Ah. Its BMS cut-off (6 A) must be checked against the motor stall current.
- **Driver:** Cytron MDD10A (dual channel, 10 A continuous per channel).

## What does not change

The architecture, the design principles and the stop chain stay as they are: the agent proposes and the controller validates; stopping is physical and local; text from outside is untrusted data. The pan design of [`multi-screen-head.md`](../../design/historical/multi-screen-head.md) is kept as an option, not as part of the first version.
