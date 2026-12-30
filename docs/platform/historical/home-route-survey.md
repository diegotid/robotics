# Home route survey: what to measure before buying block A

> **Historical — 24 Dec 2026.** Original route survey procedure and purchase gate; reusable measurement method only, not a Turtle Duo route or acceptance requirement. See [the current project direction](../../../README.md).

## TL;DR

Archived route-survey template identifies floor, clearance, drop, slope and connectivity measurements while protecting household details; it does not define the current Turtle Duo acceptance criteria.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Procedure and template for measuring the real corridor to play-corner route. It closes the first purchase gate in [`phases.md`](phases.md): block A is bought only when "the home route is measured (thresholds, widths, drops)". The numbers it produces also set the dimensions of the simulated world, so the simulation stops being synthetic.

**Status:** proposal. Nothing has been measured. Values marked **[H]** are hypotheses taken from the phase 1 simulation, not requirements. **Privacy:** the repository gets only this template and, at most, generic results (for example "3 thresholds, tallest 18 mm"). Everything that identifies the home (room names, plans, photos, exact dimensions with a floor plan) goes in the private route survey, which Git ignores (`*.local.md`).

## What the robot needs to know

| Topic | Why it matters | Reference from the design |
| --- | --- | --- |
| Thresholds and steps | Decide wheel size, torque and caster; the simulation showed a square 15 mm step stopped a 20 mm support and that ramps solved it | Wheels of at least 90 mm for 1 to 2 cm ([`custom-base.md`](custom-base.md)); caster of at least 30 mm ([`tip-over-stability.md`](../../design/historical/tip-over-stability.md)) |
| Corridor and door widths | Nav2 needs the footprint plus a margin; narrow places stop the plan | Simulated base 290 mm wide with tires; planner radius 0.17 m and inflation 0.4 m in the simulation, in a 1.2 m corridor **[H]** |
| Turning room | The base turns in place; it needs the swept circle free | Base diameter 250 to 300 mm |
| Drops and stairs | Autonomy near a drop is forbidden without tested edge sensors | `custom-base.md` safety section |
| Floor types and rugs | Slip, rolling resistance, caster drag, odometry error | Wheel odometry was calibrated on a smooth rigid floor only |
| Slopes and ramps | Torque and tip-over | Tilt test in `tip-over-stability.md` |
| What the lidar sees | A 2D lidar sees only one plane; glass, mirrors, black or shiny surfaces and anything below or above that plane can be invisible | Simulated lidar plane at about 0.21 m **[H]** |
| Wi-Fi along the route | The link criterion applies where the robot actually goes | Procedure in [`wifi-network.md`](../wifi-network.md) and the probe in [`apps/ros2-link`](../../../apps/ros2-link/README.md) |
| Where it must not go | No-go zones are part of the map | `phases.md`, phase 3 |
| Charging spot and sockets | Dock position and approach space | `phases.md`, phase 5 |

## Tools

A tape measure, a rigid ruler or caliper for thresholds, a phone level for slopes, a phone camera for your own notes (not for the repository), masking tape to mark points, a bright torch to check how a surface reflects, and a laptop or phone to run the Wi-Fi probe. No purchases.

## Procedure

1. **Define the route.** Pick the start (where the robot lives), the play corner and the corridor between them. Draw it on paper with a rough scale; mark every doorway, threshold, rug, corner and furniture edge on it. Keep the paper; it is the source for the simulated world.
2. **Number the points.** Tape a number at each point to be measured. Use the same numbers in the table below.
3. **Measure each point** (all in mm, three readings, keep the smallest clearance and the tallest step):
   - Clear width between the closest objects, at robot height (from the floor to 400 mm) and at lidar height.
   - Threshold height, depth and whether it has a ramp or a square edge; for rugs, the edge height and the pile height.
   - Floor material, and whether it is smooth, textured or soft.
   - Slope in degrees along the route and across it.
   - Any drop, stair or step down within 1 m of the route, with the distance to the edge.
   - Free circle diameter at each place where the robot will turn.
4. **Walk it as the lidar.** At lidar height, note glass, mirrors, thin legs (chairs, tables, plants), cables, curtains, and anything lower than about 0.2 m that a flat scan can miss; these are where the proximity stop and the bumper matter.
5. **Measure the link on the route.** With the Pi powered at the planned height, run the probe along the route and at the play corner: signal, RTT p50, p95, p99 and the longest silence, as in `wifi-network.md`. Note the points where it is worst.
6. **Record the dynamic parts.** Doors that open, pets, children's toys, chairs that move; mark them as variable and decide whether the robot should stop or avoid.
7. **Mark the keep-out zones and the dock spot.**

## Record

One row per point. Keep the version with real values in the private route survey.

| Point | Type (door, threshold, rug, corner, drop, turn area) | Clear width | Step height / pile | Slope | Floor | Drop within 1 m | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | |

## Decisions the survey feeds

| Decision | Question | Rule of thumb to confirm **[H]** |
| --- | --- | --- |
| Wheel diameter and torque | Tallest threshold or rug edge | If it is above about 20 mm, plan a ramp or a bigger wheel; otherwise calculate stall torque from `bom.md` datasheets |
| Caster | Smallest caster that crosses the tallest step | At least 30 mm, and check the step against the caster, not only the wheel |
| Whether the route is feasible | Narrowest passage against the base width plus margin | The simulation used a 1.2 m corridor; narrower passages are untested, so test the narrowest real width in the simulation before relying on it |
| Edge sensors | Any drop near the route | Required before autonomy there |
| Compute variant | Link quality at the worst point | Use the criteria from `wifi-network.md` and the outage results in [`command-freshness.md`](command-freshness.md): outages above 0.5 s stop the robot, and above about 2 s make navigation fail in the simulation |
| Route or dock changes | Anything the survey rules out | Change the route, not the robot, if it is cheaper |

## Feeding the simulation

When the survey is done, update the world generator (`apps/sim-env/phase1/worlds/make_world.py`) with the measured widths, thresholds and rugs (as ramps or friction patches), and repeat the navigation and outage tests on that world. Until then the world is synthetic and the results say nothing about this home.

**Done when:** every point of the route has a row, the narrowest width, the tallest step and any drop are written down, the Wi-Fi probe has run at the worst point, and the table above has an answer for each decision.

## Unverified

- Every **[H]** value, especially the 20 mm and 30 mm figures and the planner margins.
- How the real robot behaves on rugs and soft floors; the simulation only used a smooth rigid floor.
- The lidar plane height of the real robot.
