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
