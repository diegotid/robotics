# Phase 1, first part

Differential-base URDF, a synthetic corridor leading to a play corner, and a
directional `ros_gz_bridge` with a scripted teleoperation check. Runs offline in
the existing `robotics/sim-env:jazzy` image. No image changes or package downloads
were needed. The original `test`, `yaw` and `route` modes do not start Nav2,
SLAM or a watchdog. The 19 December follow-up below adds separate watchdog,
mapping and navigation modes. Link replay remains outside the completed work.

## Model assumptions

[`custom-base.md`](../../../docs/platform/custom-base.md) specifies target ranges,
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
renders and animates in a preview; it was not opened in Safari.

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

Raw per-run reports, original trace/command samples, CPU samples, replay logs, receipt ages and launch snapshots are under ignored `results/<label>/`. Derived detailed tables are [results/matrix-summary.md](results/matrix-summary.md) and [results/matrix-summary.json](results/matrix-summary.json); `scripts/summarize_matrix.py` regenerates them. No results were staged.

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

Raw data stay under ignored `results/<label>/`: Mac top samples, host metadata, guest CPU/thread/pressure samples, ground truth, replay and navigation logs. [results/timing-revalidation-journal.json](results/timing-revalidation-journal.json) records every slot/attempt and retention decision. Each new folder has `load-summary.json`. Impossible Mac per-process top counter values above 800% on this 8-CPU host are explicitly excluded in those summaries and retained in raw logs; they are not used as evidence of actual CPU consumption. Aggregate idle measurements remain separately reported.

No new timing-invalid attempt occurred and no repetition reached its three-attempt cap. Original invalid trials remain above and in the preceding matrix. Python syntax, shell syntax, diff whitespace and result-consistency checks were run. The existing image ID remained `sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`; no simulation containers remained afterwards. No packages, hardware, commit, push or staging were used. Unrelated existing files were left untouched.

Remaining unverified: the historical cause of RTF drops; a controlled VM-resize benefit; CPU frequency/thermal throttling at finer resolution; active SLAM CPU under link impairment (SLAM remained inactive); longer/full-trace and asymmetric-link behavior; finer outage points and phase alignment; production rejection of stale queued commands and stop-without-automatic-resume. Current real-time revalidation replaces the old timing limitation for the selected cases, not those broader limits.

Work stops after step 3.
