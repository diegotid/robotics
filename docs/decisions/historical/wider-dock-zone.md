# Decision: the charging zone goes in a wider place

> **Historical — 24 Dec 2026.** The original base and docking/parking geometry are superseded; no dock is required for Turtle Duo V1. See [the current project direction](../../../README.md).

## TL;DR

Original parking/docking study called for a wider turn area; its specific bay and reverse-exit assumptions are superseded, with no dock in Turtle Duo V1.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Decided:** 21 December 2026. **Status:** decided in principle; the exact spot is still to be chosen, and the decision is revisited if the chosen spot cannot meet the width below.

**Update of 23 December 2026.** No dock is built in the first version; the base is charged by hand (`v1-scope.md` (23 Dec scope, pending publication)). The wider spot below still applies to where the base is charged and where it parks, so the robot does not have to turn in 40 cm. The dock-specific targets (docking approach, reverse exit from a bay) apply only if a dock is added later.

## Context

The home-route survey ([`home-route-survey.md`](../../platform/historical/home-route-survey.md)) found that the tightest place of the route is the current charging point, 40 cm wide. The base is 290 mm wide with its tires, so it has about 55 mm each side, and it has to leave the dock and turn there.

The synthetic narrow-route simulation ([`NARROW_RESULTS.md`](../../../apps/sim-env/phase1/NARROW_RESULTS.md)) showed what that costs:

- With the nominal planner radius (0.17 m) and the coarse grid, Nav2 found no plan out of the dock; only a finer grid (0.015 m) did.
- The exit worked only as a scripted reverse manoeuvre, with 55 mm clearance each side, and the stop polygon in front had to be shortened from 0.40 m to 0.25 m to allow the turn. That change is a simulation candidate and has not been validated for the real robot.
- Full navigation from the dock failed in 3 of 3 valid runs, before the first passage, and the cause was not isolated.

## Decision

The charging zone will be placed in a spot wider than the current one, so that the robot does not have to leave the dock and turn in a 40 cm space. I will arrange that spot in the home.

Targets for the chosen spot **[H]**, to be confirmed with the real base:

| Item | Target | Why |
| --- | --- | --- |
| Clear width at the dock | At least 65 cm, the width of the narrowest turn area of the survey | Leaves about 18 cm each side of the 290 mm base, the planner radius and the turn |
| Free circle for turning | At least 60 cm in diameter | The swept circle is about 0.30 m; this leaves room for localization error |
| Approach | A straight run of at least 60 cm in front of the dock, without a rug edge | Docking approach and reverse exit stay simple |
| Surface | Flat; no rug edge within the docking run | The 7 mm rug edge is the design case for the drive, not for the dock |
| Outlet | Reachable without crossing the passage | Charging cable and dock |

The exact location is not recorded in the repository; it stays in the local survey file.

## What it changes

- The 40 cm point is no longer the design case for the dock, and the reverse exit from it is not a requirement.
- The simulation of the narrow route is not continued: the failures there came from a very tight start that this decision removes, and the remaining passages (65 cm doors) are better tested on the real robot with its real lidar and map in the navigation phase.
- Requirements that stay: the base is 290 mm wide, the doors of 65 cm still have to be crossed, and the stop polygon is not shortened for the real robot until the braking distance is measured.

## Revisit when

- No spot reaches 65 cm of clear width and a free circle of 60 cm: then the dock has to be designed for a reverse exit, and the narrow-route work resumes.
- The real robot cannot cross the 65 cm doors: the base width or the planner parameters change, not the dock.
