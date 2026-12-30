# From phase 1 to phase 2: what is closed, what is deferred, what to measure on the robot

> **Historical — 24 Dec 2026.** Original transition and purchase gate are superseded; retain the measured results as Evidence. Option B was tested, not authorized for Turtle Duo. Manual rearm and a fresh authorized goal are required after a motion fault. See [the current project direction](../../../README.md).

## TL;DR

The original project completed specific simulation checks and identified measurements still needed on the physical robot. Those results do not authorize Turtle Duo or its former automatic restart policy.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Where the simulation stands against the phase 1 acceptance criterion in [`phases.md`](phases.md), the two closing checks and their results, what is deliberately left for the physical robot, and what to measure there so the simulated values can be replaced by real ones.

**Status:** proposal. Facts come from the runs recorded in [`apps/sim-env`](../../../apps/sim-env/README.md) (one machine, deterministic simulation, synthetic model). Values marked **[H]** are hypotheses.

## Phase 1 against its acceptance criterion

| Criterion in `phases.md` | Result | Limit |
| --- | --- | --- |
| The simulated robot reaches the corner | Nav2 reached the goal 3 of 3 times, 111 to 127 mm from it, judged on ground truth | Short synthetic route; smooth rigid floor; AMCL on a saved map |
| New synthetic narrow-route follow-up, 21 Dec 2026 | **0/3 full-route arrivals**, all three timing-valid; isolated support-edge tests and scripted dock exit passed | Failure before the first passage: intermittent planning failures, collision-monitor stops during recovery and controller progress aborts. This does not invalidate the retained corridor results or establish rug/torque limits. [Every attempt and CPU](../../../apps/sim-env/phase1/NARROW_RESULTS.md) |
| It stops in front of an obstacle | Stopped with 0.23 to 0.25 m of conservative clearance in every obstacle trial, including the link-impaired ones | The stop is done by the local collision monitor; the lidar is simulated |
| It stops if the command link drops, even with the simulated delay | Constant delays up to 200 ms tolerated; outages up to 1.75 s still reach the goal 3 of 3 with the gate (option B), a 2 s outage fails; any outage above 0.5 s stops the robot | Simulation at real time only in the timing-valid runs; one network profile |
| Record the CPU load of Nav2 and SLAM | **Measured together, 20 December 2026:** Nav2 0.667–0.736 mean cores, SLAM 0.065–0.070; concurrent total **0.732–0.807 mean / 0.913 peak 1 s cores**, with 3 timing-valid ground-truth arrivals. [Every attempt and process/group CPU](../../../apps/sim-env/phase1/README.md#final-gate-regression-and-simultaneous-nav2slam-20-december-2026) | Online SLAM replaces AMCL and supplies the live map and map-to-odom; the fresh-map route uses an autonomous corridor staging goal. One Mac/4-vCPU VM; three additional staged attempts were timing-invalid. Voice, LLM, larger maps and hardware CPU are unmeasured |
| No hardware, no internet at runtime | Every run used `--network none` | — |
| Result to measure: the Mac as simulation environment and ROS 2 host | Gazebo Harmonic runs headless in the arm64 container; the Mac container with `rmw_zenoh` acted as ROS 2 host of the Pi over Wi-Fi | AWDL must be held down during measurements ([`wifi-network.md`](../wifi-network.md)) |

## Closing checks (done, 20 December 2026)

Both ran on the unchanged final gate code, option B, with `--network none`. Details and every attempt: [final-gate regression and simultaneous Nav2/SLAM](../../../apps/sim-env/phase1/README.md#final-gate-regression-and-simultaneous-nav2slam-20-december-2026).

1. **Gazebo regression on the final gate code: 14 of 14 trials passed on their first attempt, all timing-valid.** Route goal errors 0.111–0.118 m; 1 s and 1.75 s outages 3 of 3 each (0.108–0.125 m and 0.119–0.124 m); obstacle stop with 0.246 m clearance. The new-goal, interrupted-recovery and invalid-input paths held the robot still (0 m settled drift) and rearmed only after an explicit new goal and fresh commands. Limit: the new goal is a synthetic fixture; replacing an executing navigation action was not exercised.
2. **Nav2 and SLAM Toolbox together:** 0.732–0.807 mean cores, 0.913 peak, with 3 timing-valid ground-truth arrivals (see the CPU row above). This is the input for choosing between variants T, M and E in [`custom-base.md`](custom-base.md).

## Narrow-world follow-up (21 Dec 2026)

The new narrow-world tests preserve the original corridor and all retained results. Both Ø30 mm and Ø50 mm fixed supports crossed the first edge under rigid contact. Reverse clearance was 55 mm on each bay side, followed by a turn outside it. A 0.015 m map/costmap grid allowed the dock plan with the original 0.17 m robot radius, 0.01 m padding and 0.4 m inflation; reducing radius or inflation by 0.01 m did not fix the nominal-grid plan. Finer grids cost CPU without spending geometric footprint clearance. A separate 0.02 m grid with no padding also planned, at a cost of 10 mm padded margin per side.

The three final route attempts used Ø50 mm supports, the 0.015 m grid, a StopFront extent reduced from 0.40 to 0.25 m, and global obstacle marking limited from 10 to 3.5 m. They all failed before the first passage despite valid timing. The changes spend 150 mm of forward stop-polygon reach and 6.5 m of obstacle-marking range; they are **not a validated safety or navigation configuration**. Nav2 averaged **0.920–0.939 cores**, with a largest sampled peak of **1.069 cores**, including AMCL and the collision monitor. Overall RTF was 0.99246–0.99486; every complete 10 s window was at least 0.97735. Transient planning failures, scan/planar-TF consistency and fixed-polygon behavior still need diagnosis; no minimum working full-route retune has been established. Door traversal, the second edge, real rug friction/rolling resistance, caster grip, the real lidar and the real dock remain unverified.

## Deliberately deferred to the robot

| Item | Why it cannot be settled in simulation |
| --- | --- |
| Real clocks between host and SBC, and clock offset estimation | The simulation uses one machine's clock; the gate was tested with a known injected offset |
| Asymmetric links and stalls on the way up only | The probe showed they happen; the replay holds both directions alike |
| Hard deadlines of the ESP32 and the USB serial link | Not modelled |
| Real casters, thresholds, rugs and slip | The narrow-route follow-up tests two support radii with rigid contact, not rug grip or rolling resistance. Supports remain fixed spheres raised 5 mm; the calibrated track of 0.250 m is specific to this solver |
| Real noise of the lidar and of the odometry | The imperfections are assumed values |
| Production QoS and whether `rmw_zenoh` drops queued commands by lifespan | Not checked |
| The 24 % of simulation attempts invalid for real-time factor | Unexplained; it limits how fast the simulation can be validated, not what the robot does. Revisit with a 6-vCPU test only if it becomes a bottleneck |
| Short-hold displacement attributable to stale commands (0.3 to 1 s) | Mixed with braking and legitimate resume in the recorded runs |

## What to measure on the robot to replace the simulated values

| Simulated value | Source in simulation | How to measure it on the robot |
| --- | --- | --- |
| Effective wheel separation 0.250 m | Calibrated against ground truth (36 turns, error under 0.1 %) | Turn in place 10 times with a marked start; compare the odometry with the marks |
| Stopping distance 95 to 97 mm at 0.15 m/s after the watchdog | Phase 1 watchdog test | Repeat at 0.15 and 0.3 m/s with a tape measure; this is also a phase 2 criterion |
| Watchdog timeout 0.5 s | Hypothesis | Cut the commands with a timer and measure the time to the physical stop |
| Crossing a 15 mm threshold with 150 mm ramps | 3 of 3 with raised supports | Cross the tallest real threshold from the home survey, supervised; record the wheel and caster behaviour |
| Odometry and lidar noise | Assumed values | Drive a 1 m square (phase 2 criterion) and scan a wall at a known distance |
| Tolerable link gaps | 1.75 s with the gate; above 0.5 s stops the robot | Run the 20 Hz probe along the real route with the robot moving; compare with the simulated envelope |
| Resume window 2 s | Hypothesis from the simulated boundary | Confirm or shorten it from the real gap distribution |
| Gate age limit 250 ms and offset limit 50 ms | Hypotheses | Set from the measured one-way delay and the real clock offset |

## Purchase gate for block A

From [`phases.md`](phases.md): block A is bought only when phase 1 has produced results, the home route is measured, and [`bom.md`](bom.md) lists candidates with reviewed datasheets.

| Requirement | State |
| --- | --- |
| Phase 1 results | Original corridor and two closing checks done; new narrow-route follow-up: 0/3 arrivals in three timing-valid runs. Geometry-only support/dock checks do not approve purchase or validate the real route |
| Home route measured | Done for thresholds, widths, drops and slopes (21 Dec 2026, [`home-route-survey.md`](home-route-survey.md)); not yet measured: Wi-Fi along the route, what the lidar misses, the dock spot |
| Motor datasheets reviewed, torque computed for the tallest threshold | Torque computed for the tallest rug edge (7 mm) in [`drive-torque.md`](drive-torque.md). Candidates checked on 21 Dec 2026: a JGB37-520 listing (107 rpm, 3 kg·cm stall) is too weak; the Pololu 37D 100:1 (100 rpm, 34 kg·cm extrapolated stall, 5.5 A) covers the need on paper, with its continuous torque still to confirm. The choice and the prices on the day of purchase are pending |
| Current prices on the day of purchase | Pending |

Not a gate for block A, but needed before choosing the compute variant in phase 3: the same probe along the real route with the robot moving, and a decision on the watchdog and the resume window against the measured stalls. Two 1-hour runs on each of channel 112 and channel 44 are already in [`wifi-network.md`](../wifi-network.md): the channel did not remove the stalls (four to five over 250 ms per hour on channel 44, longest echo gaps 750 and 994 ms; up to 2,067 ms on channel 112), and the simulated navigation fails at 2 s, so the worst measured stall is at the simulated failure point. The cause of the stalls is still open (the Pi radio, the access point or the Mac radio).

## Decisions already taken

- Resume policy after a short outage: option B, bounded resume, with option A as a switch ([`command-freshness.md`](command-freshness.md)).
- Stopping and proximity stop stay on the robot; the host never takes part in them.
- Variant T stays the default until the link and CPU data say otherwise.
