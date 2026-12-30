# Synthetic narrow-route simulation, 21 December 2026

> **Evidence — 24 Dec 2026.** Synthetic original-base narrow-route results, not Turtle Duo navigation or safety validation. See [the current project direction](../../../README.md).

## TL;DR

Simulations tested narrow passages, a scripted reverse exit and navigation settings for the original chassis. They did not demonstrate autonomous docking or validate Turtle Duo.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../../docs/platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

This is an arbitrary synthetic layout, not a household floor plan. Only the numeric width and edge parameters in `worlds/make_narrow.py` constrain it. Passage lengths, arrangement, spawn and goal are invented. The original corridor generator, nominal Nav2 YAML, saved map and retained phase 1 results are preserved.

## What was run

The new world has a bay, a reverse exit, a turn area, numbered passages and two upward square edges. Raised rigid surfaces continue to the end; there are no drops or departure ramps. The saved occupancy map is analytically rasterized from the synthetic wall collisions at lidar height; it is not a measured map or a SLAM mapping result. AMCL uses the existing initialization and tuning.

The exit is an explicit scripted operator fixture, with odometry heading correction and fixed simulation-time durations, followed by NavigateToPose to the end. It is not autonomous dock recognition, a Nav2 reverse planner, or a charging/docking test. Nav2 navigation trials retain the velocity smoother, collision monitor and wall-time watchdog. Only the watchdog owns the base command. The new clean profile uses no link replay, noise or final freshness gate; the retained link/gate tests were not rerun. Ground truth judges motion and projected collision clearances, never steering or localization.

Both support diameters crossed the first edge in rigid contact tests. Mass, friction coefficients, tire geometry and nominal 5 mm support clearance are retained; changing radius changes the support mounting height and sphere inertia. These are fixed sliding spheres, not rolling/swivelling casters. Crossing establishes geometry in this solver, not grip, motor torque, caster grip, rug deformation or rolling resistance.

The legacy flat `test` passed all 10 checks. A separate opt-in wrapper ran that same test with the stricter timing audit; the original rest-only average is retained as a setup check and is not counted as a timing-valid narrow experiment.

## Parameter findings

The nominal robot radius 0.17 m, inflation radius 0.4 m and default footprint padding 0.01 m failed the dock planning request on the 0.05 m grid (ComputePathToPose error 208). Raw costmaps show an isolated cleared start cell region surrounded by inscribed-cost cells. Radius 0.16 m and inflation 0.39 m separately still failed. Inflation is a graded cost field, not a rule that forbids every passage narrower than twice its radius.

A 0.025 m grid still failed the dock plan. A 0.01 m grid found plans but exhausted three timing-invalid attempts. A 0.015 m map and both costmap resolutions found a timing-valid dock plan while retaining radius, padding and inflation. A 0.02 m grid with padding removed also found a timing-valid plan, but spends 10 mm of padded margin per side; it is retained as an alternative, not the selected candidate. The selected finer grid spends no geometric footprint clearance and increases cell count/CPU demand. This is the coarsest tested successful grid with nominal radius and padding; the exact resolution boundary was not established.

Three added logger setup attempts failed before motion when a list name was reused for lifecycle requests. Their missing reports are marked unmeasured, not timing-valid or physical navigation evidence. The logger was corrected before the final three-slot benchmark.

The nominal StopFront polygon blocked the exit turn. Front extents 0.35 m and 0.34 m also blocked it; 0.28 m allowed the exit, but a later Nav2 rotation stopped against the outer wall. The final candidate uses 0.25 m, chosen to fit rotation close to the turn-area centre. This reduces forward stop-polygon reach by 150 mm compared with 0.40 m. The polygon still has lateral half-width 0.19 m and rear extent 0.18 m. It is a simulation candidate, not a validated production safety change; the exact smallest working polygon was not established.

With the original marking range, Nav2 failed planning after the exit despite an initially connected wall-only route. The final costmap developed a blocking scan-derived barrier in otherwise free route space. The chassis settled near 0.056 rad pitch while navigation TF stayed planar. This supports a scan-projection limitation; the precise rendering/return source was not isolated and floor returns are not proven. The candidate limits global obstacle marking to 3.5 m (previously 10 m), retaining full saved-map walls and the existing raytrace range. This loses 6.5 m of dynamic-obstacle marking range. It does not repair lidar/tilt estimation.

These are the smallest tested alternatives described above, not a globally minimal tuning proof. No valid failure was replaced by a later success under the same setup.

## Every attempt

Acceptance requires overall RTF and every complete consecutive 10 s wall-time window >=0.95, without rounding. A dash means no complete window or no active NavigateToPose CPU interval. Short planning diagnostics are not long-window timing evidence. Invalid attempts remain in the journal and are retried up to three times per slot; a valid failure consumes its slot. CPU is duration-weighted over complete approximately one-second intervals inside the NavigateToPose action window, includes AMCL and the collision monitor, and retains per-PID/start-time and group details. Startup, scripted exit and settling are excluded from that action CPU figure, but included in measured RTF.

| Attempt | Physical / requested check | Timing valid | Overall RTF | Min 10 s | Nav2 mean / peak cores |
|---|---|---|---:|---:|---:|
| narrow-flat-r1-a1 | legacy test pass; windows unmeasured | unmeasured | 0.9999 | — | — |
| narrow-flat-strict-r1-a1 | pass | True | 0.9992 | 0.9991 | — |
| narrow-edge30-r1-a1 | pass | True | 0.9977 | 0.9981 | — |
| narrow-edge50-r1-a1 | pass | True | 0.9979 | 0.9983 | — |
| narrow-dock-r1-a1 | pass | True | 0.9979 | 0.9984 | — |
| narrow-nav-nominal-r1-a1 | FAIL: turn outside bay | True | 0.9925 | 0.9879 | — |
| narrow-plan-nominal-r1-a1 | FAIL: dock plan available | True | 0.9853 | — | — |
| narrow-nav-front28-r1-a1 | FAIL: physical Nav2 arrival | False | 0.9302 | 0.8620 | 1.0223 / 1.5312 |
| narrow-nav-front28-r1-a2 | FAIL: physical Nav2 arrival | True | 0.9801 | 0.9536 | 0.9541 / 1.1128 |
| narrow-plan-radius16-r1-a1 | FAIL: dock plan available | True | 0.9634 | — | — |
| narrow-plan-inflation39-r1-a1 | FAIL: dock plan available | True | 0.9645 | — | — |
| narrow-plan-grid25-r1-a1 | FAIL: dock plan available | True | 0.9675 | — | — |
| narrow-nav-grid25-r1-a1 | FAIL: physical Nav2 arrival | True | 0.9820 | 0.9626 | 0.9171 / 1.1012 |
| narrow-plan-grid10-r1-a1 | pass | False | 0.8805 | — | — |
| narrow-plan-grid10-r1-a2 | pass | False | 0.9072 | — | — |
| narrow-plan-grid10-r1-a3 | pass | False | 0.9083 | — | — |
| narrow-plan-grid15-r1-a1 | pass | False | 0.9391 | — | — |
| narrow-plan-grid15-r1-a2 | pass | True | 0.9602 | — | — |
| narrow-plan-grid20-padding0-r1-a1 | pass | True | 0.9706 | — | — |
| narrow-nav-grid20-padding0-range35-r1-a1 | FAIL: Timeout: navigation result | True | 0.9914 | 0.9825 | 0.9183 / 1.0728 |
| narrow-undock-front35-r1-a1 | FAIL: turn outside bay | True | 0.9960 | 0.9981 | — |
| narrow-undock-front34-r1-a1 | FAIL: turn outside bay | True | 0.9935 | 0.9952 | — |
| narrow-nav-front25-grid15-range35-r1-a1 | FAIL: Harness logging error before motion; no timing report | unmeasured | — | — | — |
| narrow-nav-front25-grid15-range35-r1-a2 | FAIL: Harness logging error before motion; no timing report | unmeasured | — | — | — |
| narrow-nav-front25-grid15-range35-r1-a3 | FAIL: Harness logging error before motion; no timing report | unmeasured | — | — | — |
| narrow-nav-final-r1-a1 | FAIL: physical Nav2 arrival | True | 0.9925 | 0.9882 | 0.9390 / 1.0519 |
| narrow-nav-final-r2-a1 | FAIL: physical Nav2 arrival | True | 0.9927 | 0.9773 | 0.9257 / 1.0686 |
| narrow-nav-final-r3-a1 | FAIL: physical Nav2 arrival | True | 0.9949 | 0.9940 | 0.9195 / 1.0143 |

## Final candidate: three valid slots

Recorded valid slots: **3**, physical arrivals: **0**. Final candidate: Ø50 mm supports, radius 0.17 m, padding 0.01 m, inflation 0.4 m, map/local/global grids 0.015 m, StopFront front 0.25 m, global obstacle marking range 3.5 m.

| Slot | Result | Goal error m | Maximum route progress y m | Edges cleared | Nav2 samples / seconds |
|---|---|---:|---:|---|---:|
| 1 | FAIL: action 6, error 105 | 4.9728 | 0.2698 | [False, False] | 78 / 78.459 |
| 2 | FAIL: action 6, error 105 | 4.9641 | 0.2784 | [False, False] | 78 / 78.560 |
| 3 | FAIL: action 6, error 105 | 4.9938 | 0.2447 | [False, False] | 79 / 79.474 |

**Full-route result: 0/3 arrivals with valid timing.** All three dock plans and scripted exits passed, but navigation failed before the first passage. Neither edge was reached in these full-route trials. Logs show intermittent planning failures, collision-monitor STOP during recovery and controller progress failures, ending in action abort. Final costmaps were connected again in the offline checks of slots 1 and 2, so a persistent terminal planning barrier is not established. The exact contributions of localization, scan projection, map discretization and the fixed stop polygon remain unisolated. The tested changes are insufficient for end-to-end navigation; no working minimum retune has been established. The two support tests establish isolated first-edge crossing only, and the second edge remains physically unverified. Do not interpret these navigation failures as a measured motor-torque or rug-grip limit.

Nav2 process CPU (mean / sampled peak cores), using the same action windows:

| Process | Slot 1 | Slot 2 | Slot 3 |
|---|---:|---:|---:|
| amcl | 0.0756 / 0.0995 | 0.0759 / 0.0995 | 0.0778 / 0.0994 |
| behavior_server | 0.1004 / 0.1195 | 0.0998 / 0.1301 | 0.0974 / 0.1095 |
| bt_navigator | 0.1331 / 0.1588 | 0.1286 / 0.1580 | 0.1265 / 0.1494 |
| collision_monitor | 0.0737 / 0.0896 | 0.0741 / 0.0895 | 0.0722 / 0.0896 |
| controller_server | 0.1234 / 0.1493 | 0.1222 / 0.1394 | 0.1218 / 0.1393 |
| lifecycle_manager | 0.0853 / 0.0995 | 0.0838 / 0.0994 | 0.0851 / 0.0995 |
| map_server | 0.0687 / 0.0797 | 0.0680 / 0.1022 | 0.0663 / 0.0797 |
| planner_server | 0.1231 / 0.1394 | 0.1221 / 0.1394 | 0.1214 / 0.1394 |
| smoother_server | 0.0863 / 0.0995 | 0.0831 / 0.0995 | 0.0832 / 0.0994 |
| velocity_smoother | 0.0695 / 0.0895 | 0.0682 / 0.0797 | 0.0679 / 0.0796 |

## Clearances and limits

The standalone reverse fixture measured 55 mm on each bay side, using the full projected tire/body/support geometry and recorded 3D orientation. Its turn left/right minima were 162.3 / 181.0 mm. These are sampled geometric bounds, not force/contact or continuous-time guarantees. Each trial retains side-specific and conservative projected-AABB wall clearances in `narrow.json`; successful navigation additionally checks every passage and whole-route clearance. The physical tire width is 0.29 m; nominal circular planner radius adds 25 mm per side beyond that half-width, and default padding adds a further 10 mm. No radius reduction is recommended from these trials.

Still unverified: rug friction, pile deformation and rolling resistance, real caster grip and swivelling, motor torque/current/thermal limits, the real lidar and its mounting/tilt/noise/material response, the real dock and charging hardware, dock localization/recognition, real safety stopping distance with a changed polygon, payload variation, network impairment on this route, hardware reliability and general repeatability. No hardware, internet at runtime, package downloads, commit, push or staging was used.

## Reproduction and artifacts

From the repository root, with the existing offline image and Colima running:

```sh
python3 apps/sim-env/phase1/scripts/run_narrow.py flat-strict edge30 edge50 dock nav-nominal
python3 apps/sim-env/phase1/scripts/run_narrow.py nav-final --repetitions 3
python3 apps/sim-env/phase1/scripts/report_narrow.py --write
```

The first command retains valid slots on resume; it does not rerun them. Diagnostic case names in `run_narrow.py` reproduce the additional journal rows with fresh labels. Direct new runs use `PHASE1_SUPPORT_RADIUS=0.025 PHASE1_NARROW_TUNING=front25-grid15-range35 bash apps/sim-env/phase1/run.sh narrow-nav NEW_LABEL`. `PHASE1_WORLD=narrow` also selects the variant for `world`/`model`. New narrow result labels cannot overwrite an existing folder. Old modes and the default corridor remain available.

All raw evidence is ignored under `results/`: `narrow-journal.json`, per-attempt `narrow.json`, `trace.json`, `commands.json`, `plans.json`, `requested-commands.json`, raw/final costmaps, generated model/world/map/parameters, `cpu.jsonl` and `narrow-cpu.json`. Earlier attempts predate some diagnostic fields; absent evidence is not inferred. The initial hash manifest in `results/narrow-audit/retained-sha256.json` protects every pre-existing result file. The historical closure runner was not executed.
