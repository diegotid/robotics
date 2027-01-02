# sim-env

> **Evidence — 24 Dec 2026.** Environment spike and original-base simulation. Reproducible baseline, not validation of Turtle Duo. See [the Turtle Duo roadmap](../../docs/platform/turtle-duo-roadmap.md) and [contracts](../../docs/software/turtle-duo-ros2-contracts.md); old option B is not current.

## TL;DR

Gazebo and ROS 2 ran on an ARM Mac without a graphical interface, including simulated laser ranging. This demonstrated simulation feasibility, not the operation of a physical Turtle Duo.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../docs/platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Environment spike for phase 1 ([`phases.md`](../../docs/platform/historical/phases.md)): does a ROS 2 Jazzy simulation stack run in an arm64 container on the Mac? It does **not** contain the URDF, the phase 1 world or any Nav2 configuration; those come after this spike. Everything under `worlds/` and `mujoco/` is a throwaway test asset with a known geometry (a wall 3.0 m ahead, a wall 2.0 m to the left) so a simulated lidar can be checked against ground truth.

**Status:** built and run on an M1 Pro MacBook under Colima (17 to 18 December 2026). Results are in the table below; each one comes from the command in its row. One machine, one run per item (the real-time factor has three 20 s samples).

**Recommendation: Gazebo (gz-sim 8.15.0, Harmonic) headless in the arm64 container.** The simulated lidar works without a GPU, runs at about 0.94 real time with the lidar and a camera running, and has about 10x headroom. MuJoCo was not needed and was not run. What is still unverified is listed at the end.

| Folder / file | What |
| --- | --- |
| `Dockerfile` | `FROM robotics/ros2-mac:jazzy` plus Gazebo Harmonic, `ros_gz`, Nav2, SLAM Toolbox, `robot_localization`, software-GL packages and Xvfb; optional MuJoCo in `/opt/venv` |
| `build.sh`, `run.sh` | Build (builds the base with `../ros2-link/docker/build.sh` if missing) and start the container |
| `host-check.sh` | Read-only inventory of Colima, Docker, VM resources and running containers; executes nothing |
| `scripts/` | One check per task, each ending in `RESULT<TAB>item<TAB>PASS/FAIL/SKIP<TAB>detail`; `run-all.sh` runs them in order; `selftest.sh` tests the helpers without any simulator |
| `worlds/` | `spike_world.sdf.in` and `make_world.py` (variants `empty`, `lidar`, `lidar_camera`) |
| `mujoco/` | `spike_diffdrive.xml` and `mujoco_node.py`, plan B, never run |
| `results/` | Logs, JSON and PNG files of each run (ignored by Git). `summary.tsv` is appended on every run: read the last entry of each item |

## Run order on the Mac

```sh
cd apps/sim-env
./host-check.sh                              # read-only
colima stop && colima start --cpu 4 --memory 8 --disk 40   # only with no container or link measurement running
./build.sh                                   # base (if missing) + sim image
./run.sh /opt/sim-env/scripts/selftest.sh
./run.sh /opt/sim-env/scripts/run-all.sh 2>&1 | tee results/run-all.log
```

Each script also runs alone: `gz-headless.sh`, `mujoco.sh` (needs `./build.sh --build-arg WITH_MUJOCO=1`), `nav2-slam.sh`, `link-replay.sh`. The runs use all the CPU they get: do not start them during a link measurement, and leave the Mac quiet during the real-time factor samples. If the Gazebo packages fail to install, `./build.sh --build-arg ADD_OSRF_REPO=1` is the fallback (it was not needed).

**The base image must be recent.** A `robotics/ros2-mac:jazzy` built before `replay/` existed has no `/opt/replay` or `link-replay`; rebuild it with `apps/ros2-link/docker/build.sh` (the cached `apt` layer keeps the same `rmw_zenoh`, 0.2.13 here).

## How the result can be seen

Without a GPU or a display Gazebo runs as a server only. The sensors are bridged to ROS 2 and `gz-headless.sh` saves one lidar scan as a top-down plot (`results/gz/scan.png`) and one camera frame (`results/gz/camera.png`). The checks parsed both (the camera frame has 115 colours with reddish and bluish areas for the two walls); whether they look right to a person was not recorded here. There is no live 3D view; a GUI would need X forwarding or VNC and was not tried.

## Verification table

| # | Item | Command | Result |
| --- | --- | --- | --- |
| S1 | Shell and Python syntax; helpers on synthetic input | `scripts/selftest.sh` (also `bash -n`, `py_compile`) | Passed on the Mac, inside the image |
| 1 | Colima, Docker, VM, containers | `./host-check.sh` | Colima 0.10.3, Docker 29.10.2. VM resized from 2 CPU, 4 GB to 4 CPU, 8 GiB, 40 GiB disk (started from a stopped VM, no containers). The base image existed but predated `replay/` (see above) |
| 2 | Base and sim image build | `./build.sh` | Built, 5.28 GB. `rmw_zenoh` stays at 0.2.13, checked by the Dockerfile |
| 3a | `gz` present | `gz-headless.sh` (`gz.install`) | PASS: gz sim 8.15.0, aarch64, 4 CPUs visible |
| 3b | Server only, no rendering | same (`gz.server.empty`) | PASS: RTF 0.94 (3 x 20.1 s), 0.3 cores busy |
| 3c | `gpu_lidar` without a GPU | same (`gz.lidar.A`) | PASS with approach A (EGL headless, Mesa llvmpipe, `ogre2`): 360 beams, 191 finite, front wall 3.000 m (expected 3.0), left wall 2.000 m (expected 2.0). Approaches B and C were not run because A passed |
| 3d | RTF with the lidar, and headroom | same (`gz.rtf.lidar`, `gz.rtf.lidar_max`, `gz.lidar.rate`) | Lidar 360 beams at 10 Hz: RTF 0.94 to 0.95, 0.4 cores busy, 9.68 Hz measured. Target 10: RTF 9.70 to 9.96, 0.9 cores busy |
| 3e | Lidar + camera, bridge | same (`gz.rtf.lidar_camera`, `gz.camera.rate`, `gz.bridge.*`) | RTF 0.94 to 0.95, 0.4 cores busy, camera 320x240 at 9.52 Hz. Bridge to ROS 2 of `/camera`, `/lidar` and `/clock`: PASS |
| 4 | MuJoCo plan B | `mujoco.sh` | NOT RUN: Gazebo worked (`mujoco.all` SKIP) |
| 5a | Nav2 and SLAM Toolbox packages and launch files | `nav2-slam.sh` (`nav2.packages`, `nav2.launch_files`) | PASS: nav2_bringup 1.3.14, slam_toolbox 2.8.5, `opennav_docking`, `robot_localization` present |
| 5b | Nodes start and stay up (no map, no robot, not activated) | same (`nav2.nav2_start`, `nav2.slam_start`) | PASS after 15 s: behavior, bt_navigator, collision_monitor, controller, docking, planner, route, smoother, velocity_smoother, waypoint_follower, both costmaps and `slam_toolbox`. Idle: 0.05 to 0.07 cores (Nav2), 0.03 to 0.04 (SLAM) |
| 6 | `link_replay.py` with a real ROS 2, delay measured against the model | `link-replay.sh` (`replay.*`) | See the next table |
| 7 | Recommendation | rows 3 to 6 | Gazebo; see the top |

`link-replay.sh`: 20 Hz for two loops of the window, `rmw_zenoh` in one container (loopback, no Wi-Fi). Measured minus expected one-way delay:

| Case | p50 | p95 | p99 | max | Lost |
| --- | --- | --- | --- | --- | --- |
| Constant 100 ms | +3.6 ms | +6.6 ms | +11.6 ms | +22.3 ms | 0 of 1200 |
| `wifi-ch112-baseline.csv`, 30 s window | +3.9 ms | +5.9 ms | +4.4 ms | +14.8 ms | 0 of 1201 |
| `wifi-ch112-bad-episode.csv`, 30 s window around its largest RTT | +4.7 ms | +7.7 ms | +2.2 ms | -17.9 ms | 0 of 1202 |

The tool adds about 4 ms at the median (two `zenoh` hops and Python). **The criterion changed after the first run:** the first run compared p50, p95 and max with a 20 ms tolerance and failed on the max (+43.8 ms constant, +190.3 ms baseline, one message each in 1,200). The criterion became p50, p95 and p99; the max is only reported, with the five slowest messages. The repeat run, with no changes to `link_replay.py`, had maxima of +22.3 and +14.8 ms; the earlier outliers did not recur and were not explained. The maximum in the bad case is below the expected one because the expected distribution is computed from a window offset that is unknown, so single extremes are not comparable.

## Phase 1, first part

Done in a separate session and then re-run on the Mac: URDF of the differential base, a corridor world and a directional `ros_gz_bridge` with a scripted teleoperation check, in [`phase1/`](phase1/README.md). Run on 18 December 2026 with `bash phase1/run.sh model`, `world` and `test` (`model` and `world` printed PASS and `world` exited 0; for `test`, `results/teleop.json` was read and reports 10 of 10 checks passed with `"pass": true`). These are synthetic values, not hardware parameters.

| Item | Result |
| --- | --- |
| Model | 4.6 kg, two drive joints, lidar and differential drive retained (`run.sh model`) |
| Forward / reverse, 0.2 m/s for 2 s | +0.3597 m / -0.3597 m physical during the command (about 0.40 m including braking) |
| Turn, 0.5 rad/s for 2 s, first run | 1.076 rad physical; wheel odometry 0.994 rad (7.3 % low, from an effective track of about 0.250 m instead of the 0.270 m between wheel centres) |
| Yaw after calibrating the track (0.270 to 0.250 m), 36 turns at 0.25 and 0.50 rad/s, both directions, 3 fresh starts | Odometry error 0.011 to 0.096 %; 12 timestamp-aligned turns during the command stayed under 0.262 % (`phase1/results/yaw-final-*`, `yaw-timestamp-check`) |
| Corridor to corner, timed commands, judged on ground truth | 3 of 3 pass after raising the passive supports 5 mm (they unloaded the drive wheels at the ramp entrance); final pose 15.7 to 16.2 mm from the goal, RTF 0.999 to 1.000 (`phase1/results/route-clearance-*`) |
| Flat-ground test after the changes | `teleop-final`: 10 of 10 checks, RTF 0.99959 |
| Command-loss stop (simulated watchdog node between `/cmd_vel_nav` and `/cmd_vel`, timeout 0.5 s) | Zero output 510 to 512 ms after the last valid command; physical stop about 763 to 780 ms and 95 to 97 mm after the loss at 0.15 m/s. Short gaps, an ended command source, invalid commands and resume on valid commands all behaved as designed (`phase1/results/watchdog-1`). Not measured at 0.3 m/s |
| SLAM Toolbox mapping by teleoperation | Map saved (`results/mapping-1`); SLAM mean 0.077 cores, peak 0.10 cores, RTF 0.996 |
| Nav2 to the corner goal on that map (AMCL localisation), judged on ground truth | 3 of 3 completed runs `SUCCEEDED`, 111 to 127 mm from the goal, heading error 0.05 to 0.08 rad (`nav-2` to `nav-4`). A first invocation (`nav-1`) failed: the goal was sent before the navigation lifecycle was active and was rejected |
| Nav2 CPU and real-time factor while navigating | Nav2 mean 0.79 to 0.85 cores (peak 0.93); RTF 0.986 to 0.998, lowest 10 s window 0.982 |
| Stop in front of the obstacle (Nav2 collision monitor, `StopFront`) | Stopped with 0.230 m of conservative body clearance while forward requests continued; the watchdog did not expire |
| Nav2 startup readiness | After waiting for the navigation lifecycle to be active, 5 of 5 clean first goals succeeded (`startup-*`) |
| Imperfections on (lidar and odometry noise, off by default, assumed values) | 3 of 3 arrivals (one run timing-invalid), obstacle stop at 0.247 m (`imperfect-*`) |
| Host and robot separated by `link_replay.py`, one instance per direction, constant 50, 100 and 200 ms each way | 3 of 3 arrivals at each delay, no moving watchdog expiry; the 200 ms case has only two timing-valid navigation runs and a timing-invalid obstacle run (`matrix-link*`) |
| Measured Wi-Fi traces (baseline, bad episode, 2 s stall) | 3 of 3 arrivals each; baseline timing-valid, all three bad-episode runs timing-invalid, stall causes a moving watchdog expiry (`matrix-baseline`, `-bad`, `-stall`) |
| Synthetic outages | 1 s: 3 of 3 arrivals but a moving watchdog expiry (lowest degradation); 1.25, 1.5 and 1.75 s: 3 of 3 each, timing-valid, with a moving watchdog expiry in every run; 2 s: 1 of 3 arrivals (transform data about 1.0 s too old for the 0.3 s controller tolerance, action error 102); 5 s: 0 of 3 (`matrix-outage*`, `rtf-s3-*`). Longest tested outage with 3 of 3 arrivals: 1.75 s, for this short route, one event placement and three seeds; not a safe-link budget |
| Obstacle stop with the link impaired | 9 of 9 stopped, minimum clearance 0.237 to 0.248 m, none closer than the clean reference (0.230 m); the local collision monitor on the robot side does the stopping |
| Real-time validity of the link runs | 9 of 36 link trials, plus one noise-only run, violated the real-time-factor requirement (lowest 10 s window 0.691). All 10 were kept and flagged, then each slot was repeated: every replacement was timing-valid on its first attempt (overall and every 10 s window at least 0.95; lowest window 0.979), so 200 ms, the bad-episode trace, the stall trace and the 1 s outage are now validated at 3 of 3 arrivals. The cause of the original drops was not found: they did not recur, and the profile showed guest scheduling pressure (CPU 77 % busy, 4 vCPUs) and a test driver using about 0.85 to 0.9 cores. Whether more vCPUs would help is untested; Colima was not resized |
| Simulated velocity gate (stale-command rejection, option B bounded resume by default, option A as a parameter) | 11 unit tests and 70 ROS checks pass. No command older than 250 ms was admitted (maximum admitted age 132 ms). Displacement in the first second after a 5 s release: 0 mm with the gate (B) versus 0.85 to 4.11 mm without (and 0 versus 11 to 21 mm at 2 s). Outage sweep, arrivals off / B / A: 3/3 / 3/3 / 0/3 at 1, 1.5 and 1.75 s, and 1/3 / 0/3 / 0/3 at 2 s (A needs a new goal, which the test does not send; B refuses at 2 s because that equals its resume window). B adds 0.23 to 1.17 s to the median goal time. Obstacle stop passed with both options. A clock offset of exactly 50 ms passes and 100 ms faults. 19 of 78 physical attempts were timing-invalid and are retained; B at a 0.3 s hold has only 2 of 3 valid repetitions (`phase1/README.md`, `docs/platform/historical/command-freshness.md`) |
| Explicit zero command, 2 s | 0.0 m drift, 0 m/s |
| Scan | 360 beams, frame `lidar_link`, left wall 0.600 m, front wall 2.910 m, 10.0 Hz |
| Real-time factor, 20 s at rest | 0.99999 |
| Final yaw before calibration, physical vs odometry | 1.078 rad vs 1.000 rad (rows above show the corrected values) |

The corrections are specific to this model: the 0.250 m track is empirical for these rigid cylinders and this contact solver (not a hardware dimension), the 5 mm support clearance is a synthetic mounting assumption, and the runs are deterministic, so they say nothing about the repeatability of a real robot. About 16 mm of position disagreement between odometry and ground truth remains on the route and was not apportioned between pitch and slip. Not established: mapping and navigation running together (Nav2 was measured with AMCL on a saved map, SLAM only while mapping, so the two CPU figures must not be simply added), a longer or different route, a production fresh-command policy for old buffered commands, and any hardware behaviour. The real-time factor was 0.94 in the spike world and 1.00 here with the same image; the cause of the difference was not investigated.

## Unverified

- **Nav2 and SLAM under load.** Only idle start-up was measured (nodes launched with `autostart:=false`, not activated). The CPU load of navigating and mapping, which the phase 1 acceptance asks for, needs the robot and the world.
- **Real-time factor is 0.94, not 1.0, even with an empty world.** The sensors add no measurable cost at this size (360 beams at 10 Hz, one 320x240 camera at 10 Hz), so the shortfall is not caused by them; the cause was not investigated. `link_replay.py` delays are wall-clock, so at 0.94 the simulated link is about 6 % off in simulation time. A heavier world or a bigger lidar may behave differently.
- **Bridge coverage.** In the spike only `/camera`, `/lidar` and `/clock` were bridged; `/cmd_vel`, `/odom`, tf and joint states were done later in `phase1/` (see the section above).
- **Link replay in a loop with Nav2.** Replay was tested between two dummy topics, not between Nav2 and a simulated base. The overhead excludes the real Wi-Fi.
- **Approaches B and C** (Xvfb, `ogre`) and the OSRF fallback were not needed and are untested. MuJoCo files were never run.
- **A live 3D view (GUI)**, and whether the two PNG files look right to a person.
- **Reproducibility.** One machine, one run per item.

## After the spike

Update this table whenever the image, the base image or a script changes. The next step is the phase 1 work proper: URDF, world and Nav2 configuration, on top of this image.
