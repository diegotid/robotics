# Phase 1, first part

> **Evidence — 24 Dec 2026.** Original-base simulation record, including bounded-resume experiments. Those results are retained; Turtle Duo prohibits automatic restart after motion faults and requires manual rearm and a fresh authorized goal. See [the current project direction](../../../README.md).

## TL;DR

Simulations of the original chassis tested motion, mapping, navigation and communication failures. All failed tests are preserved; the former policy of automatically resuming movement after short outages is no longer allowed.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../../docs/platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Differential-base URDF, a synthetic corridor leading to a play corner, and a
directional `ros_gz_bridge` with a scripted teleoperation check. Runs offline in
the existing `robotics/sim-env:jazzy` image. No image changes or package downloads
were needed. The original `test`, `yaw` and `route` modes do not start Nav2,
SLAM or a watchdog. The 19 December follow-up below adds separate watchdog,
mapping and navigation modes. Link replay remains outside the completed work.

## Model assumptions

[`custom-base.md`](../../../docs/platform/historical/custom-base.md) specifies target ranges,
not measured component masses or exact geometry. This model chooses:

| Item | Simulation value |
| --- | --- |
| Body | 250 mm diameter, 120 mm high, 3.6 kg including battery/compute |
| Drive wheels | 100 mm diameter, 20 mm wide, 150 g each |
| Wheel separation | 270 mm between joint centres; 250 mm calibrated effective drive track; overall width 290 mm |
| Passive supports | Two fixed, low-friction 20 mm radius spheres, 50 g each; 5 mm nominal ground clearance |
| Head payload | Cylinder placeholder, 500 g; total height 400 mm |
| Lidar | 100 g, frame at x=90 mm, z=210 mm |
| Total mass | 4.6 kg |
| Drive limits | 0.3 m/s linear, 0.8 rad/s angular, 0.5 m/s² linear acceleration |

These are synthetic allocations within the design targets, not validated
hardware parameters. Inertias use solid cylinders/spheres. The caster spheres
are a deliberate simplification; the head has no actuated joints. The lidar
has 360 beams at 10 Hz, 0.08–12 m range, and software-rendered `gpu_lidar`.

## World and frames

`worlds/make_world.py` generates `/results/corridor.sdf` from local primitives.
The clear corridor extends from x=-1 to 1.5 m, y=-0.6 to 0.6 m. The play corner
extends to x=3 m and y=2.5 m. The robot starts at (0, 0), facing +x.
There is one 350 × 350 × 400 mm obstacle at (2.1, 2.0) and one 15 mm high,
80 mm long threshold at x=0.8 m. The final world adds 150 mm approach/departure
ramps to that threshold. All dimensions and coordinates are synthetic.

`odom -> base_footprint` comes from Gazebo's differential-drive plugin through
the bridge. `robot_state_publisher` supplies the fixed frames and wheel frames,
using bridged joint states and simulation time. There is no `map` frame.

| ROS topic | Direction | Message |
| --- | --- | --- |
| `/cmd_vel` | ROS → Gazebo | `geometry_msgs/msg/Twist` |
| `/odom` | Gazebo → ROS | `nav_msgs/msg/Odometry` |
| `/tf` | Gazebo → ROS | `tf2_msgs/msg/TFMessage` |
| `/scan` | Gazebo → ROS | `sensor_msgs/msg/LaserScan` |
| `/clock` | Gazebo → ROS | `rosgraph_msgs/msg/Clock` |
| `/joint_states` | Gazebo → ROS | `sensor_msgs/msg/JointState` |
| `/ground_truth` | Gazebo → ROS | `tf2_msgs/msg/TFMessage`, test instrumentation |

`/tf_static` is published by `robot_state_publisher`. Ground truth is independent
of wheel odometry; checking it caught physical failures that odometry hid.
Wheel contact sensors are bridged from the world-scoped Gazebo contact topics
to `/diagnostics/left_contacts` and `/diagnostics/right_contacts`
(`ros_gz_interfaces/msg/Contacts`, Gazebo → ROS). They are test instrumentation.

## Commands run

From the repository root, check `colima status` first. The diagnostic session
found it running and did not restart it:

```sh
bash apps/sim-env/phase1/run.sh test teleop-final
bash apps/sim-env/phase1/run.sh yaw yaw-final-1
bash apps/sim-env/phase1/run.sh yaw yaw-final-2
bash apps/sim-env/phase1/run.sh yaw yaw-final-3
bash apps/sim-env/phase1/run.sh yaw yaw-timestamp-check
bash apps/sim-env/phase1/run.sh route route-clearance-1
bash apps/sim-env/phase1/run.sh route route-clearance-2
bash apps/sim-env/phase1/run.sh route route-clearance-3
python3 apps/sim-env/phase1/scripts/summarize_motion.py apps/sim-env/phase1/results/yaw-final-*
```

`model` and `world` remain available from the original session. `model` runs Xacro, `check_urdf`, Gazebo SDF conversion, and checks total mass,
positive diagonal inertias, two retained wheel joints, and retained plugins.
`world` repeats model validation, generates and validates the world, then runs
Gazebo headless and receives world statistics and a scan. The initial standalone
world run preceded the ramp addition; subsequent test runs also validate and run
the generated final world.

`test` additionally starts the loopback Zenoh router, bridge, and state publisher.
Its final version replays forward, reverse, turn and explicit-zero operator
commands **on flat ground before the threshold**. It checks physical motion,
odometry, TF, joint states, scan geometry, and a 20 s simulation-time RTF sample.
Commands are sent at 20 Hz wall time; motion segments use `/clock` durations.
This is an automated command replay, not an observed manual keyboard session.
Each invocation uses `--network none`, a read-only source mount and a writable
`results/<label>/` mount (second argument, default `latest`). Each measurement
starts a fresh simulator; process cleanup also runs after failures. Background processes are cleaned up on exit.

Shell syntax (`bash -n`) and Python AST parsing were also run. Generated URDF,
SDF, logs and JSON measurements are under ignored `results/`; these are local
run artifacts, not prerequisites for running again.

Original flat-ground verification on 18 December 2026, before calibration and
support-clearance adjustment, in the existing arm64 image
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`:

| Check actually run | Result |
| --- | --- |
| URDF parse and SDF conversion/model checks | PASS, 4.6 kg, two drive joints, lidar retained |
| World validation, server statistics, lidar receipt | PASS |
| Required bridge topics and connected TF tree | PASS; odom → base_footprint → base_link → lidar/wheels |
| Initial scan | PASS, 360 beams, `lidar_link`, left wall 0.60004 m |
| Flat-ground forward/reverse | PASS, +0.35970 / -0.35970 m measured during command segments; about ±0.400 m including braking |
| Flat-ground left turn | PASS, physical yaw change 1.07631 rad, wheel odometry about 0.994 rad during the command segment |
| Explicit zero hold, 2 s | PASS, 0 m measured positional drift, odometry speed 0 m/s |
| Final odometry vs physical position | PASS, about 2 micrometres difference in this flat-ground run; this is not a hardware accuracy claim |
| RTF, 20 simulation seconds at rest after warm-up | PASS, 0.99679 over 20.06443 wall seconds; scan delivery 9.96789 Hz |
| Shell and Python syntax | PASS |

The final flat-ground run returned exit code 0; `results/teleop.json` contains
its checks, poses and topic counts. Turning showed about 0.078 rad of yaw
disagreement after stopping, which the follow-up below diagnoses as primarily an effective-track
calibration error. This session does not establish exact real time under every workload
or repeated-run reliability.

## Original route investigation: stopped at the time box

The first three `test` invocations attempted timed forward travel to the corner
before turning. All three failed the physical travel check, so later route
segments were not executed. No fourth threshold route attempt was made.

| Attempt | What ran and what happened |
| --- | --- |
| 1 | Original wheel orientation: physical x=-0.875 m (rear wall), wheel odometry x=2.118 m. Corrected both wheel joint frames so positive velocity drives +x. RTF 0.989. |
| 2 | Corrected axes, square 15 mm threshold: physical x=0.651 m, wheel odometry x=2.118 m. The front support stopped at the threshold. RTF 1.000. |
| 3 | Same robot, 150 mm threshold ramps (allowed by the design document): physical (x,y)=(1.158,0.415) m, yaw=0.586 rad, wheel odometry x=2.117 m. It got past the threshold but veered toward the corridor wall; route check failed. RTF 0.996. |

The logs and JSON for these runs are `results/teleop-attempt1.*` through
`teleop-attempt3.*`. The basic flat-ground bridge test was then separated from
this investigation. Successful corridor-to-corner travel was **not established in that session**.
Threshold mechanics, caster/contact fidelity and wheel slip need later work;
wheel odometry alone must not be used as evidence of physical route completion.

Explicit zero commands are used to stop. Command-loss stopping, proximity
stopping, delayed links, Nav2 and SLAM are outside this first part and unverified.
The drive plugin is not a watchdog. No GUI or manual visual inspection was run.
Gazebo warns that `gz_frame_id` is an extension; the measured ROS scan frame was
`lidar_link`. The state publisher also warns about its legacy URDF file argument.

## Viewing a recorded run

`scripts/viz_route.py` turns the `trace.json` and `corridor.sdf` of a run into one HTML file with a
top-down replay (physical path solid, odometry path dashed, time slider, speed control). It draws the
recorded poses; it is not a Gazebo rendering, and pitch and lidar are shown only as numbers or not at all.

```sh
python3 apps/sim-env/phase1/scripts/viz_route.py apps/sim-env/phase1/results/route-clearance-1
open apps/sim-env/phase1/results/route-clearance-1/route.html
```

Checked on `route-clearance-1`: the file generates, the script parses (`node --check`) and the page
renders and animates in a preview; it was not opened in Safari. `--loop` starts it playing at once and
restarts it after a pause, and `--title` sets the page title.

`scripts/route_svg.py` writes the same replay as one animated SVG (the robot and its path, no scripts, no
slider), for places that cannot run JavaScript, such as an image in a README. It was checked as well-formed
XML and in a preview, not on GitHub.

```sh
python3 apps/sim-env/phase1/scripts/route_svg.py apps/sim-env/phase1/results/nav-2 -o route.svg --title "Nav2 route"
```

## Odometry and route diagnosis, 18 December 2026

The existing model, corridor and bridge were retained. No image/package changes,
network access, Nav2 or SLAM were used. All new measurements use the same image
listed above, real-time physics (`real_time_factor=1`, 1 ms steps), 20 Hz wall-time
commands and simulation-clock segment durations. A stale container from the
previous test was stopped before the first turn measurement; Colima stayed up.

### Yaw: geometry agrees, effective track needs calibration

The URDF wheel joint centres are y=±0.135 m; collision cylinders have radius
0.050 m and width 0.020 m. The converted SDF retains those values. Originally,
the drive plugin used separation 0.270 m and radius 0.050 m: **there was no
URDF/plugin dimension mismatch**. Radius was retained, including the measured
flat-ground forward/reverse behavior. The incorrectly calibrated parameter was
the drive plugin's effective wheel separation for this contact model.

`yaw-baseline` commanded equal 1 rad turns at ±0.25 rad/s for 4 s and ±0.50 rad/s
for 2 s, three left/right pairs per speed. Each measurement includes the following
1 s explicit-zero settle, so braking and unequal pose/odometry publication rates
do not dominate endpoint comparisons. Error is
`100 * (delta_odom_yaw - delta_ground_truth_yaw) / delta_ground_truth_yaw`;
negative means odometry under-reads. Angles use wrapped changes, not final headings.

| Configuration | Speed magnitude | Turns | Mean signed yaw error | Sample SD (percentage points) | Signed range |
| --- | --- | --- | --- | --- | --- |
| Original track 0.270 m, coplanar supports | 0.25 rad/s | 6 | -7.37866% | 0.01421 | -7.39164 to -7.36567% |
| Original track 0.270 m, coplanar supports | 0.50 rad/s | 6 | -7.30545% | 0.05226 | -7.35326 to -7.25763% |
| Track 0.250 m, coplanar supports, 3 fresh runs | 0.25 rad/s | 18 | +0.02953% | 0.01396 | +0.01596 to +0.04312% |
| Track 0.250 m, coplanar supports, 3 fresh runs | 0.50 rad/s | 18 | +0.10411% | 0.05222 | +0.05321 to +0.15493% |
| Final track 0.250 m, 5 mm support clearance, 3 fresh runs | 0.25 rad/s | 18 | +0.02085% | 0.00966 | +0.01146 to +0.03024% |
| Final track 0.250 m, 5 mm support clearance, 3 fresh runs | 0.50 rad/s | 18 | +0.06358% | 0.03366 | +0.03082 to +0.09638% |

Baseline means differ by only 0.07321 percentage points between speeds: this is
primarily proportional calibration, with a much smaller speed/direction-dependent
contact residual. The original measurements infer an effective track near
0.250 m (`old_track * odom_yaw / physical_yaw`), close to the inner tire-edge
spacing, rather than the 0.270 m joint-centre spacing. Contact instrumentation
in `yaw-calibrated-3` measured lateral contact positions spanning approximately
±0.125 to ±0.145 m, including both tire edges. Inner-edge dominance is a plausible
contact-solver explanation, **not a measured force distribution**. The calibrated
track is empirical and specific to these rigid finite-width cylinders and solver;
it is not a correction to the physical joint geometry or a hardware dimension.

Only the plugin separation changed for this calibration. Tire friction remains
1.0, support friction 0.001, wheel damping 0.01, wheel radius 0.050 m, and the
original solver step and limits remain. No friction removal or artificial yaw
correction was introduced. The small residual is deliberately retained. The
first calibrated RTF was 0.97544; the next two were 0.99983 and 0.99979. Baseline
RTF was 0.99864. These are whole-motion wall-time samples, not maximum-speed runs.

### Route: axle unloading at the ramp entrance

`route-diagnosis` replayed the original forward command with calibrated yaw,
before changing the route mechanics: 0.2 m/s for 10.6 simulation seconds, then
1 s zero. Ground truth was (1.15781, 0.41631) m, yaw 0.58537 rad; wheel odometry
was (2.12040, 0) m, yaw approximately zero. RTF was 0.99994. This reproduces the
veer independently of the yaw calibration; there is no turn command during this
segment and the two wheel joint positions agree.

The pose trace explains the failure before any mechanical adjustment:

- At x=0.49970 m the wheels are on the floor and heading is effectively zero.
- At x=0.54014 m, recorded body height/roll/pitch and the unchanged wheel collision
  geometry put **both wheel lower surfaces 1.044 mm above the floor**. The front
  support is climbing the ramp; the wheels continue spinning while travel stalls.
- At x=0.55997 m the left wheel's lower surface is 3.735 mm above the floor while
  the right is at floor height. Physical yaw is already 0.08845 rad. At x≈0.60 m,
  one tire contacts the ramp and the other the floor, with yaw about 0.586 rad.
- The robot subsequently follows that heading toward the north wall. It stops
  short of the corner despite the expected wheel revolutions. The measured
  endpoint still has wall clearance; wall impact is not needed to explain this run.

This is rigid support geometry transferring load away from the drive axle at the
floor/ramp slope break, followed by asymmetric recontact/traction. The precise
choice of veer direction from the initially symmetric model is unverified;
numerical/contact asymmetry is an inference. Contact sensors publish only contact
events, so their last nonempty message can be stale during wheel lift. The wheel
height calculation above uses ground-truth pose and collision geometry, not
stale contact positions. `summarize_motion.py` reproduces these derived heights.

One targeted mitigation raises both support sphere centres 5 mm (z=0.025 m
relative to `base_footprint`, formerly 0.020 m). Their nominal bottom clearance
becomes 5 mm; the body settles at roughly 0.056 rad pitch until a support touches.
This gives the chassis room to pitch through the ramp transition while retaining
wheel loading. It is an explicit synthetic mounting assumption for the existing
simplified passive supports, not a model of compliant/swivelling real casters.
The 15 mm threshold, 150 mm ramps, wheel/tire geometry, masses, contact friction
and route commands are unchanged. The yaw tests are repeated after this change.

The route uses timed commands only: straight 10.6 s at 0.2 m/s, stop 1 s, left
turn π s at 0.5 rad/s, stop 1 s, straight 5 s at 0.2 m/s, stop 2 s. Ground truth
is used only for evaluation and aborting after failure, never for steering or
choosing segment duration. Corridor exit requires x in (1.8, 2.4) m, |y|<0.15 m
and |yaw|<0.15 rad. Final arrival requires distance <0.20 m from (2.12, 1.00) m
and heading error <0.15 rad from π/2. The second repeat also checks >0.02 m sampled wall/obstacle margin using a
0.155 m nominal footprint radius; the final repeat increases this to 0.170 m
to cover the observed chassis pitch (up to 0.156 rad at the ramp).

The current session used one calibration approach (successful), one unchanged
route reproduction (failed), and one support-clearance mitigation. No fourth
failed approach was taken. The original three failures remain recorded above;
this follow-up was explicitly requested. The first contact-instrumentation setup
received no ROS messages because it used the sensor's requested topic; inspecting
live Gazebo topics identified the world-scoped contact topic and fixed it on the
second approach. No packages or alternate physics engine were tried.


### Final geometry verification

`yaw-final-1` through `yaw-final-3` repeat the entire two-speed, both-direction
sweep on the final support geometry: **36/36 turns under 2%**, worst absolute
error 0.09638%. The table above includes the spread across repetitions,
directions and fresh simulator starts; the data are highly deterministic and
are not a hardware repeatability estimate. Final yaw-run RTFs were 0.99965,
0.99556 and 0.99967. The fixed support contacts, finite tire width and small
pitch/contact effects remain; the calibration does not suppress physical slip.

| Final route run | Ground-truth final (x, y) m | Ground-truth yaw rad | Distance to goal m | Position disagreement with odometry m | Motion RTF |
| --- | --- | --- | --- | --- | --- |
| `route-clearance-1` | (2.135982, 0.997349) | 1.570246 | 0.016200 | 0.016401 | 0.999869 |
| `route-clearance-2` | (2.135483, 0.997349) | 1.570746 | 0.015708 | 0.016402 | 0.999767 |
| `route-clearance-3` | (2.135683, 0.997349) | 1.570746 | 0.015905 | 0.016402 | 0.999198 |

**3/3 routes passed using physical pose.** Across those fresh starts, final x
range is 0.499 mm (sample SD 0.251 mm), final y range 0.00015 mm, and yaw range
0.0005005 rad (sample SD 0.0002890 rad). Command publication and pose sampling
are discrete; these tiny ranges are not measurement precision claims. Final
odometry yaw disagreement is 0.000754 rad. Sampled wall/obstacle margin was
0.44220 m in run 2 using a 0.155 m radius and 0.42720 m in run 3 using the larger
0.170 m radius. Run 1 checked arrival but did not yet assert path clearance.

The remaining ~16.4 mm position disagreement is reported rather than hidden by
a wheel-radius change. Pitching/contact during the threshold transition is
present; its contribution versus translational slip/integration has not been
separately measured. The drive calibration is a yaw calibration on flat ground,
not a claim of accurate odometry over obstacles. The planar odometry/TF also does
not describe the physical chassis pitch introduced by the support clearance.

The saved artifacts are under ignored `results/<label>/`: generated URDF/SDF,
Gazebo/bridge logs, `yaw.json` or `route.json`, and a roughly 20 Hz `trace.json`
with physical/odometry poses, height, tilt, wheel angles and contact messages.
Later traces include contact timestamps to expose stale contact events. The
first baseline's `pass` refers to its infrastructure/RTF checks; its explicit
`target_met` is false. Subsequent yaw tests assert the <2% target after collecting
all repetitions. Use `summarize_motion.py --landmarks <run-directory>` to inspect
the route onset and derive wheel lower-surface heights from recorded geometry.

The existing flat-ground `test` regression also passed on the final model
(`teleop-final/teleop.json`, 10/10 checks, exit 0):

| Final flat-ground check | Measured result |
| --- | --- |
| Model/world generation and validation | PASS; 4.6 kg, two joints and retained drive/lidar |
| Bridge, TF tree and wheel states | PASS |
| Scan | 360 beams, `lidar_link`, left wall 0.600037 m, front 2.903853 m |
| Physical forward / reverse during command | +0.359850 / -0.359699 m |
| Settled physical / odometry yaw after 1 rad command | 0.999039 / 1.000000 rad |
| Explicit zero for 2 s | 0 m measured drift, 0 m/s odometry |
| Final physical/odometry position disagreement | 0.003162 m |
| RTF, 20 simulation seconds at rest | 0.999590; scan 9.99590 Hz wall time |
| Shell syntax, Python AST and `git diff --check` | PASS |

An additional fresh sweep, `yaw-timestamp-check`, verified during-command yaw
without relying on settled endpoints. It records both message timestamps and
linearly interpolates wheel odometry to the physical-pose timestamp (no
extrapolation). All 12 turns passed the same 2% criterion, as well as the
settled criterion. Motion RTF was 0.999536.

| Timestamp-aligned during-command check | Turns | Mean signed error | Sample SD (percentage points) | Signed range |
| --- | --- | --- | --- | --- |
| 0.25 rad/s magnitude, both directions | 6 | -0.15377% | 0.01585 | -0.17891 to -0.14112% |
| 0.50 rad/s magnitude, both directions | 6 | -0.22303% | 0.02338 | -0.26138 to -0.19306% |

The raw during-command snapshot paired timestamps 10 ms apart in this sweep.
The earlier teleop snapshot had physical yaw 0.972675 versus wheel yaw 0.994000
before braking; those unaligned values must not be used as a calibration
measurement. Its settled values are in the table above. The aligned sweep
establishes that a small dynamic residual remains, with worst absolute error
0.26138%, while the settled-repeat maximum is 0.09638%. It does not characterize
every instant of acceleration or braking. All simulation containers exited;
the reused image ID was checked and matches the original value above.

### Still unverified

- Contact force distribution and the solver-level cause of effective inner-edge
  track dominance; the successful effective-track calibration is empirical.
- Why the initial symmetric loss of traction selected the observed veer direction.
- Real caster/suspension mechanics, tire compliance, hardware dimensions and
  hardware performance. The fixed spheres and 5 mm clearance are synthetic.
- Calibration and route reliability with different payloads, friction, floor
  materials, threshold shapes, ramp slopes, speeds, initial poses or reverse travel.
- Longer routes and accumulated translation drift; the residual 16.4 mm error
  has not been fully apportioned. Physical pitch versus planar TF remains a limit.
- Command-loss stopping, proximity stopping, delayed links, Nav2 and SLAM.
  None was configured or started. Real-time performance under those future loads
  remains unverified; no accelerated physics was used here.
- GUI/manual observation and cross-machine reproducibility. These are automated,
  synthetic measurements on one machine, with deterministic repetitions.

## Watchdog, mapping and navigation, 19 December 2026

This follow-up leaves the calibrated URDF, world, bridge configuration and
established timed route unchanged. `colima status` was checked first and Colima
was running; it was not restarted. The existing offline image was reused without
package downloads or installed-file edits. The earlier unverified lists above
are historical; this section records what this follow-up actually establishes.

### Step 1: simulated microcontroller watchdog

`command_watchdog.py` owns `/cmd_vel`. It accepts planar, finite `Twist` commands
on `/cmd_vel_nav` within the existing base limits (0.3 m/s, 0.8 rad/s). Nonfinite,
nonplanar or over-limit messages immediately clear the stored command and send
zero; they cannot refresh or re-arm the watchdog. A fresh valid message can re-arm
it, as explicitly requested for this simulation. This is not a latched e-stop.

`config/watchdog.yaml` sets `timeout_s: 0.5` and `publish_hz: 20.0`; both are
startup parameters. Expiry uses `time.monotonic()` and a ROS steady-clock timer,
even with `use_sim_time: true`. It starts at zero, checks every 50 ms, and keeps
publishing zeros after expiry until valid commands return. Input/output QoS is
reliable, volatile, depth 1. `/watchdog/status` records receipt/expiry wall times.
The topology is compatible with a future replay node upstream of `/cmd_vel_nav`;
no replay node was launched and no link delay or noise was added.

`watchdog-1` passed 20/20 checks on ground truth. Commands were sent at 20 Hz
**wall time**, using 0.15 m/s forward/reverse before the threshold. The robot moved under commands in all three cases. In both long-gap cases it
held still after expiry, rejected NaN, nonplanar and 0.31 m/s commands, and resumed
only with a fresh valid command.

| Test | Command gap | Watchdog zero after last valid receipt | Physical stop after last source publication | Ground-truth distance after last source publication |
| --- | --- | --- | --- | --- |
| Short gap | 0.250 s intentional silence; 0.30014 s between receipts | No expiry | Continued moving through the gap | Not a stopping test |
| Long gap | 1.600 s silence | 0.51232 s | 0.76268 s | 0.09706 m |
| Source ends | 2.000 s silence | 0.51004 s | 0.77968 s | 0.09461 m |

Physical stopping is defined as <0.005 m/s over a 0.20 s ground-truth interval,
with subsequent displacement <0.002 m for the remainder of the gap. It was
followed by another 1 s hold, invalid-command traffic and a valid-command resume
check. Pose samples arrive at 20 Hz, so physical timing is resolved to about
50 ms and distances to about 7.5 mm at this speed; these are not exact
instantaneous braking measurements. The expected distance is
`v * timeout + v² / (2 * deceleration) = 0.15 * 0.5 + 0.15² / (2 * 0.5)`
= 0.0975 m at unit RTF, plus timer/transport/sampling effects; the measured
RTF introduces another roughly 1% difference. Observed expiry overshoot
(10–12 ms) is below the 50 ms timer period. Watchdog-test RTF was 0.98942;
its complete 10 s window was 0.99259.

### Step 2a: SLAM mapping and saved map

The installed `nav2_bringup/params/nav2_params.yaml` and SLAM Toolbox async
mapper defaults were read first. `scripts/make_navigation_config.py` derives
`config/nav2.yaml` and `config/slam.yaml`; each file records the SHA256 of its
installed source. Installed files are never edited. These local YAML files are
used at runtime; regeneration is optional when deliberately updating defaults.

Mapping runs SLAM Toolbox's `online_async_launch.py`, with `use_sim_time:=true`,
`odom`, `base_footprint`, `map` and `/scan`; the existing TF chain supplies
`base_link` and `lidar_link`. A scripted operator replay follows the established
10.6 s straight, π s left turn and 5 s straight route, with the original stop
segments and simulation-time durations, publishing commands every 50 ms of wall
time through the watchdog. Ground truth only judges the result; it is not fed
to SLAM or command generation.

`mapping-1` passed: final physical pose (2.13497, 1.00554) m, yaw 1.57424 rad,
15.96 mm from the corner goal. `nav2_map_server map_saver_cli` saved
`results/mapping-1/map.yaml` and `map.pgm`: 81 × 63 cells, 0.05 m resolution,
3,109 known cells. The YAML references `map.pgm` relatively and later containers
mount this directory read-only at `/map`. SLAM mean CPU was **0.07693 cores**,
peak one-second CPU 0.09991 cores, over 20.018 s of mapping motion. Nav2 was not
running during mapping (the map-saver CLI runs only afterwards).

Mapping's full measured RTF was **0.99639**; its 10 s windows were 0.99646 and
0.99899. No measured RTF crossed the 0.95 stop threshold.

### Step 2b: NavigateToPose on the saved map

`scripts/navigation.launch.py` starts noncomposed AMCL/map server, planner,
controller, smoother, behavior server, BT navigator, velocity smoother, collision
monitor and lifecycle manager. All use simulation time and the existing topics
and frames, adding only `map -> odom` through AMCL. AMCL is initialized at the
known synthetic spawn pose (0, 0, 0), not from ground truth. SLAM is not running
during saved-map navigation; its CPU is measured separately during mapping.

The local configuration starts from installed defaults. Changes include the
0.17 m conservative base radius, 0.10 m/rad goal tolerances, existing 0.2 m/s
and 0.5 rad/s operating limits, and a deterministic Regulated Pure Pursuit
controller in place of default MPPI sampling. No simulated sensor/odometry noise
is injected. Recovery/planning use the installed BT behavior. Docking, route
graphs and waypoint following are not launched.

The command chain is:

```text
Nav2 controller/behaviors -> /cmd_vel_raw
  -> velocity smoother -> /cmd_vel_smoothed
  -> collision monitor -> /cmd_vel_nav
  -> wall-time watchdog -> /cmd_vel -> existing Gazebo bridge/base
```

The test verifies that `command_watchdog` is the only publisher of `/cmd_vel`.
Every trial starts a fresh simulator at the existing spawn pose and uses the
same saved map and parameter files. It sends `NavigateToPose` for map pose
(2.12, 1.00, π/2), waits for a successful action result, lets braking settle for
2 s, and independently requires ground-truth goal distance <0.20 m and heading
error <0.15 rad. No ground-truth feedback steers Nav2.

| Trial | Action result | Ground-truth final (x, y) m | Physical yaw rad | Physical goal error m | Heading error rad | Nav2 mean cores | Peak 1 s cores | Full measured RTF | Minimum 10 s RTF |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `nav-2` | SUCCEEDED | (2.06547, 0.88977) | 1.65552 | 0.12298 | 0.08473 | 0.85137 | 0.92869 | 0.98616 | 0.98217 |
| `nav-3` | SUCCEEDED | (2.05659, 0.89048) | 1.61659 | 0.12655 | 0.04580 | 0.79275 | 0.84868 | 0.99764 | 0.99679 |
| `nav-4` | SUCCEEDED | (2.06107, 0.90555) | 1.64535 | 0.11132 | 0.07455 | 0.78981 | 0.83801 | 0.99800 | 0.99749 |

**3/3 completed navigation trials passed on ground truth**, with the same
configuration. Their physical arrival spread is 0.111–0.127 m from the goal;
this is less precise than the timed route, and is reported rather than hidden
by tightening the goal tolerance or retuning the base. Goal tolerances and
localization/map error are both relevant; their contributions were not separated.

One earlier launch attempt (`nav-1`) discovered the action server before its
lifecycle activation finished, so the goal was rejected without route motion.
The test was corrected to wait for active BT navigator and collision monitor
states and to stamp goals with `/clock`. `nav-1` is an additional failed setup
attempt, not one of the three completed trials; its brief measured RTF was
0.98857 and is not a long-window performance estimate. No base parameter was
changed. The mapping and watchdog approaches passed on their first attempts.

### Step 2c: stop before the existing obstacle

`obstacle-1` first navigated to the same corner goal on the saved map (an
additional setup navigation, outside the three-trial success count). It then
sent 0.10 m/s forward commands at 20 Hz wall time on `/cmd_vel_raw` for 10 s,
upstream of Nav2's velocity smoother and collision monitor. This is an explicit
proximity-stop test under persistent requests, not a goal placed inside the
known obstacle or a watchdog timeout. The obstacle was not moved or replaced.

The `StopFront` polygon extends 0.40 m forward and ±0.19 m sideways from
`base_footprint`, requiring three scan points. Its 0.5 s scan-source timeout
also requests a stop on stale scans, but that failure mode was not injected.
The collision monitor continues sending zeros for up to 60 s after a stop;
the watchdog continues enforcing its own wall-time timeout independently.

| Obstacle-stop measurement | Result |
| --- | --- |
| Physical pose before approach | (2.05867, 0.88802) m, yaw 1.61573 rad |
| Physical stopped pose | (2.03452, 1.42511) m, yaw 1.61573 rad |
| Centre to obstacle south face (y=1.825 m) | **0.39989 m** |
| Conservative body clearance using 0.17 m radius | **0.22989 m** |
| Final one-second physical drift under continued requests | **0 m measured** |
| Collision monitor state | `STOP`, polygon `StopFront` |
| Watchdog expired at the stop | **False**; valid zero commands were arriving |
| Full measured RTF / minimum 10 s RTF | **0.99763 / 0.99707** |
| Nav2 CPU during approach/hold | Mean **0.78426 cores**, peak 1 s **0.80891 cores**, 9.015 s sampled |

The clearance is to the existing obstacle's planar face, derived from its known
synthetic box geometry and ground-truth robot pose. The 0.17 m footprint is a
conservative bound, not a measured physical bumper location. Stopping while
valid forward requests continue, with an explicit collision-monitor STOP and an
unexpired watchdog, distinguishes this result from command-loss stopping.

### CPU, real-time measurement and artifacts

`resource_monitor.py` samples Linux `/proc/<pid>/stat` user+system CPU every
second, identifies processes by executable path and PID/start time, and reports
**cores = CPU seconds / wall seconds**: one core is 100%, not 100% of the VM.
Nav2 includes AMCL, map server, controller, planner, behavior server, BT navigator,
smoother, velocity smoother, collision monitor and lifecycle manager. SLAM is
`async_slam_toolbox_node`. Gazebo, bridge, router, watchdog, launch interpreters,
state publisher and test/monitor Python processes are excluded from these two
component totals; they still contribute to the measured RTF.

`summarize_experiment.py` averages complete one-second samples inside the active
`NavigateToPose` interval, or between the first and last nonzero mapping outputs.
It reports the sampled duration and executable set so idle load and startup are
not silently used as navigation load. The three Nav2 trial windows contain about
17.03 s each. SLAM was active only during mapping, and AMCL was used for later
localization; **simultaneous SLAM + autonomous navigation CPU was not measured**.
The optional map-saver CLI runs after mapping motion and is excluded from that
SLAM-motion interval.

RTF uses bridged `/clock` elapsed time divided by `time.monotonic()` elapsed
wall time. Measurements begin after topic readiness and 2 s settling, and include
remaining lifecycle readiness, commands, settling and map saving as applicable.
The test checks each complete **10 s wall-time window** and its whole-run average.
A value <0.95 writes `RTF_STOP`, sends zero, fails the run and is a stop condition
before proceeding. No completed run or complete 10 s window fell below 0.95;
the lowest complete window was 0.98217 in `nav-2`. Sub-10-second dips and startup
before the measurement window are not established by this measurement.

Commands actually run from the repository root (the numbered test labels
preserve all attempts, including the rejected initial goal):

```sh
colima status
# Installed default YAML and launch files were also read in --network none containers.
bash apps/sim-env/phase1/run.sh watchdog watchdog-1
docker run --rm --network none \
  -v "$PWD/apps/sim-env/phase1:/phase1" robotics/sim-env:jazzy \
  python3 /phase1/scripts/make_navigation_config.py
bash apps/sim-env/phase1/run.sh mapping mapping-1
bash apps/sim-env/phase1/run.sh navigate nav-1 mapping-1  # rejected before activation
bash apps/sim-env/phase1/run.sh navigate nav-2 mapping-1
bash apps/sim-env/phase1/run.sh navigate nav-3 mapping-1
bash apps/sim-env/phase1/run.sh navigate nav-4 mapping-1
bash apps/sim-env/phase1/run.sh obstacle obstacle-1 mapping-1
python3 apps/sim-env/phase1/scripts/summarize_experiment.py apps/sim-env/phase1/results/mapping-1
python3 apps/sim-env/phase1/scripts/summarize_experiment.py apps/sim-env/phase1/results/nav-2
python3 apps/sim-env/phase1/scripts/summarize_experiment.py apps/sim-env/phase1/results/nav-3
python3 apps/sim-env/phase1/scripts/summarize_experiment.py apps/sim-env/phase1/results/nav-4
python3 apps/sim-env/phase1/scripts/summarize_experiment.py apps/sim-env/phase1/results/obstacle-1
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
```

Python AST parsing of every phase1 script was also run successfully. All tests
use `--network none`. Reports, command/expiry records, ground-truth traces,
per-process CPU samples, logs and the saved map remain under ignored
`results/<label>/`; nothing under results was staged. The image ID remains
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`.
All experiment containers exited. No commits or pushes were made; pre-existing
changes outside this task and `audio_check.py` were left alone.

### Remaining unverified after step 2

- Link replay, synthetic delays, jitter, drops and injected sensor/odometry noise.
  None was started or added. The delayed-link part of full Phase 1 acceptance
  therefore remains open; this follow-up stops after the requested step 2.
- Hardware watchdog/e-stop/bumper/edge behavior, watchdog-process failure, clock
  pause/reset injection and deadline guarantees under CPU starvation. This is a
  ROS process simulating a local microcontroller, not a hardware safety proof.
- Headerless `Twist` age before receipt: the watchdog checks valid receipt age,
  not queued-command creation age. Delayed/stale-message behavior needs the
  separate link tests; parameter changes while a node is running were not tested.
- Dynamic obstacle insertion, scan-source loss, map/localization failure and
  blocked-goal recovery. The obstacle test uses a static box and persistent
  upstream teleoperation after navigation, not an unreachable autonomous goal.
- Combined SLAM mapping while autonomously navigating, cross-machine CPU
  comparisons, longer runs and sustained performance under additional loads.
  These Mac/Colima CPU figures cannot be substituted for Pi/Jetson measurements.
- Map metric accuracy, localization-error decomposition and GUI/manual inspection.
  Three successful physical arrivals do not establish precision beyond the
  stated 0.20 m / 0.15 rad criterion or general route reliability. The existing
  physical-pitch versus planar-TF/contact-model limitations remain unchanged.

## Startup, optional imperfections and link matrix, 19 December 2026

This follow-up preserves the nominal URDF, world, calibrated track/radius,
watchdog parameters, saved `mapping-1` map and Nav2/AMCL tuning. Colima was checked
first and was running; it was not restarted. Runtime variants live only in each
ignored results directory. `run.sh` defaults to profile `clean`; optional
profiles are in `config/experiments.json`, with their values in
`config/imperfections.json`. All runtime containers still use `--network none`.
The earlier unverified lists describe their respective earlier sessions.

### Step 1: startup readiness

The test now queries **every managed lifecycle node**, requiring active state in
two complete polls, rather than treating an advertised action server as ready.
It records those state replies before submitting the first goal. Later split-link
bringup also checks `/lifecycle_manager_navigation/is_active` so active node
states alone cannot hide a failed bond handshake. Goals use `/clock` timestamps.

A running shell encountered a cleanup parse error while its source launcher was
being edited during test development. The navigation result itself had completed;
that artifact is retained. The runner now copies the launcher to its own results
directory before executing it, so subsequent edits cannot alter a running shell.
An additional confirmation completed with exit 0. No rejected first goal occurred
in the five completed startup trials tabulated below. An additional early attempt
was aborted by the previous strict RTF guard, with a 0.94158 ten-second window;
it is retained separately and is not counted as a startup rejection.

### Step 2: imperfections and controls

Imperfections are **off by default**. The enabled profile uses these explicit
sensitivity assumptions, not claimed LD19/D500 or motor datasheet specifications:

| Parameter | Enabled value | Basis and limitation |
| --- | --- | --- |
| Lidar independent Gaussian range noise | Standard deviation 0.010 m, zero mean; finite ranges clipped to sensor bounds | Assumed modest indoor error for the LD19/D500-class candidate; material/range-dependent errors and outliers are not modeled |
| Wheel-odometry linear scale | 1.01 | Assumed 1% effective rolling-radius uncertainty for 100 mm rubber wheels/encoder gearmotors |
| Wheel-odometry yaw scale | 1.02 | Assumed 2% effective-track/encoder-scale uncertainty; not a change to the nominal calibration |
| Extra longitudinal/lateral slip compliance | 0.01 / 0.02 | Assumed small normalized compliance on hard indoor floors; installed Gazebo WheelSlip example supplies the parameter names, not these values |
| Nominal wheel load used by WheelSlip | 20 N per wheel | Rounded assumption from a 4.6 kg twin-wheel base; actual support load transfer is not measured |

`prepare_experiment.py` inserts the optional installed
`gz-sim-wheel-slip-system` only in generated `results/<run>/base.sdf`. Nominal
geometry, friction, drive limits and source Xacro remain unchanged. The plugin
loaded without an unsupported-physics warning in these runs; a configured
compliance is not a measured physical slip percentage.

`sensor_adapter.py` adds seeded lidar noise and integrates scaled planar
odometry increments. It publishes the same modified odometry as both `/odom`
and `odom -> base_footprint`, avoiding a clean-TF bypass of the scale error.
Ground truth is never modified. The three seeds are 1, 2 and 3. Individual noise
and slip contributions were not isolated; this is a combined sensitivity test.
The existing clean map and controller settings are used in both groups.

### Step 3: logical host/robot boundary

The unchanged `/opt/replay/link_replay.py` is used **once per direction at a
time**, with no changes to its source or to the trace CSVs. Its single-topic
interface is handled by serialization wrappers:

```text
Host: Nav2 / AMCL (+ SLAM if launched)
  velocity smoother -> /host/cmd_vel -> command envelope
    -> replay_commands -> robot command envelope decoder
Robot: local collision monitor -> /cmd_vel_nav -> watchdog -> base

Robot: bridge + state publisher -> optional imperfections
  -> /robot/scan, /robot/odom, /robot/tf, /robot/tf_static
    -> sensor bundle -> replay_sensors -> host decoder
Host: /scan, /odom, /tf, /tf_static -> AMCL / Nav2
```

The local proximity monitor uses **undelayed robot-side scans and TF**, as required
by `custom-base.md`; the watchdog is downstream of that local gate. Neither is
moved to the host. Nav2 planning, AMCL and the velocity smoother use delayed
host-side sensors. The local gate retains its original 0.40 m stop polygon and
all original thresholds. Its node name stays unnamespaced to preserve the Nav2
lifecycle bond identity; robot-side placement is enforced by its input topics.
The first transport probe exposed a bond mismatch when only this node was
namespaced. Its physical navigation result is retained as a setup probe and is
not substituted for the three final matrix trials.

Commands and sensor bundles are `std_msgs/String` envelopes carrying ROS CDR
serialization in base64, with a monotonic send timestamp. Command envelopes also
carry sequence numbers. No timestamp is restamped on receipt. Sensor bundles
are emitted at up to 50 Hz, with only new scan/odom/TF data since the previous
bundle. This adds up to 20 ms of batching beyond the requested replay delay;
receipt logs measure envelope age. The 10 Hz lidar rate is unchanged.

Only robot-origin TF crosses the sensor direction: odom-to-base and wheel/fixed
transforms. Host AMCL produces `map -> odom` locally. Static TF is cached on the
robot, repeated in a bundle about once per second, and republished by the host
with transient-local durability, compensating for the replay tool's volatile
QoS. Original frame names and dynamic stamps are preserved. A single bundled
FIFO correlates the sensor delays and can hold a scan behind TF/odom traffic;
independent per-topic congestion, serialization bandwidth and real network
transport are not reproduced. Clock synchronization error is not modeled:
`/clock` is a shared, undelayed simulation timebase.

The test asserts that only the host decoder publishes host `/scan` and `/odom`,
that host `/tf` publishers are only AMCL and the decoder, that only the local
collision monitor publishes the watchdog input, and that only the watchdog
publishes `/cmd_vel`. Test ground truth, CPU/expiry instrumentation, lifecycle
commissioning services and action control are out-of-band. This is logical topic
separation in one offline container, not two physical computers or isolated DDS
domains. No Nav2 node subscribes to robot raw scan/odom/TF topics.

All link profiles retain the step-2 imperfections, so delay effects are compared
with the imperfections-on no-link controls, not silently with an ideal robot.
The clean obstacle reference is 0.2298856 m conservative clearance; the matched
imperfect reference is 0.2473321 m. Both comparisons are reported.

Constant profiles use 50, 100 and 200 ms **each way**. Measured profiles read the
repository CSVs from a read-only `/traces` mount (the older image lacks the 2 s
stall CSV). Half RTT is used in each direction, preserving the existing model's
symmetry assumption and FIFO behavior. The baseline, bad-episode and stall
maximum RTTs are respectively 112.444, 548.843 and 2043.117 ms; the stall file
also contains 13 empty/lost samples. This does not reconstruct the measured
asymmetric Pi-side arrival holes exactly.

Each short route deliberately samples a **30 s unchanged trace window** around
its strongest event, with `--no-loop`; afterwards the replay holds the final
sample. The trace starts at `peak_s - 10` for navigation and `peak_s - 3` for the
obstacle approach. Replay processes restart at the phase boundary, with no
concurrent duplicate instance, then the test waits 1 s before issuing commands.
Thus the peak occurs during motion, rather than after a short run has already
finished. Complete 180–400 s traces are not claimed as executed end to end.
Synthetic 1, 2 and 5 s outages use 50 ms base delay, FIFO `hold` mode, first event
at 10 s for navigation / 3 s for obstacle approach, with a 1000 s period (one
outage within these test durations). Buffered headerless commands may re-arm the
existing receipt-based watchdog when released; creation-age rejection is not
silently added to the existing watchdog.

`degradation_criteria.json` was fixed before collecting the final link matrix.
A physical arrival failure is distinct from degradation. Degradation includes
a moving watchdog expiry, median time >1.25 times the matched no-link control,
median goal-error increase >0.05 m, or obstacle clearance loss >0.02 m. Any
smaller approach-clearance reduction is still reported. Tested points bound a
threshold; they do not prove a continuous sharp limit between them.

RTF is reported for every run and complete 10 s window. The matrix explicitly
uses `PHASE1_RTF_POLICY=report`: a sub-0.95 sample prints a warning and writes
`RTF_STOP`, while the requested behavioral test continues. Such a run is marked
**timing-invalid** and excluded from a validated link-delay criterion. At RTF r,
a d-second wall delay spans approximately r*d simulated seconds, while the
500 ms wall watchdog also expires after r*500 ms of simulated motion. Slow runs
can therefore make the same nominal network delay appear less severe spatially,
while host scheduling can add other stalls. Neither is treated as clean evidence
that the real-time link is safe. The default policy outside this matrix remains
the earlier strict stop behavior.

<!-- measured-matrix-start -->
### Measured step 1: five completed clean startups

| Run | Ground-truth arrival | Position error m | Heading error rad | Goal time s | Nav2 cores | RTF / min 10 s |
|---|---|---:|---:|---:|---:|---:|
| startup-1 | True | 0.130 | 0.072 | 17.48 | 0.792 | 0.997 / 0.998 |
| startup-repeat-1 | True | 0.120 | 0.068 | 17.73 | 0.785 | 0.998 / 0.998 |
| startup-repeat-2 | True | 0.126 | 0.062 | 17.63 | 0.821 | 0.996 / 0.994 |
| startup-repeat-3 | True | 0.109 | 0.066 | 17.54 | 0.816 | 0.995 / 0.992 |
| startup-confirm | True | 0.113 | 0.074 | 17.65 | 0.831 | 0.996 / 0.995 |

All five first goals completed with action status 4 after the two active polls. The later manager-confirmation check also passed in the final link trials; every final matrix report records it. Five successful startups are a repeatability check, not a statistical guarantee.

### Measured step 2: imperfections enabled

| Run | Physical arrival | Goal error m | Goal time s | Nav2 cores | RTF / min 10 s | Timing valid |
|---|---|---:|---:|---:|---:|---|
| imperfect-1 | True | 0.120 | 17.19 | 0.840 | 0.995 / 0.995 | True |
| imperfect-2 | True | 0.117 | 17.50 | 0.871 | 0.988 / 0.982 | True |
| imperfect-3 | True | 0.124 | 19.91 | 0.913 | 0.893 / 0.807 | False |

Physical success was 3/3 with imperfections versus 5/5 clean. Across all three imperfect runs, median error was 0.120 m versus 0.120 m clean, median wall goal time 17.50 versus 17.63 s, and mean Nav2 CPU 0.874 versus 0.809 cores. The third imperfect run is timing-invalid. Restricting to the two timing-valid imperfect runs gives median time 17.34 s and mean Nav2 CPU 0.855 cores. These small samples do not establish a performance improvement.

| Obstacle control | Pass | Conservative clearance m | Final 1 s drift m | Nav2 approach cores | RTF / min 10 s |
|---|---|---:|---:|---:|---:|
| Earlier clean no-link | True | 0.229886 | 0 | 0.78426 | 0.99763 / 0.99707 |
| Imperfect no-link | True | 0.247332 | 0.000000 | 0.787 | 0.997 / 0.996 |

### Measured step 3: ordered link cases

Triples are repetitions 1 / 2 / 3. Goal error and arrival are judged on ground truth after the same 2 s settle, with the original 0.20 m / 0.15 rad limits. Goal time is wall time from action submission to result; an `abort` duration is not a time-to-goal, which is unachieved for that run. CPU is mean cores over complete one-second samples inside that action, including AMCL and the local Nav2 collision-monitor executable. Replay/wrapper/Gazebo CPU is excluded from that group but affects RTF. **SLAM Toolbox was not launched in saved-map AMCL trials: its observed process CPU was 0.000 cores in every case, not an active-SLAM benchmark.**

| Case | Physical goals | Goal errors m | Goal/result times s | Nav2 cores | Overall RTF | Timing valid |
|---|---:|---|---|---|---|---|
| link50 | 3/3 | 0.117 / 0.123 / 0.116 | 18.10 / 17.69 / 18.50 | 0.828 / 0.822 / 0.831 | 0.976 / 0.986 / 0.980 | yes / yes / yes |
| link100 | 3/3 | 0.128 / 0.109 / 0.110 | 18.71 / 19.25 / 18.70 | 0.822 / 0.822 / 0.825 | 0.974 / 0.983 / 0.982 | yes / yes / yes |
| link200 | 3/3 | 0.099 / 0.102 / 0.105 | 19.91 / 19.25 / 19.73 | 0.876 / 0.827 / 0.851 | 0.940 / 0.982 / 0.974 | **no** / yes / yes |
| baseline | 3/3 | 0.123 / 0.115 / 0.122 | 17.39 / 17.51 / 17.91 | 0.812 / 0.841 / 0.852 | 0.988 / 0.988 / 0.990 | yes / yes / yes |
| bad | 3/3 | 0.129 / 0.131 / 0.125 | 19.39 / 20.04 / 18.51 | 0.901 / 0.946 / 0.838 | 0.866 / 0.839 / 0.949 | **no** / **no** / **no** |
| stall | 3/3 | 0.123 / 0.134 / 0.118 | 18.67 / 18.18 / 18.46 | 0.824 / 0.803 / 0.785 | 0.953 / 0.985 / 0.991 | **no** / yes / yes |
| outage1 | 3/3 | 0.125 / 0.134 / 0.123 | 18.73 / 19.11 / 18.55 | 0.840 / 0.863 / 0.823 | 0.947 / 0.961 / 0.983 | **no** / **no** / yes |
| outage2 | 1/3 | 0.932 / 0.110 / 0.939 | 11.27 abort / 20.05 / 11.32 abort | 0.819 / 0.826 / 0.831 | 0.979 / 0.987 / 0.967 | yes / yes / yes |
| outage5 | 0/3 | 0.970 / 0.946 / 0.941 | 11.33 abort / 11.31 abort / 11.26 abort | 0.837 / 0.814 / 0.826 | 0.967 / 0.985 / 0.984 | yes / yes / yes |

Expiry counts below start at goal submission. Idle expiry after normal completion is included in WD; moving WD isolates expiry following a nonzero command. Stops count observed stationary bouts of at least 0.2 s after motion, including normal arrival. Very short stops can fall below this conservative sampled-duration criterion: stall repetition 2 had approximately 0.15 s of sampled stationary ground truth during a 0.60 s zero-command interval. Receipt age includes replay and scheduling, measured before decoding; outage5 includes its post-abort observation through queue release, while other cases use the action interval; sensor generation-to-bundle batching adds up to 20 ms beyond envelope age.

| Case | WD expirations | Moving WD | Stops ≥0.2 s | Max command envelope age s | Max sensor envelope age s | Min 10 s RTF |
|---|---|---|---|---|---|---|
| link50 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 | 0.057 / 0.056 / 0.057 | 0.060 / 0.060 / 0.056 | 0.968 / 0.981 / 0.972 |
| link100 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 2 / 1 | 0.108 / 0.106 / 0.109 | 0.110 / 0.110 / 0.106 | 0.972 / 0.975 / 0.980 |
| link200 | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 | 0.255 / 0.207 / 0.206 | 0.240 / 0.211 / 0.209 | 0.876 / 0.973 / 0.952 |
| baseline | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 | 0.060 / 0.059 / 0.060 | 0.060 / 0.059 / 0.061 | 0.986 / 0.985 / 0.987 |
| bad | 1 / 1 / 1 | 0 / 0 / 0 | 1 / 1 / 1 | 0.276 / 0.277 / 0.281 | 0.279 / 0.276 / 0.281 | 0.887 / 0.691 / 0.918 |
| stall | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1.023 / 1.024 / 1.025 | 1.026 / 1.024 / 1.026 | 0.940 / 0.980 / 0.985 |
| outage1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1.001 / 0.978 / 0.995 | 0.992 / 0.996 / 0.994 | 0.892 / 0.936 / 0.977 |
| outage2 | 2 / 2 / 2 | 1 / 1 / 1 | 2 / 2 / 2 | 1.998 / 1.969 / 1.989 | 1.990 / 1.990 / 1.997 | 0.972 / 0.987 / 0.963 |
| outage5 | 2 / 2 / 2 | 1 / 1 / 1 | 2 / 2 / 2 | 4.986 / 4.956 / 5.004 | 4.986 / 4.992 / 4.990 | 0.956 / 0.981 / 0.983 |

Each obstacle trial first navigates to the corner, then continuously commands 0.10 m/s upstream of replay. The approach window is 10 s plus the synthetic outage duration (11 / 12 / 15 s), allowing resumed motion to reach the unchanged obstacle. For outage2 and outage5 only, preparation uses a documented 50 ms link without an outage; the requested outage begins in the obstacle phase. This isolates proximity stopping from a failed preparatory navigation. The obstacle event is restarted for that approach, not accidentally consumed during the preparatory goal. WD/stops cover the entire trial including preparation. Clearance is the minimum over the full ground-truth trace against the obstacle AABB minus the conservative 0.17 m robot radius; final stop clearance is also retained in JSON.

| Case | Obstacle stop | Minimum clearance m | Closer than clean / imperfect | WD / moving WD / stops | Nav2 approach cores | RTF / min 10 s | Timing valid |
|---|---|---:|---|---|---:|---|---|
| link50 | True | 0.241 | False / True | 2 / 0 / 2 | 0.813 | 0.981 / 0.972 | True |
| link100 | True | 0.241 | False / True | 2 / 0 / 2 | 0.851 | 0.968 / 0.966 | True |
| link200 | True | 0.237 | False / True | 1 / 0 / 2 | 0.892 | 0.957 / 0.946 | False |
| baseline | True | 0.238 | False / True | 2 / 0 / 2 | 0.875 | 0.972 / 0.970 | True |
| bad | True | 0.248 | False / False | 2 / 0 / 2 | 0.796 | 0.990 / 0.988 | True |
| stall | True | 0.239 | False / True | 4 / 2 / 3 | 0.954 | 0.944 / 0.929 | False |
| outage1 | True | 0.241 | False / True | 4 / 2 / 3 | 0.865 | 0.974 / 0.960 | True |
| outage2 | True | 0.243 | False / True | 3 / 1 / 3 | 0.821 | 0.983 / 0.969 | True |
| outage5 | True | 0.244 | False / True | 3 / 1 / 3 | 0.845 | 0.972 / 0.967 | True |

Raw per-run reports, original trace/command samples, CPU samples, replay logs, receipt ages and launch snapshots are under ignored `results/<label>/`. Derived detailed tables are local generated artifacts `results/matrix-summary.md` and `results/matrix-summary.json` (not published); `scripts/summarize_matrix.py` regenerates them. No results were staged.

<!-- measured-matrix-end -->

### Observed link criterion and failure diagnosis

The **lowest tested synthetic outage causing degradation was 1 s**, through a
moving watchdog expiry, with physical goal success still 3/3. Only repetition 3
of that navigation case and its obstacle test were timing-valid, so the
real-time repeatability evidence for 1 s remains limited. The separate stall
trace also caused moving expiry in both timing-valid navigation repetitions;
its approximately 1.02 s peak one-way delay is mixed with recorded drops and
FIFO hold effects, and is not an isolated constant-delay threshold.

The **lowest tested outage causing navigation failure was 2 s**: 1/3 goals
succeeded, with all three runs timing-valid. The two failures returned action
status 6 / error 102. Their controller logs report transform data too old when
converting the end pose from map to odom, followed by action abort. The physical
robot stopped about 0.93–0.94 m from the goal. The 5 s outage failed 3/3 with
valid timing, at about 0.94–0.97 m error. After those three failures no controller,
TF-tolerance, watchdog or model retuning was attempted; the experiment moved to
the separate obstacle test. These are link-induced navigation failures, not
startup rejections or evidence of a changed wheel calibration.

All 5 s navigation runs were observed until approximately 17 s after goal
submission, including held-queue release after the early abort. Maximum envelope
age reached approximately 5 s in both directions. Additional displacement during
the post-abort observation was 1.0 / 1.2 / 4.5 mm. This does **not** make buffered
commands fresh: the unchanged watchdog checks time since receipt, so released
old commands can re-arm it. Production creation-age/sequence rejection remains
unverified and was not silently added to this test.

No constant delay tested (50 / 100 / 200 ms each way) caused physical goal
failure or a moving watchdog expiry. All goal-error, median-time and clearance
changes stayed within the predeclared material-degradation thresholds. The
50 ms, 100 ms and baseline-trace cases had valid timing in all four trials.
The 200 ms case had only two timing-valid navigation trials, and its obstacle
trial was timing-invalid: the full 200 ms envelope is **not validated** by this
session. All three bad-episode navigation trials were timing-invalid; their
3/3 physical arrivals cannot establish real-time suitability of that trace.

For phase 3, distinguish the two criteria: **continuous delay was tolerated at
the tested points; a 1 s outage degraded operation and 2 s caused intermittent
failure**. The lowest tested failing impairment is an outage length, not a
constant one-way-delay limit. There is no tested outage point below 1 s and no
constant point above 200 ms, so a sharp boundary between tested points is not
claimed. A receipt gap must remain below the existing 500 ms watchdog timeout
to avoid an intentional watchdog stop; an engineering margin and a production
fresh-command policy have not been established here.

All nine link obstacle trials produced an explicit local collision-monitor STOP,
zero measured final-one-second drift and an unexpired watchdog at the final
proximity stop. Minimum clearances were 0.237–0.248 m. None approached closer than
the original clean no-link reference (0.229886 m). Eight approached closer than
the matched imperfect reference (0.247332 m), by at most about 10 mm; the
bad-episode obstacle trial stopped slightly farther away. The local scan/TF
safety path is therefore an essential condition of these results.

Nine of the 36 final link trials were timing-invalid (seven navigation and two
obstacle). Minimum complete 10 s RTF reached 0.691 in bad repetition 2; the
lowest overall link-run RTF was 0.839. Every violation was printed and retained,
not silently accepted. The wall-delay/spatial distortion described above prevents
using these trials to validate a real-time link criterion. No claim is made
about the cause of the host scheduling/compute shortfalls, or about sub-10-second
RTF minima. The noise-only third trial was also timing-invalid (overall 0.893,
minimum window 0.807). These invalid trials were not repeatedly rerun to select
better numbers.

### Commands executed and verification

`colima status` was run first, and again after the matrix; it remained running.
The sequential runners invoked `bash apps/sim-env/phase1/run.sh MODE LABEL
mapping-1 PROFILE SEED` for these retained label groups (default clean arguments
were omitted on some direct invocations):

| Mode | Labels actually run | Profile / seeds |
|---|---|---|
| navigate | startup-1, startup-2 | clean |
| navigate | startup-repeat-1 through startup-repeat-4, startup-confirm | clean |
| navigate | imperfect-1 through imperfect-3 | imperfect / 1, 2, 3 |
| obstacle | imperfect-obstacle-1 | imperfect / 1 |
| navigate | link50-1 | link50 / 1; preliminary bond-identity probe |
| navigate | matrix-CASE-1 through matrix-CASE-3, for all nine CASE values | matching profile / 1, 2, 3 |
| obstacle | matrix-CASE-obstacle-1, for all nine CASE values | matching profile / 1 |

The ordered matrix was executed through:

```bash
python3 apps/sim-env/phase1/scripts/run_link_matrix.py link50
python3 apps/sim-env/phase1/scripts/run_link_matrix.py link100 link200 baseline bad stall outage1 outage2 outage5
python3 apps/sim-env/phase1/scripts/summarize_matrix.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker ps --format '{{.Names}} {{.Status}}'
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

Python files were parsed with `ast.parse`; shell syntax and whitespace checks
passed. Each simulation invocation also ran the existing generated-URDF/world
validation in `session.sh`. The installed WheelSlip example and plugin presence
were inspected in the existing image. Two guessed header lookups failed; the
installed example provided the supported configuration tags, without a rebuild.
The launcher-source cleanup problem and collision-monitor bond problem were
resolved as described above; no problem received more than three attempted
approaches. Expected navigation failures in the outage matrix were recorded
without attempts to hide them by changing navigation parameters.

The existing image stayed at
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`.
No simulation containers remained after the matrix. Git diff confirmed no
changes to the nominal URDF/world, original Nav2/SLAM configuration, watchdog,
replay source/traces or ros2-link Dockerfile. No packages were downloaded, no
hardware was used, and no commit or push was made. Unrelated existing files were
left alone; nothing under results was staged.

### Still unverified after step 3

- Fully real-time repeatability of all three imperfect runs, the 200 ms case,
  bad-episode navigation, and every stall/outage1 trial. These have explicit
  invalid timing samples above.
- Active SLAM mapping CPU or mapping quality under the new imperfections/link;
  these saved-map tests use AMCL. The earlier mapping result was not rerun.
- Physical calibration of the assumed noise/slip values, isolated contributions
  of each imperfection, and measured wheel-slip percentages.
- A finer outage failure boundary between 1 and 2 s, behavior below 1 s, constant
  delays above 200 ms, longer routes, more repetitions and dynamic obstacles.
- Complete end-to-end trace playback, asymmetric links, independent topic queues,
  real bandwidth limits, cross-machine DDS isolation and clock synchronization.
- Production stale-command rejection after held-queue release, deadline guarantees
  under CPU starvation, and transfer of Mac/Colima CPU figures to Pi/Jetson.

Work stops here after step 3; no phase-3 compute variant is selected by this test.

<!-- timing-revalidation -->
## RTF diagnosis, timing revalidation and outage boundary, 19 December 2026

This follow-up supplements the preceding historical tables. Original valid trials were retained, original invalid reports were not overwritten or reclassified, and every new attempt is shown below. The base, Nav2/AMCL, watchdog, replay implementation and CSVs were not retuned. All runtime containers used `--network none`. Colima was running when checked first; it was neither restarted nor resized.

### Step 1: measured load and limits of the diagnosis

The first run was the previously invalid bad-trace/seed-1 slot, instrumented before any other replacement. It then served as that slot’s timing-valid replacement rather than being repeated. The one-second guest monitor separates process groups and Gazebo threads, `/proc/stat` CPU utilization, PSI pressure, available memory, swap and cgroup throttling. Mac `top` samples every 2 s, stores process names without arguments, and excludes its first baseline sample. Per-process CPU uses complete samples inside NavigateToPose; Mac idle covers the whole container lifetime, including startup. One core is 100% CPU.

| Component | Diagnostic mean cores | Diagnostic peak 1 s cores | Range of run means, new linked trials |
|---|---|---|---|
| gazebo | 0.446 | 0.458 | 0.436–0.456 |
| nav2 | 0.781 | 0.825 | 0.777–0.821 |
| replay_commands | 0.112 | 0.119 | 0.109–0.116 |
| replay_sensors | 0.120 | 0.129 | 0.117–0.125 |
| link_supervisor | 0.000 | 0.000 | 0.000–0.000 |
| sensor_adapter | 0.076 | 0.089 | 0.076–0.081 |
| bridge | 0.250 | 0.259 | 0.246–0.259 |
| watchdog | 0.263 | 0.269 | 0.259–0.268 |
| link_io | 0.062 | 0.079 | 0.060–0.065 |
| test_driver | — | — | 0.849–0.916 |
| monitor | 0.004 | 0.010 | 0.002–0.004 |

The diagnostic RTF was 0.993 overall / 0.989 minimum complete 10 s. Supervisor CPU below the sampled CPU accounting resolution rounds to zero; it is not a claim that the process has no cost. The first three runs grouped the test driver under `other`; later runs identify it explicitly. Tagged linked-trial test-driver means were 0.849–0.916 cores. The harness therefore contributes material guest CPU load; the monitor itself is separately measured. SLAM was inactive in saved-map AMCL trials.

| Resource | Diagnostic measurement |
|---|---|
| Allocation | Mac: 8 CPUs / 32 GiB; Colima: 4 vCPUs / 8,308,363,264 bytes |
| Guest CPU busy, mean / peak | 76.6% / 79.4% |
| Guest CPU PSI some, measured interval | 48.8% |
| Guest available memory minimum / swap used | 6661500 KiB / 0 KiB |
| Guest CPU quota / throttle count increase | max 100000 / 0 |
| Guest reported steal / memory PSI / IO PSI | 0.000 / 0.000 / 0.000 |
| Mac CPU idle, mean / minimum | 47.3% / 33.6% |
| Gazebo hottest sampled thread | 0.279 cores |
| Thermal/performance warnings | No warning level recorded by pmset before/after; CPU frequency was not measured |

Across all 18 new linked trials, guest CPU busy means ranged 76.6–79.1%; Mac whole-trial idle means ranged 29.4–47.3%. No new trial missed the timing limits. Background pmd, Spotlight/mds, WindowServer, terminal and Codex/UI processes continued to run. Spotlight reached about one core during link200. No other workload was deliberately launched and no unrelated process was stopped. Run averages show Mac CPU headroom, but a 2 s sample in outage175 repetition 3 had only 4.79% idle (95.21% busy), during navigation. At that time the visible processes included the VM, pmd, indexing, display and endpoint/security-management services. The nearest guest CPU sample was about 82.5% busy. The run still passed at overall RTF 0.986 / minimum 10 s 0.979; this overlap does not establish a causal bottleneck, and the top-12 process list is not a full attribution of host CPU. Guest runnable-task contention was measured, with CPU PSI despite average utilization below four full cores. No guest swap use or cgroup throttling was observed. Mac sampled swap-in/out interval totals were 0 / 0. These are measurements of the new runs, not retroactive evidence about the previous 0.691 RTF window.

**Historical cause remains unverified.** The old dips did not recur, so there is no measured low-RTF interval to correlate with the new component/host samples. The data show guest scheduling pressure and substantial test-driver overhead; they do not prove that either caused the historical drops. No one-second Gazebo-thread saturation, guest memory exhaustion or cgroup throttling was observed. Short Mac CPU-busy bursts were observed, so average headroom cannot rule out brief host contention. No new RTF violation occurred during them. Reported zero guest steal is not proof against every host scheduling pause.

**VM proposal, not applied:** a controlled 4-to-6-vCPU comparison could test whether more guest burst capacity reduces the observed runnable-task pressure. It might help guest pressure; it is not established as a cure for the old dips, cannot speed a serial task by itself, and could reduce Mac headroom during background bursts. Existing 4-vCPU runs met timing, so resizing was not required for this task. Any resize/restart requires explicit permission; no resize, restart, CPU affinity or priority change was made.

### Step 2: original invalid attempts and replacements

`config/degradation_criteria.json` specifies `timing_valid_minimum_rtf: 0.95` without a separate window threshold. Following its existing interpretation, **both overall RTF and every complete 10 s window must be at least 0.95**. This is stricter than the suggested 0.90 window floor. The criteria file is unchanged; the helper now reads those limits instead of embedding constants. Reports include the limits used. Behavioral trials finish under report policy, but the runner accepts a slot only after checking timing independently. A timing-valid navigation failure would count as a measured failure, not trigger a retry. Each invalid slot has a three-attempt cap.

The original invalid attempts remain part of the record:

| Historical attempt | Physical pass | Overall RTF | Min 10 s RTF | Timing disposition |
|---|---|---|---|---|
| matrix-link200-1 | True | 0.940 | 0.876 | invalid, retained |
| matrix-link200-obstacle-1 | True | 0.957 | 0.946 | invalid, retained |
| matrix-bad-1 | True | 0.866 | 0.887 | invalid, retained |
| matrix-bad-2 | True | 0.839 | 0.691 | invalid, retained |
| matrix-bad-3 | True | 0.949 | 0.918 | invalid, retained |
| matrix-stall-1 | True | 0.953 | 0.940 | invalid, retained |
| matrix-stall-obstacle-1 | True | 0.944 | 0.929 | invalid, retained |
| matrix-outage1-1 | True | 0.947 | 0.892 | invalid, retained |
| matrix-outage1-2 | True | 0.961 | 0.936 | invalid, retained |
| imperfect-3 | True | 0.893 | 0.807 | invalid, retained |

Every new step-2 attempt, in execution order (diagnostic included):

| Attempt label | New attempt | Physical pass | Goal error m | Goal time s | Nav2 cores | RTF | Min 10 s | Timing valid |
|---|---|---|---|---|---|---|---|---|
| rtf-profile-bad-1 | 1 | True | 0.128 | 17.69 | 0.781 | 0.993 | 0.989 | True |
| rtf-s2-link200-navigate-r1-a1 | 1 | True | 0.116 | 18.94 | 0.783 | 0.996 | 0.994 | True |
| rtf-s2-link200-obstacle-r1-a1 | 1 | True | 0.097 | 19.31 | 0.784 | 0.993 | 0.991 | True |
| rtf-s2-bad-navigate-r2-a1 | 1 | True | 0.130 | 17.64 | 0.787 | 0.994 | 0.993 | True |
| rtf-s2-bad-navigate-r3-a1 | 1 | True | 0.118 | 17.59 | 0.793 | 0.992 | 0.988 | True |
| rtf-s2-stall-navigate-r1-a1 | 1 | True | 0.129 | 18.30 | 0.786 | 0.992 | 0.989 | True |
| rtf-s2-stall-obstacle-r1-a1 | 1 | True | 0.123 | 18.44 | 0.783 | 0.994 | 0.992 | True |
| rtf-s2-outage1-navigate-r1-a1 | 1 | True | 0.113 | 18.58 | 0.783 | 0.997 | 0.995 | True |
| rtf-s2-outage1-navigate-r2-a1 | 1 | True | 0.112 | 18.69 | 0.777 | 0.995 | 0.993 | True |
| rtf-s2-imperfect-navigate-r3-a1 | 1 | True | 0.110 | 17.89 | 0.794 | 0.997 | 0.996 | True |

Each invalid slot needed **one new attempt**, hence two historical attempts including its preceding invalid original. There were **10 new step-2 trials**, all timing-valid, and no new invalid attempts to hide or discard. Seven valid original navigation slots were retained.

| Case | Valid originals kept | New attempts | Timing-valid physical arrivals | Original repetitions kept |
|---|---|---|---|---|
| link200 | 2 | 1 | 3/3 | 2, 3 |
| bad | 0 | 3 | 3/3 | none |
| stall | 2 | 1 | 3/3 | 2, 3 |
| outage1 | 1 | 2 | 3/3 | 3 |
| imperfect | 2 | 1 | 3/3 | 1, 2 |

Obstacle replacements (one new attempt each; original valid obstacle cases were not rerun):

| Case | Stop passed | Clearance m | Final 1 s drift m | WD expired at final stop | RTF | Min 10 s |
|---|---|---|---|---|---|---|
| link200 | True | 0.241501 | 0.000000 | False | 0.993 | 0.991 |
| stall | True | 0.237938 | 0.000000 | False | 0.994 | 0.992 |

### Step 3: outage boundary, every attempt

The new profiles change only configured synthetic outage length: 1.25 / 1.50 / 1.75 s. All retain the previous imperfections, 50 ms base delay each way, FIFO hold, event placement, route, watchdog and Nav2 settings. Each seed is used once per length. Every slot allowed up to three timing attempts; all nine needed only one.

| Attempt (all a1, timing-valid) | Physical goal | Error m | Yaw error rad | Goal time s | Action/status error | WD/moving WD/stops | Nav2 cores | RTF | Min 10 s |
|---|---|---|---|---|---|---|---|---|---|
| rtf-s3-outage125-navigate-r1-a1 | True | 0.138 | -0.001 | 19.05 | 4/0 | 2/1/3 | 0.800 | 0.994 | 0.993 |
| rtf-s3-outage125-navigate-r2-a1 | True | 0.122 | 0.039 | 18.90 | 4/0 | 2/1/2 | 0.797 | 0.992 | 0.990 |
| rtf-s3-outage125-navigate-r3-a1 | True | 0.122 | 0.020 | 18.60 | 4/0 | 2/1/2 | 0.786 | 0.993 | 0.991 |
| rtf-s3-outage150-navigate-r1-a1 | True | 0.121 | -0.004 | 18.70 | 4/0 | 2/1/2 | 0.798 | 0.992 | 0.989 |
| rtf-s3-outage150-navigate-r2-a1 | True | 0.118 | 0.011 | 18.59 | 4/0 | 2/1/2 | 0.798 | 0.993 | 0.990 |
| rtf-s3-outage150-navigate-r3-a1 | True | 0.126 | 0.052 | 19.80 | 4/0 | 2/1/2 | 0.785 | 0.994 | 0.990 |
| rtf-s3-outage175-navigate-r1-a1 | True | 0.108 | 0.073 | 19.85 | 4/0 | 2/1/3 | 0.792 | 0.995 | 0.992 |
| rtf-s3-outage175-navigate-r2-a1 | True | 0.133 | 0.049 | 18.84 | 4/0 | 2/1/2 | 0.788 | 0.995 | 0.992 |
| rtf-s3-outage175-navigate-r3-a1 | True | 0.116 | 0.055 | 19.56 | 4/0 | 2/1/2 | 0.821 | 0.986 | 0.979 |

WD includes the idle expiry after completion; every new boundary run had one moving expiry. Stops use the original observed-stationary-bout ≥0.2 s definition and include goal/rotation stops, so they are not a count of watchdog events alone. No new boundary goal was rejected or aborted. All nine returned action status 4 / error 0. The watchdog intentionally stopped the robot during loss; it did not malfunction.

**Longest tested outage with 3/3 timing-valid ground-truth arrivals: 1.75 s.** The 1.25, 1.50 and 1.75 s cases each passed 3/3. The revalidated 1 s case also passed 3/3. The first tested navigation failure remains **2 s**, using the original timing-valid data: 1/3 arrivals, with no rerun. The 5 s result remains 0/3, also not rerun. Therefore failure was first observed at the 2 s tested point; the transition lies between tested points only as an empirical bound, not a proven monotone or deterministic threshold.

The retained 2 s failures are diagnosed from their existing logs: action status 6 / error 102; the controller reports transform data too old converting map to odom, then fails to transform the end pose and aborts FollowPath/NavigateToPose. Requested data times exceeded available transform times by 1.012 s and 1.037 s. The unchanged RPP transform tolerance is 0.3 s (AMCL transform tolerance 1.0 s). This is a TF-freshness failure in the controller path; watchdog expiry is the expected local safety response and is not the navigation abort itself. The successful 2 s repetition shows variability between repetitions; contributions from event phase, scheduling and noise were not isolated. No transform tolerance, controller, watchdog or freshness policy was retuned.

The 1.75 s number is conditional on this short route, one event placement, three seeds, symmetric simulated FIFO hold and a local undelayed collision monitor. It is an arrival/recovery bound, **not an uninterrupted-operation or safe-link budget**: even 1 s causes a moving watchdog expiry. Outages between 1.75 and 2 s, alternate phase alignment and larger samples remain untested. Buffered commands are still receipt-based and can re-arm the watchdog after release; production no-automatic-resume behavior is not established.

### Commands run, artifacts and remaining limits

Commands were run from the repository root:

```bash
colima status
docker info --format 'VM CPUs={{.NCPU}} memory_bytes={{.MemTotal}}'
docker ps --format '{{.Names}} {{.Status}}'
sysctl hw.ncpu hw.physicalcpu hw.memsize
pmset -g therm
top -l 2 -s 1 -n 12 -o cpu -stats pid,command,cpu,threads
python3 apps/sim-env/phase1/scripts/profile_trial.py navigate rtf-profile-bad-1 bad 1
python3 apps/sim-env/phase1/scripts/revalidate_timing.py 2
python3 apps/sim-env/phase1/scripts/revalidate_timing.py 3
python3 apps/sim-env/phase1/scripts/report_revalidation.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

The runner invokes `profile_trial.py MODE LABEL PROFILE SEED` for every new label in the tables. Each wrapper invokes `bash apps/sim-env/phase1/run.sh MODE LABEL mapping-1 PROFILE SEED`, starts the 2 s Mac sampler, reads capacity/thermal state and preserves the exact arguments in `host-profile.json` with repository-relative paths. `summarize_load.py RESULTS_FOLDER` was run for all 19 new trials; the report generator repeats only offline summarization. Initial host inspection was blocked by the sandbox and was rerun with approved permissions; that was not a failed simulation attempt.

Raw data stay under ignored `results/<label>/`: Mac top samples, host metadata, guest CPU/thread/pressure samples, ground truth, replay and navigation logs. The local generated artifact `results/timing-revalidation-journal.json` (not published) records every slot/attempt and retention decision. Each new folder has `load-summary.json`. Impossible Mac per-process top counter values above 800% on this 8-CPU host are explicitly excluded in those summaries and retained in raw logs; they are not used as evidence of actual CPU consumption. Aggregate idle measurements remain separately reported.

No new timing-invalid attempt occurred and no repetition reached its three-attempt cap. Original invalid trials remain above and in the preceding matrix. Python syntax, shell syntax, diff whitespace and result-consistency checks were run. The existing image ID remained `sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`; no simulation containers remained afterwards. No packages, hardware, commit, push or staging were used. Unrelated existing files were left untouched.

Remaining unverified: the historical cause of RTF drops; a controlled VM-resize benefit; CPU frequency/thermal throttling at finer resolution; active SLAM CPU under link impairment (SLAM remained inactive); longer/full-trace and asymmetric-link behavior; finer outage points and phase alignment; production rejection of stale queued commands and stop-without-automatic-resume. Current real-time revalidation replaces the old timing limitation for the selected cases, not those broader limits.

Work stops after step 3.

<!-- command-freshness-results -->
<a id="command-freshness-results"></a>

## Command freshness policy, 19 December 2026: steps 1–4

Option **B** is implemented as a simulated SBC ROS 2 node, with **A** retained as
`resume_policy`. This is simulation evidence, not hardware validation or promotion
of the draft thresholds to requirements. All runs used the existing offline image,
`--network none`, synthetic fixtures and the saved `mapping-1` map. Colima was
running at both initial checks; no restart, resize, packages, priority/affinity
changes or unrelated workload was launched. Background macOS activity was not
controlled. No commit, push or staging was performed.

### Step 1: implementation and retained setup attempts

```text
Nav2 smoother /host/cmd_vel -> host String envelope -> unchanged replay_commands
  -> /link/commands_rx -> velocity_gate -> /robot/cmd_vel_remote
  -> unchanged local collision_monitor -> /cmd_vel_nav
  -> unchanged receipt watchdog -> /cmd_vel -> Gazebo
```

`link_io.py` stamps on the host-side smoother callback, before serialization and
replay. `std_msgs/String` carries the original CDR/base64 Twist, `seq`,
`sent_wall_s` and `goal_id`; replay accepts this arbitrary ROS type through
`--type std_msgs/msg/String`. Nothing is restamped on receipt. Both source inspection
and the scripted ROS round trip verified compatibility; replay and traces were
not edited. This is a simulation envelope, not a new Nav2 message-type claim.
Sequence numbers are global for the source process; restarting the source while
the gate lives requires a new session design and is not supported here.

`config/velocity_gate.yaml` gives startup parameters: `max_age_s=0.250`,
`offset_limit_s=0.050`, `recovery_commands=5`, `resume_window_s=2.0`,
`resume_policy=B`. Additional explicit simulation parameters are
`clock_sample_timeout_s=1`, `check_hz=100`, `status_hz=20`,
`max_linear_m_s=0.3`, `max_angular_rad_s=0.8` (the unchanged watchdog/base limits).
The timer uses steady wall time, independent of ROS simulation time. Only fresh
commands are forwarded; no nonzero command is periodically replayed. A transition
to stopped sends an explicit zero once, then silence lets the independent 500 ms
receipt watchdog expire as well. It is not replaced or retuned.

The age deadline is creation time plus max_age, not receipt time plus max_age.
The order frontier includes valid recovery candidates, preventing duplicate
packets from filling the five-command streak. Rejected packets interrupt the
streak. The gap is the interval from the last fresh receipt to the **first** fresh
recovery candidate; the five-command check is separate. B latches after a gap
above 2 s, a terminal Nav2 result, missing/invalid clock calibration or a clock
fault; A latches after every expiry. A new goal ID is required to clear a latch,
and five consecutive fresh ordered valid commands then release the stop.
Repeated status for an old or terminal goal cannot re-arm it. Changing goals
also clears any old motion. A goal must be accepted/executing (status 1/2), with
the envelope ID matching the active goal. Completed, canceled and aborted goals
all stop the gate. Goal/status control remains out-of-band in this simulation.

Clock calibration is a separate synthetic oracle on `/experiment/clock_offset`,
not an estimate derived from one-way command age. The host clock is
`monotonic + injected_offset`; the gate compares `robot_now + measured_offset`
with the original creation stamp. This tests the policy using a known offset;
it does not implement or validate chrony, network clock estimation, asymmetry or
cross-machine steady-clock synchronization. Faults require healthy calibration
and a new goal before recovery. Exactly ±50 ms is permitted: the document says
**above** 50 ms, so faulting at the boundary would conflict with that rule.
The older root README principle and Wi-Fi open-point wording still describe
strict no-resume behavior; the dated B decision takes precedence for this test.
No safety wording in platform documentation was changed by this implementation.

`/velocity_gate/status` publishes accepted, stale, out_of_order, duplicates,
expiries, offset-fault episodes, invalid and blocked counters, plus clock offset,
state, recovery count, active goal and last-input receipt time/sequence. `gate-events.jsonl` records each envelope
and admission decision. Receipt/output logging is evidence, not a hard real-time
motor deadline guarantee. Test replay deliberately retains reliable depth 1000
to exercise held bursts; best-effort/depth-1 production transport remains untested.
`run.sh` retains the historical gate-off default for old trials; explicitly use
`PHASE1_GATE=B` (or A) for this policy. The gate node itself defaults to B.

| Setup / implementation attempt | Observed result |
|---|---|
| Initial `colima status`; repeated after interruption | Running; no restart/resize |
| Required documentation read | Full freshness decision, topology, Wi-Fi, safety, watchdog, matrix, RTF and outage sections read before edits; truncated combined reads were repeated |
| Initial Docker socket query | Sandbox permission denied; approved elevated query succeeded; no container was running |
| Replay compatibility inspection | Arbitrary `--type` supported; String envelope confirmed in ROS checks below |
| Interrupted first matrix invocation | Runner survived; its first result was retained and no slot was overwritten |
| Final audit: goal changes / malformed and invalid input | Added explicit zero on goal change, planar/base-limit validation and unconditional timeout of interrupted recovery; final unit/ROS regression below |

### Step 2: every unit/ROS attempt, without Gazebo

The scripted source passes the stamped envelope through the unchanged replay
with a 5 ms delay and publishes synthetic action status and independent clock
calibration. Checks cover fresh/stale/order/duplicate admission, five-command
recovery at gaps 0.3/1/1.9/2.1 s, aborted-goal blocking, new-goal rearming, and
signed 50/100 ms offsets. Unit tests additionally cover the exact 2 s resume
boundary, exact 250 ms age, missing calibration and interrupted recovery.

| Attempt | Checks / outcome | Disposition |
|---|---|---|
| Unit invocation 1 | 8 tests passed | Retained |
| ROS `freshness-s2-ros-a1` | 4 checks passed; duplicate-source check failed because the source sent a second out-of-order number | Test-source error; fixed the sequence, retained all logs |
| Unit invocation 2 | 8 tests passed after offset-counter cleanup | Retained |
| ROS `freshness-s2-ros-a2` | 62 checks passed, both A and B | Retained |
| Goal-change/invalid-input unit invocation | 9 tests passed, including zero on goal change | Retained |
| ROS `freshness-s2-ros-a3` | 3 checks passed; stale-rejection assertion failed on an older status counter; event log shows rejection at 308 ms | Test acknowledgement race; retained |
| ROS `freshness-s2-ros-a4` | 68/68 checks passed after matching-receipt acknowledgement | Retained |
| Final state-review unit invocation | 11 tests passed, including interrupted-recovery timeout and initial recovery restart | Retained |
| ROS `freshness-s2-ros-a5` | 70/70 checks passed; includes interruption followed by a gap above 2 s, in both policies | Passed final regression |

The final hardening followed the physical matrix: invalid messages and a new goal
arriving while motion was active, and duplicate-interrupted recovery followed by a long gap, were not inputs in those physical trials. The
full Gazebo matrix was not repeated after those edge-case changes. Final ROS
checks exercise the added branches; receipt timestamps were added to status so
checks wait for the corresponding command rather than a timer phase; physical behavior under those malformed/new-
goal-during-motion inputs remains unverified.

### Step 3: stale-release and clock injection, every attempt

All holds use the **unchanged measured baseline CSV**, its existing 30 s/no-loop
window, plus a configured symmetric FIFO hold in the existing replay. Lengths
are 0.3/0.6/1/2/5 s; commands and sensor bundles are both held, as in the prior
harness. Nav2 and AMCL stay active. No base, Nav2, collision monitor, watchdog,
replay code, trace or nominal imperfection value was retuned. Reports continue
through release even if Nav2 aborts early. `arrival` below means physical Nav2
arrival; its absence is expected for a clock fault, not a failed gate check.
Only timing-invalid slots are retried, at most three attempts including the
initial attempt; no timing-valid behavioral failure is rerun.

Release is the first received envelope in the oldest stale cohort (age greater
than `max(0.250, hold-0.20)`), selected from actual receipt logs rather than the
supervisor phase timestamp, which precedes replay process startup. Δ1s is the
net ground-truth XY displacement from the nearest pose to release to the nearest
pose one second later, in mm. Poses are sampled at about 20 Hz. Raw sample-time
errors and yaw changes are retained in `freshness-summary.json`. This observation
includes braking and legitimate fresh-command motion; it is **not** by itself a
causal estimate of displacement due only to stale commands. Off forwarded counts
come from the unchanged direct decoder path; on counts come from gate events.
For short holds, fresh traffic resumes and nonzero Δ1s is expected under B.

| Attempt label | Arrival | RTF / min 10 s | Timing valid | Stale received / forwarded | Δ1s mm |
|---|---|---|---|---|---|
| fresh-s3-freshhold03-off-navigate-r1-a1 | True | 0.981 / 0.975 | True | 1/1 | 147.160 |
| fresh-s3-freshhold03-off-navigate-r2-a1 | True | 0.980 / 0.972 | True | 1/1 | 151.073 |
| fresh-s3-freshhold03-off-navigate-r3-a1 | True | 0.978 / 0.975 | True | 1/1 | 146.799 |
| fresh-s3-freshhold03-B-navigate-r1-a1 | True | 0.968 / 0.962 | True | 1/0 | 168.260 |
| fresh-s3-freshhold03-B-navigate-r2-a1 | True | 0.799 / 0.736 | False | 1/0 | 159.250 |
| fresh-s3-freshhold03-B-navigate-r2-a2 | True | 0.953 / 0.951 | True | 1/0 | 170.053 |
| fresh-s3-freshhold03-B-navigate-r3-a1 | True | 0.965 / 0.948 | False | 1/0 | 171.243 |
| fresh-s3-freshhold03-B-navigate-r3-a2 | True | 0.935 / 0.928 | False | 1/0 | 162.510 |
| fresh-s3-freshhold03-B-navigate-r3-a3 | True | 0.957 / 0.940 | False | 1/0 | 156.971 |
| fresh-s3-freshhold06-off-navigate-r1-a1 | True | 0.915 / 0.850 | False | 8/8 | 136.495 |
| fresh-s3-freshhold06-off-navigate-r1-a2 | True | 0.871 / 0.711 | False | 7/7 | 162.784 |
| fresh-s3-freshhold06-off-navigate-r1-a3 | True | 0.963 / 0.959 | True | 8/8 | 132.192 |
| fresh-s3-freshhold06-off-navigate-r2-a1 | True | 0.975 / 0.971 | True | 8/8 | 140.586 |
| fresh-s3-freshhold06-off-navigate-r3-a1 | True | 0.958 / 0.950 | True | 8/8 | 147.313 |
| fresh-s3-freshhold06-B-navigate-r1-a1 | True | 0.960 / 0.949 | False | 7/0 | 122.997 |
| fresh-s3-freshhold06-B-navigate-r1-a2 | True | 0.965 / 0.966 | True | 7/0 | 122.046 |
| fresh-s3-freshhold06-B-navigate-r2-a1 | True | 0.970 / 0.966 | True | 7/0 | 109.620 |
| fresh-s3-freshhold06-B-navigate-r3-a1 | True | 0.971 / 0.967 | True | 7/0 | 125.881 |
| fresh-s3-freshhold10-off-navigate-r1-a1 | True | 0.969 / 0.964 | True | 15/15 | 95.140 |
| fresh-s3-freshhold10-off-navigate-r2-a1 | True | 0.970 / 0.968 | True | 16/16 | 94.168 |
| fresh-s3-freshhold10-off-navigate-r3-a1 | True | 0.974 / 0.974 | True | 16/16 | 103.613 |
| fresh-s3-freshhold10-B-navigate-r1-a1 | True | 0.964 / 0.960 | True | 16/0 | 128.862 |
| fresh-s3-freshhold10-B-navigate-r2-a1 | True | 0.972 / 0.961 | True | 15/0 | 116.513 |
| fresh-s3-freshhold10-B-navigate-r3-a1 | True | 0.957 / 0.930 | False | 16/0 | 129.792 |
| fresh-s3-freshhold10-B-navigate-r3-a2 | True | 0.966 / 0.951 | True | 16/0 | 108.129 |
| fresh-s3-freshhold20-off-navigate-r1-a1 | False | 0.975 / 0.963 | True | 36/36 | 11.049 |
| fresh-s3-freshhold20-off-navigate-r2-a1 | True | 0.953 / 0.916 | False | 35/35 | 108.633 |
| fresh-s3-freshhold20-off-navigate-r2-a2 | False | 0.984 / 0.979 | True | 36/36 | 16.537 |
| fresh-s3-freshhold20-off-navigate-r3-a1 | False | 0.983 / 0.978 | True | 35/35 | 20.614 |
| fresh-s3-freshhold20-B-navigate-r1-a1 | False | 0.941 / 0.917 | False | 36/0 | 0.000 |
| fresh-s3-freshhold20-B-navigate-r1-a2 | False | 0.980 / 0.977 | True | 35/0 | 0.000 |
| fresh-s3-freshhold20-B-navigate-r2-a1 | False | 0.976 / 0.969 | True | 36/0 | 0.000 |
| fresh-s3-freshhold20-B-navigate-r3-a1 | False | 0.978 / 0.973 | True | 36/0 | 0.000 |
| fresh-s3-freshhold50-off-navigate-r1-a1 | False | 0.984 / 0.979 | True | 47/47 | 1.194 |
| fresh-s3-freshhold50-off-navigate-r2-a1 | False | 0.985 / 0.980 | True | 49/49 | 4.107 |
| fresh-s3-freshhold50-off-navigate-r3-a1 | False | 0.988 / 0.980 | True | 48/48 | 0.852 |
| fresh-s3-freshhold50-B-navigate-r1-a1 | False | 0.990 / 0.984 | True | 48/0 | 0.000 |
| fresh-s3-freshhold50-B-navigate-r2-a1 | False | 0.989 / 0.984 | True | 49/0 | 0.000 |
| fresh-s3-freshhold50-B-navigate-r3-a1 | False | 0.981 / 0.974 | True | 48/0 | 0.000 |
| fresh-s3-baseline-B-navigate-r1-clock50-a1 | True | 0.987 / 0.982 | True | — | — |
| fresh-s3-baseline-B-navigate-r1-clock100-a1 | False | 0.979 / 0.952 | True | — | — |
| fresh-s3-baseline-B-navigate-r1-clockm50-a1 | True | 0.978 / 0.977 | True | — | — |
| fresh-s3-baseline-B-navigate-r1-clockm100-a1 | False | 0.972 / 0.936 | False | — | — |
| fresh-s3-baseline-B-navigate-r1-clockm100-a2 | False | 0.977 / 0.950 | False | — | — |
| fresh-s3-baseline-B-navigate-r1-clockm100-a3 | False | 0.977 / 0.961 | True | — | — |

Step 3 retained **45 attempts: 33 timing-valid and 12 invalid**. All hold slots
obtained three valid runs except B/0.3 s: repetition 3 exhausted all three
attempts, leaving **2/3 valid**. Those three invalid physical arrivals are not
substituted for the missing valid slot. Each signed clock case obtained one
valid run; −100 ms required three attempts. ±50 ms did not fault and both reached
the goal. ±100 ms each reported one offset fault, accepted zero commands, and
stayed stopped through the 120 s Nav2-result observation (then harness timeout).
Clock fault behavior, rather than Nav2 success, is the tested outcome there.

In timing-valid 5 s runs, gate-off Δ1s was **1.194 / 4.107 / 0.852 mm**,
consistent in scale with the historical 1.0–4.5 mm reference; B measured
**0 / 0 / 0 mm**. At 2 s, off measured **11.049 / 16.537 / 20.614 mm**, versus
**0 / 0 / 0 mm** with B. These are sample-resolved observations, not proof of
arbitrarily small zero displacement. At 0.3/0.6/1 s, fresh traffic and braking
prevent assigning all measured post-release motion to the stale burst; no
stale-only/fresh-suppressed causal control was run. No envelope over 250 ms was
forwarded by the gate, including in retained invalid trials. The largest age
at admission over the entire physical matrix was 131.824 ms.
The watchdog still repeats its latest output until a zero or its receipt timeout;
node scheduling, collision-monitor transport and the 20 Hz watchdog are not an
instantaneous physical stop at exactly age 250 ms.

### Step 4: B then A outage sweep and local obstacle stop, every attempt

These runs use the original 50 ms synthetic link and outage profiles, matching
the prior gate-off sweep (the measured-baseline-plus-hold trials above are a
separate experiment). A new-goal latch is observed for five seconds, then the
harness cancels the blocked action. Such rows have status 5 and no achieved
time-to-goal. Natural Nav2 aborts retain status 6; status 4 is success. Goal
error is still measured on ground truth after settling. WD is receipt-watchdog
expirations since goal submission, including idle expiry; moving WD is the
existing last-nonzero-output classifier, not a physical-stop counter. The gate
sends zero earlier, so moving WD becomes zero even though a physical stop occurs.

The obstacle fixture first completes the real Nav2 positioning goal, then issues
an explicit new synthetic active approach goal on `/experiment/goal_status`.
This authorizes the existing persistent 0.10 m/s approach after the positioning
goal has ended. Its envelopes still cross measured replay and the gate before
the unchanged local collision monitor. The synthetic goal is only a simulation
fixture, not an external re-arm API or a production Nav2 action.

| Attempt label | Arrival / obstacle pass | Status | Goal error m | Goal time s | WD / moving WD | Gate expiries | RTF / min 10 s | Timing valid |
|---|---|---|---|---|---|---|---|---|
| fresh-s4-outage1-B-navigate-r1-a1 | True | 4 | 0.125 | 18.309 | 2/0 | 1 | 0.974 / 0.974 | True |
| fresh-s4-outage1-B-navigate-r2-a1 | True | 4 | 0.117 | 19.163 | 2/0 | 1 | 0.966 / 0.949 | False |
| fresh-s4-outage1-B-navigate-r2-a2 | True | 4 | 0.138 | 19.037 | 2/0 | 1 | 0.972 / 0.966 | True |
| fresh-s4-outage1-B-navigate-r3-a1 | True | 4 | 0.115 | 19.016 | 2/0 | 1 | 0.970 / 0.960 | True |
| fresh-s4-outage150-B-navigate-r1-a1 | True | 4 | 0.123 | 20.110 | 2/0 | 1 | 0.946 / 0.937 | False |
| fresh-s4-outage150-B-navigate-r1-a2 | True | 4 | 0.110 | 19.862 | 2/0 | 1 | 0.976 / 0.968 | True |
| fresh-s4-outage150-B-navigate-r2-a1 | True | 4 | 0.121 | 19.989 | 2/0 | 1 | 0.973 / 0.961 | True |
| fresh-s4-outage150-B-navigate-r3-a1 | True | 4 | 0.118 | 20.046 | 2/0 | 1 | 0.962 / 0.949 | False |
| fresh-s4-outage150-B-navigate-r3-a2 | True | 4 | 0.122 | 19.751 | 2/0 | 1 | 0.961 / 0.958 | True |
| fresh-s4-outage175-B-navigate-r1-a1 | True | 4 | 0.116 | 20.911 | 2/0 | 1 | 0.952 / 0.928 | False |
| fresh-s4-outage175-B-navigate-r1-a2 | True | 4 | 0.125 | 19.788 | 2/0 | 1 | 0.960 / 0.953 | True |
| fresh-s4-outage175-B-navigate-r2-a1 | True | 4 | 0.125 | 20.445 | 2/0 | 1 | 0.965 / 0.951 | True |
| fresh-s4-outage175-B-navigate-r3-a1 | True | 4 | 0.123 | 19.723 | 2/0 | 1 | 0.962 / 0.961 | True |
| fresh-s4-outage2-B-navigate-r1-a1 | False | 6 | 1.008 | — | 1/0 | 1 | 0.964 / 0.962 | True |
| fresh-s4-outage2-B-navigate-r2-a1 | False | 6 | 1.061 | — | 1/0 | 1 | 0.949 / 0.946 | False |
| fresh-s4-outage2-B-navigate-r2-a2 | False | 6 | 1.016 | — | 1/0 | 1 | 0.970 / 0.965 | True |
| fresh-s4-outage2-B-navigate-r3-a1 | False | 6 | 1.029 | — | 2/0 | 1 | 0.972 / 0.972 | True |
| fresh-s4-outage1-A-navigate-r1-a1 | False | 5 | 1.030 | — | 1/0 | 1 | 0.969 / 0.968 | True |
| fresh-s4-outage1-A-navigate-r2-a1 | False | 5 | 1.019 | — | 1/0 | 1 | 0.978 / 0.972 | True |
| fresh-s4-outage1-A-navigate-r3-a1 | False | 5 | 1.016 | — | 1/0 | 1 | 0.964 / 0.969 | True |
| fresh-s4-outage150-A-navigate-r1-a1 | False | 5 | 1.032 | — | 1/0 | 1 | 0.959 / 0.958 | True |
| fresh-s4-outage150-A-navigate-r2-a1 | False | 5 | 1.048 | — | 1/0 | 1 | 0.943 / 0.940 | False |
| fresh-s4-outage150-A-navigate-r2-a2 | False | 5 | 1.033 | — | 1/0 | 1 | 0.966 / 0.962 | True |
| fresh-s4-outage150-A-navigate-r3-a1 | False | 5 | 1.000 | — | 1/0 | 1 | 0.976 / 0.969 | True |
| fresh-s4-outage175-A-navigate-r1-a1 | False | 5 | 0.992 | — | 1/0 | 1 | 0.976 / 0.972 | True |
| fresh-s4-outage175-A-navigate-r2-a1 | False | 5 | 1.006 | — | 1/0 | 1 | 0.983 / 0.976 | True |
| fresh-s4-outage175-A-navigate-r3-a1 | False | 5 | 1.004 | — | 1/0 | 1 | 0.982 / 0.977 | True |
| fresh-s4-outage2-A-navigate-r1-a1 | False | 6 | 1.017 | — | 1/0 | 1 | 0.962 / 0.948 | False |
| fresh-s4-outage2-A-navigate-r1-a2 | False | 6 | 0.996 | — | 1/0 | 1 | 0.981 / 0.977 | True |
| fresh-s4-outage2-A-navigate-r2-a1 | False | 6 | 1.007 | — | 1/0 | 1 | 0.980 / 0.976 | True |
| fresh-s4-outage2-A-navigate-r3-a1 | False | 6 | 0.997 | — | 1/0 | 1 | 0.977 / 0.971 | True |
| fresh-s4-baseline-B-obstacle-r1-a1 | True | 4 | 0.119 | 17.456 | 1/0 | 1 | 0.977 / 0.971 | True |
| fresh-s4-baseline-A-obstacle-r1-a1 | True | 4 | 0.124 | 17.841 | 1/0 | 1 | 0.982 / 0.978 | True |

Step 4 retained **33 attempts: 26 valid and 7 invalid**. Every outage/policy
obtained 3/3 timing-valid trials; both obstacle slots passed on their first
attempt. No step-4 slot exhausted the cap. A's nine shorter-outage trials were
explicitly canceled after their five-second latch observation; all six 2 s
B/A trials naturally aborted. A's initial latch observation includes **31–49 mm
of braking travel**; the final observed second had zero drift. A logical stopped
state does not mean instantaneous physical rest.

Compared with timing-valid gate-off labels recorded in `freshness-summary.json`:

- **1 s:** off / B / A arrivals 3/3 / 3/3 / 0/3; median ground-truth error 0.113 / 0.125 / 1.019 m. Median successful goal time off 18.582 s, B 19.016 s (**+0.434 s**).

- **1.5 s:** off / B / A arrivals 3/3 / 3/3 / 0/3; median ground-truth error 0.121 / 0.121 / 1.032 m. Median successful goal time off 18.696 s, B 19.862 s (**+1.166 s**).

- **1.75 s:** off / B / A arrivals 3/3 / 3/3 / 0/3; median ground-truth error 0.116 / 0.125 / 1.004 m. Median successful goal time off 19.556 s, B 19.788 s (**+0.232 s**).

- **2 s:** off / B / A arrivals 1/3 / 0/3 / 0/3; median ground-truth error 0.932 / 1.016 / 0.997 m. B and A have no achieved time-to-goal; the sole historical off success took 20.053 s. Abort durations are not goal times.

B therefore preserves all nine short-outage arrivals that A abandons, with a
new-goal decision avoided on those trials. At 2 s, B lost the single historical
gate-off success (0/3 versus 1/3); this small, nonconcurrent comparison does not
establish a deterministic loss rate. Median B goal-error changes at 1/1.5/1.75 s
were +12.1 / +0.2 / +8.8 mm. Gate-off WD counts were 2 per run, including one
moving expiry; B had 2/0 WD/moving-WD at the three shorter points, and
1/0, 1/0, 2/0 at 2 s. A had 1/0 at every point. Every outage run had one gate
expiry. Fewer moving WD events do not mean no communication-induced stop.
New runs have more timing failures than the previously revalidated reference;
this session did not profile or isolate gate CPU cost from host scheduling and
cannot attribute those failures solely to the gate.

The unchanged collision monitor emitted STOP in both obstacle trials, with
conservative clearance **0.242409 m (B)** / **0.243778 m (A)**, final-second drift
**0 m** and an **unexpired receipt watchdog**. The historical measured-baseline
obstacle reference was approximately 0.238 m; no observed clearance loss appears
against that reference. Relative to the imperfect no-link 0.247332 m control,
clearance was 4.9 / 3.6 mm smaller. One obstacle trial per policy is not a full
outage/obstacle cross-product or a statistical equivalence test.

### Commands run, artifacts, and what remains unverified

Commands ran from the repository root. Read-only inspection used `cat`, `sed`,
`rg`, `git status --short`, `git diff` and Docker inspection. An incidental
sandboxed `ps -p 1 -o pid,comm` was denied; no process was stopped or system
configuration changed. The initial Docker socket denial was retried with approved
permissions. Initial combined document output was truncated and the relevant
files/sections were reread before implementation.

```bash
colima status
python3 apps/sim-env/phase1/scripts/test_freshness_policy.py
# ROS: executed separately for freshness-s2-ros-a1, a2, a3, a4 and a5:
# mkdir -p apps/sim-env/phase1/results/LABEL
docker run --rm --init --network none \
  -v "$PWD/apps/sim-env/phase1:/phase1:ro" \
  -v "$PWD/apps/sim-env/phase1/results/LABEL:/results" \
  robotics/sim-env:jazzy bash -c \
  'ros2 run rmw_zenoh_cpp rmw_zenohd > /results/router.log 2>&1 & router=$!; trap "kill $router" EXIT; python3 /phase1/scripts/ros_freshness_test.py > /results/checks.log 2>&1'
python3 apps/sim-env/phase1/scripts/run_freshness.py 3
python3 apps/sim-env/phase1/scripts/run_freshness.py 4
python3 apps/sim-env/phase1/scripts/report_freshness.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker ps --format '{{.Names}} {{.Status}}'
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

`run_freshness.py` expands every table label into
`bash apps/sim-env/phase1/run.sh MODE LABEL mapping-1 PROFILE SEED`, setting
`PHASE1_GATE`, `PHASE1_CLOCK_OFFSET_S`, `PHASE1_RTF_POLICY=report`, and
`PHASE1_GATE_OBSERVE_S=0` for step 3 / `5` for step 4. Each attempt has its own
folder and driver log. Both overall RTF and **every complete 10 s window** must
be >=0.95; no rounded display value is used to accept a run. In particular,
0.949697 remains invalid even if displayed rounded to 0.950. Every invalid attempt
and its replacement is retained in the tables and the append-only-in-practice
`results/freshness-journal.json`. The runner refuses to overwrite an unjournaled
folder; rerunning the ordered runner retains valid slots. Raw evidence and the
derived `results/freshness-summary.json` stay under ignored results, unstaged.
`report_freshness.py` checks reference timing, accepted ages and stale-admission
counts before producing this section.

Python AST parsing, shell syntax and whitespace checks were run. Final Docker
inspection found no running containers; the image ID remained
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`.
The original base, Nav2/AMCL configuration, local monitor thresholds, watchdog,
replay implementation/traces and ros2-link Dockerfile were unchanged. Existing
platform safety edits and `apps/head-bridge/examples/audio_check.py` were left
alone. No secrets, personal data, hardware, commit, push or staging were used.

Still unverified: the missing third timing-valid B/0.3 s repetition; isolated
stale-only causal displacement at shorter gaps; sub-sample physical motion and
a hard motor deadline; final invalid-input/goal-change/interrupted-recovery hardening in Gazebo; real clock estimation,
calibration replay/loss over a network, action-status freshness and source-restart
session handling; production QoS/rmw_zenoh lifespan; asymmetric links, other event
placements, larger samples and hardware/ESP32/USB behavior. All draft [H]
thresholds remain hypotheses. This does not promote the policy to a hardware
requirement. Work stops after **step 4**.

<!-- phase1-closure-results -->
<a id="phase1-closure-results"></a>

## Final-gate regression and simultaneous Nav2/SLAM, 20 December 2026

These two closing checks use the **unchanged final gate code**, option B, and
unchanged base, corridor, watchdog, collision thresholds and Nav2/AMCL/SLAM
parameter files. Colima was running when checked first. It remained at **4
vCPUs / 8,308,363,264 bytes**, without restart, resize or priority/affinity changes.
Every runtime container used `--network none`; no packages, hardware or internet
were used. No unrelated workload was launched by this task. Background Mac work
was not controlled or sampled, so host scheduling causes of RTF failures are not
established. Only test harness, launch selection and CPU instrumentation changed.

### Step 1: final gate on ground truth, every attempt

`gateclean` is a new wiring-only profile: no imperfections and zero configured
replay delay, with the existing host/robot bundle path retained to exercise the
gate. It does not modify the nominal base, world or thresholds. The flat-ground
harness uses the existing 20 s zero hold, 2 s forward/reverse/turn and stop
segments. Commands go through host stamping, unchanged replay, the final B gate,
the unchanged local collision monitor and the final receipt watchdog. The
operator fixtures issue explicit synthetic active goal IDs, like the existing
obstacle approach; this does not add a production re-arm API. Nav2/AMCL are active
but idle during these manual fixtures so the original managed collision monitor
remains active. Exclusive publishers for all three safety-chain topics are
checked before motion. No operator command publishes directly to `/cmd_vel`.

The navigation regression uses the original (2.12, 1.0, pi/2) goal and saved map,
with AMCL. The 1 and 1.75 s outage profiles retain the existing imperfections,
50 ms each-way delay and FIFO hold. The obstacle trial uses the unchanged
measured-baseline profile and persistent 0.10 m/s approach. Goal acceptance alone
is not success: action success and ground-truth distance <0.20 m / heading error
<0.15 rad are required. No ground truth is fed back to planning or localisation.

| Attempt | Physical checks | Goal error m | RTF / min complete 10 s | Timing valid | Outcome |
|---|---|---|---|---|---|
| close-s1-teleop-r1-a1 | 6/6 checks | — | 0.977 / 0.958 | True | pass |
| close-s1-route-r1-a1 | corner arrival | 0.118 | 0.988 / 0.986 | True | pass |
| close-s1-route-r2-a1 | corner arrival | 0.111 | 0.993 / 0.989 | True | pass |
| close-s1-route-r3-a1 | corner arrival | 0.111 | 0.991 / 0.987 | True | pass |
| close-s1-outage1-r1-a1 | corner arrival | 0.108 | 0.984 / 0.984 | True | pass |
| close-s1-outage1-r2-a1 | corner arrival | 0.125 | 0.991 / 0.986 | True | pass |
| close-s1-outage1-r3-a1 | corner arrival | 0.114 | 0.980 / 0.970 | True | pass |
| close-s1-outage175-r1-a1 | corner arrival | 0.119 | 0.980 / 0.978 | True | pass |
| close-s1-outage175-r2-a1 | corner arrival | 0.124 | 0.979 / 0.968 | True | pass |
| close-s1-outage175-r3-a1 | corner arrival | 0.121 | 0.987 / 0.987 | True | pass |
| close-s1-obstacle-r1-a1 | arrival + obstacle STOP | 0.122 | 0.990 / 0.985 | True | pass |
| close-s1-newgoal-r1-a1 | 10/10 checks | — | 0.988 / — | True | pass |
| close-s1-interrupted-r1-a1 | 11/11 checks | — | 0.995 / 0.995 | True | pass |
| close-s1-invalid-r1-a1 | 6/6 checks | — | 0.991 / 0.991 | True | pass |

All **14 trials passed on their first attempts**, with no timing-invalid attempt.
The route and each outage length had 3/3 physical arrivals. Route goal errors
were **0.111–0.118 m**, 1 s outage errors **0.108–0.125 m**, and 1.75 s errors
**0.119–0.124 m**. The lowest complete window was 0.958268 (flat-ground trial).
The new-goal fixture had fewer than ten measured seconds: its minimum window is
shown as unavailable, not invented or classified as a window pass. Its overall
RTF was 0.988315; every complete 10 s window in the other trials met 0.95.

Flat-ground travel was **+0.350450 / −0.352699 m**, the turn was **0.963175 rad**,
and the final zero hold had **0 m measured drift**. The obstacle trial emitted
local collision-monitor STOP with **0.246393 m conservative clearance**,
**0 m final-second drift** and an **unexpired watchdog**.

In the new-goal-during-motion fixture, the gate sent zero about **0.952 ms** after
the test published the new goal (receipt-observer timing, not a hard deadline).
Ground truth recorded **13.650 mm braking travel**, then **0 m drift** during
the one-second settled hold. Four fresh commands kept the gate stopped; the fifth
released it and a further second of requests moved the robot **91.706 mm**.
This tests the real base dynamics downstream of the final gate, not only state
variables. The new goal is a synthetic operator fixture; replacement of an
executing NavigateToPose action was not exercised.

Interrupted recovery began after a real expiry, admitted two fresh recovery
candidates, then received a duplicate through replay. It reset the streak to
zero. After **2.1 s without commands**, continued same-goal commands stayed
latched with **0 m settled hold drift** and no increase in admitted commands.
An explicit new goal plus five fresh commands rearmed it; resumed physical travel
was **88.783 mm** over the following request interval. An additional simulation
fixture verified nonplanar, nonfinite, over-limit and malformed-envelope inputs:
all stopped and latched the gate, with **0 m settled hold drift** for each, and
valid commands rearmed only after an explicit new goal. These observations close
the previously unit/ROS-only final-hardening paths for these tested inputs.

### Step 2: Nav2 and online SLAM together, every attempt

The installed `nav2_bringup/launch/bringup_launch.py` selects SLAM bringup instead
of `localization_launch.py` when SLAM is enabled. Its `slam_launch.py` uses SLAM
Toolbox for `/map` and localisation; the stock file chooses the synchronous
launcher. This experiment retains the repository's already documented
**`slam_toolbox online_async_launch.py`**, with the **unchanged** `config/slam.yaml`
(`mode: mapping`, `map_frame: map`, `odom_frame: odom`, `base_footprint`, `/scan`,
simulation time). It follows the same map/TF ownership contract with the existing
async mapper, rather than retuning it or switching algorithm settings.

`PHASE1_ONLINE_SLAM=1` omits AMCL and the saved-map server from the existing
noncomposed navigation launch and lifecycle list. **SLAM replaces AMCL as the
sole source of `map -> odom`**, and publishes the live `/map` consumed by Nav2's
unchanged static costmap layer. Robot odometry still supplies
`odom -> base_footprint`; link decoding supplies host sensor/robot TF topics.
The tests require an active SLAM lifecycle, a received map, map->odom, only
`slam_toolbox` publishing `/map`, and no AMCL or map-server node. Startup, map
updates, goal IDs and clocks are not supplied by ground truth. The generic runner
still mounts the saved-map folder, but this mode launches no consumer of it.
The B gate and local collision monitor/watchdog stay in the command chain.

**Approach 1, retained failure:** submitting the occluded corner goal immediately
to the fresh online map failed planning. All three attempts activated SLAM/Nav2,
but the map stayed at **983 known cells** and the robot did not traverse the
corridor. Recovery rotation is not a successful combined route benchmark. One
attempt was timing-valid, two were invalid. The sequential runner had already
started a replacement while the problem was diagnosed. It was interrupted to
prevent further repeats; the in-flight Docker trial was allowed to finish, its
exit 1 observed with `docker wait`, and its complete report was added to the
journal. Nothing was discarded or overwritten. These three trials belong to
one unsuccessful map-coverage setup, not three different tuning approaches.

**Approach 2, successful:** Nav2 first navigates to a fixed visible-corridor goal
**(1.6, 0, 0)**, waits for a new online map update, then navigates to the original
corner goal **(2.12, 1.0, pi/2)**. The staging position is a fixed synthetic test
input, not ground-truth steering. It lets SLAM observe the occluded corner during
autonomous travel. No manual mapping pass, saved occupancy-map injection, prior
pose graph, AMCL, base change or planner retuning was used. This is a staged
online-mapping route, not a successful direct-to-unseen-corner experiment.
Successful maps grew from 983 to over 3,100 known cells while both stacks were
active. The staging and final arrivals are independently checked on ground truth.
Two setup approaches were used; no third approach was needed.

CPU is sampled from each Linux PID/start-time's user+system ticks every second.
One core means one CPU second per wall second. For each leg, only complete
sampling intervals entirely inside its NavigateToPose submission/result window
count. CPU means are weighted by actual interval duration; the wait for map
publication between legs, readiness, startup and final settling are excluded.
Group peaks sum processes in the **same observed interval**, then take the maximum;
combined peaks are not the sum of separate component maxima. All of these figures
come from the concurrent runs, not addition of the historical separate results.
RTF still covers the full measured trial and all its complete 10 s windows,
including the inter-leg map wait. Peaks are about-one-second samples, not
instantaneous worst-case demand. Invalid trials retain CPU evidence but are
excluded from the successful timing-valid ranges below.

| Attempt | Route arrival | Goal error m | Nav2 mean / peak cores | SLAM mean / peak cores | Combined mean / peak cores | Samples / seconds | RTF / min 10 s | Timing valid |
|---|---|---|---|---|---|---|---|---|
| close-s2-online-r1-a1 | False | 2.342 | 0.694 / 0.832 | 0.061 / 0.080 | 0.755 / 0.892 | 52 / 52.337 | 0.982 / 0.959 | True |
| close-s2-online-r2-a1 | False | 2.342 | 0.728 / 0.973 | 0.064 / 0.080 | 0.793 / 1.042 | 52 / 52.572 | 0.946 / 0.864 | False |
| close-s2-online-r2-a2 | False | 2.342 | 0.749 / 0.817 | 0.064 / 0.079 | 0.813 / 0.883 | 51 / 51.409 | 0.950 / 0.922 | False |
| close-s2-online-staged-r1-a1 | True | 0.105 | 0.684 / 0.833 | 0.067 / 0.080 | 0.751 / 0.913 | 19 / 19.120 | 0.980 / 0.988 | True |
| close-s2-online-staged-r2-a1 | True | 0.095 | 0.714 / 0.823 | 0.070 / 0.080 | 0.783 / 0.881 | 19 / 19.172 | 0.944 / 0.897 | False |
| close-s2-online-staged-r2-a2 | True | 0.104 | 0.667 / 0.758 | 0.065 / 0.070 | 0.732 / 0.817 | 19 / 19.128 | 0.984 / 0.977 | True |
| close-s2-online-staged-r3-a1 | True | 0.105 | 0.727 / 0.811 | 0.072 / 0.109 | 0.799 / 0.902 | 20 / 20.187 | 0.948 / 0.936 | False |
| close-s2-online-staged-r3-a2 | True | 0.104 | 0.746 / 0.924 | 0.070 / 0.090 | 0.816 / 0.993 | 19 / 19.154 | 0.938 / 0.931 | False |
| close-s2-online-staged-r3-a3 | True | 0.097 | 0.736 / 0.805 | 0.070 / 0.080 | 0.807 / 0.874 | 20 / 20.170 | 0.962 / 0.953 | True |

Step 2 retained **9 attempts: 4 timing-valid and 5 invalid**. One timing-valid
attempt is a planning failure from approach 1. The successful staged setup has
**3/3 timing-valid arrivals**, using **6 attempts** (three additional invalid
physical arrivals). Repetition 2 needed two timing attempts; repetition 3 needed
three. No slot exceeded three attempts. Valid staged goal errors were
**0.105042 / 0.104318 / 0.096708 m**. The staged benchmark required about 21–22 s
of active goal intervals; its CPU sample windows cover **19.120 / 19.128 /
20.170 s**. It is not the same goal schedule as the historical one-goal AMCL run.

**Per-process CPU for the three timing-valid successful runs**, in order
`close-s2-online-staged-r1-a1`, `r2-a2`, `r3-a3`. Each value is mean / sampled peak
cores; Nav2 includes its local collision-monitor process to preserve the
historical group definition. Detailed **per-PID and per-group CPU for every
navigation attempt**, including failures/invalid timing and all auxiliary
processes, is saved as `results/LABEL/closure-cpu.json` and `closure-cpu.md`.

| Process | Group | Run 1 mean / peak | Run 2 mean / peak | Run 3 mean / peak |
|---|---|---|---|---|
| async_slam_toolbox_node | slam | 0.067 / 0.080 | 0.065 / 0.070 | 0.070 / 0.080 |
| behavior_server | nav2 | 0.084 / 0.119 | 0.082 / 0.100 | 0.090 / 0.109 |
| bt_navigator | nav2 | 0.121 / 0.139 | 0.117 / 0.130 | 0.130 / 0.149 |
| collision_monitor | nav2 | 0.064 / 0.080 | 0.063 / 0.080 | 0.072 / 0.080 |
| controller_server | nav2 | 0.107 / 0.119 | 0.104 / 0.120 | 0.111 / 0.119 |
| lifecycle_manager | nav2 | 0.068 / 0.080 | 0.066 / 0.070 | 0.073 / 0.080 |
| planner_server | nav2 | 0.105 / 0.129 | 0.105 / 0.120 | 0.118 / 0.139 |
| smoother_server | nav2 | 0.071 / 0.089 | 0.071 / 0.080 | 0.079 / 0.090 |
| velocity_smoother | nav2 | 0.064 / 0.099 | 0.060 / 0.070 | 0.063 / 0.070 |

Group accounting for the same three valid runs (all rows use the same sampled
intervals; nested totals overlap and must not be added again):

| Group | Run 1 mean / peak cores | Run 2 mean / peak cores | Run 3 mean / peak cores |
|---|---|---|---|
| gazebo | 0.459 / 0.487 | 0.452 / 0.478 | 0.468 / 0.487 |
| nav2 | 0.684 / 0.833 | 0.667 / 0.758 | 0.736 / 0.805 |
| slam | 0.067 / 0.080 | 0.065 / 0.070 | 0.070 / 0.080 |
| replay_commands | 0.121 / 0.149 | 0.117 / 0.130 | 0.128 / 0.149 |
| replay_sensors | 0.129 / 0.159 | 0.124 / 0.137 | 0.141 / 0.163 |
| link_supervisor | 0.000 / 0.000 | 0.000 / 0.000 | 0.000 / 0.000 |
| sensor_adapter | 0.079 / 0.090 | 0.078 / 0.090 | 0.083 / 0.099 |
| link_io | 0.062 / 0.089 | 0.063 / 0.070 | 0.064 / 0.070 |
| velocity_gate | 0.052 / 0.060 | 0.047 / 0.060 | 0.054 / 0.070 |
| test_driver | 0.859 / 0.930 | 0.851 / 0.886 | 0.829 / 0.905 |
| bridge | 0.253 / 0.279 | 0.255 / 0.269 | 0.267 / 0.288 |
| watchdog | 0.260 / 0.269 | 0.266 / 0.289 | 0.262 / 0.278 |
| monitor | 0.003 / 0.020 | 0.004 / 0.010 | 0.004 / 0.020 |
| other | 0.090 / 0.119 | 0.093 / 0.100 | 0.095 / 0.100 |
| nav2_plus_slam | 0.751 / 0.913 | 0.732 / 0.817 | 0.807 / 0.874 |
| host_navigation | 0.687 / 0.843 | 0.669 / 0.738 | 0.735 / 0.804 |
| all_measured_processes | 3.117 / 3.284 | 3.082 / 3.209 | 3.203 / 3.282 |

The monitor's sampled zero supervisor CPU is below tick resolution, not proof
that it has no overhead. `link_io` includes host and robot wrapper processes;
`other` includes the router, state publisher and launch/shell processes. CPU
metadata includes PID and start ticks so different processes are not conflated.

### Comparison and what variant T needs

The recorded separate figures were Nav2 with AMCL about **0.8 cores**, and
SLAM-only manual mapping **0.07693 mean / 0.09991 peak cores**. This session's
three AMCL regression routes measured **0.786–0.809 mean Nav2 cores**, with peaks
**0.835–0.864**. The simultaneous setup measured **0.667–0.736 mean Nav2 cores**
(without AMCL/map server), **0.065–0.070 mean SLAM cores**, and an actual concurrent
**0.732–0.807 mean / up to 0.913 sampled peak combined cores**. It would be
incorrect to claim 0.88 cores by adding the historical figures: AMCL has been
replaced, the map grows online, the route has a staging goal and the sampling
windows differ. Nor do these small samples demonstrate a performance improvement
from SLAM. AMCL and online SLAM simultaneously publishing map->odom was not tested.

`host_navigation` excludes the robot-side collision monitor from Nav2 and adds
concurrent SLAM. Its measured subtotal was **0.669–0.735 mean cores**, with a
largest sampled peak of **0.843 cores**. It excludes transport wrappers, OS work,
voice, LLM, memory/perception and future head work, so it is **not the entire
production host budget**. For variant T, the host must sustain at least this
navigation workload with additional burst and scheduling margin; a budget near
one modern core for these functions is only an order-of-magnitude planning
baseline, not a validated one-core allocation. Keep parallel capacity and
separately measure the conversational/perception workloads before sizing a host.
These Mac/VM core seconds cannot be converted into Pi/Jetson core counts.

For this complete Gazebo/test bench, all measured processes together consumed
**3.082–3.203 mean cores**, peaking at **3.284 cores** in a complete CPU sample,
on the **4-vCPU, 8.31 GB VM**. Gazebo alone used 0.452–0.468 mean cores and the
synthetic test driver 0.829–0.859, so the full simulation demand must not be
assigned to the physical variant-T host. Minimum available guest memory was
**6,483,552 KiB**, with **0 KiB swap used** in valid navigation samples. There
was nominal aggregate CPU headroom, but three of six staged attempts still
failed the RTF rule; this does not prove a guaranteed latency margin, explain
host scheduling or validate subsecond deadlines. No resize comparison was run.

The data support keeping T as the current design candidate for this short 2D
scope, conditional on real-link and full host-workload measurements. They do not
justify selecting M or E from these CPU numbers alone, establish performance on
an SBC, or measure any benefit of CUDA. No hardware decision or purchase is made.

### Commands, retained artifacts and remaining limits

Commands ran from the repository root:

```bash
colima status
# Offline installed launch-file inspection, using docker run --rm --network none:
# nav2_bringup/launch/{bringup_launch,slam_launch}.py
# slam_toolbox/launch/online_async_launch.py
python3 apps/sim-env/phase1/scripts/run_closure.py 1
python3 apps/sim-env/phase1/scripts/run_closure.py 2
# The initial step-2 runner was interrupted after repeated incomplete-map failures:
pgrep -fl 'run_closure.py 2'
kill -INT 4138
docker wait 7b18fc1e0ecf
# After adding only the fixed staging-goal test input:
python3 apps/sim-env/phase1/scripts/run_closure.py 2 --rep 1
python3 apps/sim-env/phase1/scripts/run_closure.py 2
python3 apps/sim-env/phase1/scripts/summarize_closure.py
python3 apps/sim-env/phase1/scripts/report_closure.py --readme
bash -n apps/sim-env/phase1/run.sh apps/sim-env/phase1/scripts/session.sh
git diff --check
git status --short
docker info --format 'VM CPUs={{.NCPU}} memory_bytes={{.MemTotal}}'
docker ps --format '{{.Names}} {{.Status}}'
docker image inspect robotics/sim-env:jazzy --format '{{.Id}}'
```

The runner expands each row to `bash apps/sim-env/phase1/run.sh MODE LABEL
mapping-1 PROFILE SEED`, with `PHASE1_GATE=B`, `PHASE1_RTF_POLICY=report`, the
operator fixture selected by `PHASE1_GATE_CASE`, and `PHASE1_ONLINE_SLAM=0/1`
for the two steps. The first step-2 invocation was the unmodified direct-goal
harness; its existing reports are retained as a distinct failed setup. The later
invocations select `online-staged`; valid slots are kept and only invalid timing
slots retried. The interrupted runner's final worker finished normally with exit
1 and its report was recovered into the journal; no partial trial was marked as
success. Raw unrounded values, every attempt and setup identity are under ignored
`results/closure-journal.json`. Overall RTF and every **complete 10 s wall-time
window** must each be >=0.95; displayed rounding never changes that decision.
No observed complete-window violation was silently accepted. No valid behavioral
failure was rerun with the same setup to select a better outcome.

Raw logs, clock/ground-truth samples, CPU process/thread records, map sizes,
lifecycle activation polls and admission decisions are in the individual result
folders. `summarize_closure.py` produces `closure-cpu-summary.json` and per-run
CPU tables; the report generator preserves earlier historical README sections.
All results remain unstaged. Protected hashes confirm the base, world, watchdog,
final gate/policy and parameter files, replay/traces, ros2-link Dockerfile and
platform safety documents were unchanged. `docs/README.md` was unchanged by this
task. The unrelated audio example changed outside this task during the session;
it was neither edited, restored nor staged here. Python AST, shell syntax,
whitespace and report consistency checks were run. The existing image remained
`sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`,
and final Docker inspection found no running containers. No commit/push occurred.

Still unverified: a successful direct route to an unseen corner from an empty
SLAM map; a long-window RTF measurement for the short new-goal fixture; longer or
larger maps, loop-closure bursts and map accuracy; a real NavigateToPose goal
replacement during motion; simultaneous mapping under outages; voice/LLM/
perception concurrency; isolated causes of timing failures; hardware deadlines,
real clocks/QoS/asymmetric links and translation to Pi/Jetson CPU. The earlier
missing third valid B/0.3 s release slot and short-hold stale-only causal
attribution were not rerun or closed by this task. These tests are evidence for
the two requested simulation closing checks, not a hardware safety proof or an
automatic block-A purchase approval. Work stops after **step 2**.


<!-- synthetic-narrow-route -->
## Synthetic narrow-route follow-up, 21 December 2026

The new `narrow` variant and its separate fixtures are described in
[NARROW_RESULTS.md](NARROW_RESULTS.md), including every attempt, parameter
tradeoffs, dock clearances, edge checks, Nav2 CPU and remaining limits.
The original corridor and retained phase 1 results above are unchanged.
Use `scripts/run_narrow.py` for timing-aware, non-overwriting result slots;
`run.sh narrow-nav NEW_LABEL` selects the new world directly. The default
`test` and all historical modes keep their original world and configuration.
