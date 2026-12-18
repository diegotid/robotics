# Phase 1, first part

Differential-base URDF, a synthetic corridor leading to a play corner, and a
directional `ros_gz_bridge` with a scripted teleoperation check. Runs offline in
the existing `robotics/sim-env:jazzy` image. No image changes or package downloads
were needed. No Nav2, SLAM, link replay or watchdog is started here.

The spike README was absent in the worktree when this work began (staged for
deletion). It was read with `git show HEAD:apps/sim-env/README.md`; those existing
deletions and all unrelated changes were left alone. New files are isolated here.

## Model assumptions

[`custom-base.md`](../../../docs/platform/custom-base.md) specifies target ranges,
not measured component masses or exact geometry. This model chooses:

| Item | Simulation value |
| --- | --- |
| Body | 250 mm diameter, 120 mm high, 3.6 kg including battery/compute |
| Drive wheels | 100 mm diameter, 20 mm wide, 150 g each |
| Wheel separation | 270 mm; overall width including tires 290 mm |
| Passive supports | Two fixed, low-friction 20 mm radius spheres, 50 g each |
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

## Commands run

From the repository root, after checking Colima and starting it with approval:

```sh
bash apps/sim-env/phase1/run.sh model
bash apps/sim-env/phase1/run.sh world
bash apps/sim-env/phase1/run.sh test
```

`model` runs Xacro, `check_urdf`, Gazebo SDF conversion, and checks total mass,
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
`results/` mount. Background processes are cleaned up on exit.

Shell syntax (`bash -n`) and Python AST parsing were also run. Generated URDF,
SDF, logs and JSON measurements are under ignored `results/`; these are local
run artifacts, not prerequisites for running again.

Verified on 18 December 2026 in the existing arm64 image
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
disagreement after stopping, so even the flat-ground model has contact/slip
error. This session does not establish exact real time under every workload
or repeated-run reliability.

## Route investigation: stopped at the time box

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
this investigation. Successful corridor-to-corner travel is **not established**.
Threshold mechanics, caster/contact fidelity and wheel slip need later work;
wheel odometry alone must not be used as evidence of physical route completion.

Explicit zero commands are used to stop. Command-loss stopping, proximity
stopping, delayed links, Nav2 and SLAM are outside this first part and unverified.
The drive plugin is not a watchdog. No GUI or manual visual inspection was run.
Gazebo warns that `gz_frame_id` is an extension; the measured ROS scan frame was
`lidar_link`. The state publisher also warns about its legacy URDF file argument.
