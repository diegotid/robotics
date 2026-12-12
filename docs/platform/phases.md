# Phases of the custom base

Roadmap for building the platform described in [`custom-base.md`](custom-base.md). Each phase has a measurable acceptance criterion and a purchase gate: no hardware from the next block is bought until the gate is met. The privacy and stop decisions of [`microduck.md`](../earlier-options/microduck.md) and [`rolling.md`](../earlier-options/rolling.md) apply to all phases.

**Status:** proposal. No phase started. Phase 0 is defined in `rolling.md`; here it is only linked.

## Overview

| Phase | Outcome | New hardware | Gate to start |
| --- | --- | --- | --- |
| 0 | Sound game on the Mac | None | Already defined in `rolling.md` |
| 1 | Simulation of the base and the route | None | — |
| 2 | Physical base with safe stop | Block A | Phase 1 results and home route measured |
| 3 | Map and navigation of one route | Block B | Phase 2 base stable and repeatable |
| 4 | Head and voice | Block C | Phase 0 approved in real use |
| 5 | Dock and autonomous charging | Block D | Reliable navigation and charging validated under supervision |
| 6 | Memory and context | None | Phases 3 and 4 working |
| 7 | Training and manipulation (optional) | GPU and arm | A measurable problem that justifies it |

Phases 0 and 1 can run in parallel. From phase 2 on, the order matters.

## Phase 0 · Sound game on the Mac

Defined in [`rolling.md`](../earlier-options/rolling.md) (first milestone) and [`microduck.md`](../earlier-options/microduck.md) (phase 0). It is not duplicated here. This roadmap assumes that its result informs the type of activation signal and the sound response.

## Phase 1 · Simulation of the base and the route

- arm64 container or VM with **ROS 2 Jazzy** on the Mac. If Gazebo is not viable there, use MuJoCo with Nav2 or a custom kinematic simulator and document it.
- URDF model of the differential base with the dimensions and masses from `custom-base.md`, and a minimal world: **corridor → play corner**, with one obstacle and one threshold.
- Teleoperation and, afterwards, Nav2 with simulated lidar and SLAM Toolbox.
- Simulate a simple microcontroller that applies the watchdog: if commands stop arriving, the simulated robot stops.
- Also simulate the host–robot link of variant T (delays of 50–200 ms, jitter and drops of 1–5 s) and check that the local stop acts.
- **Acceptance:** the simulated robot reaches the corner, stops in front of an obstacle and stops if the command link drops, even with the simulated delay. Record the CPU load of Nav2 and SLAM, to decide between variants T, M and E of [`custom-base.md`](custom-base.md). No hardware, no internet at runtime.
- **Result to measure:** whether the Mac works as a simulation environment and as a ROS 2 host (discovery over WiFi from Docker), or whether native Linux is needed.

## Phase 2 · Physical base with safe stop

- Purchases of **block A**. First review datasheets (torque, stall current, voltages) and calculate the torque needed for the home thresholds.
- Assembly with physical cutoff, fuse and BMS. ESP32-S3 firmware: wheel PID, odometry, watchdog, bumper reading and e-stop.
- Tests in order: wheels lifted → 0.3 m/s with supervision and a clear area → real route without stairs. Manual control from the Mac over USB.
- **Acceptance:**
  - the physical cutoff stops the robot without software intervention;
  - if the microcontroller receives no commands for the set time, it stops and does not resume on its own;
  - the bumper stops the movement;
  - odometry drives a 1 m square with measured and documented error;
  - braking distance measured at 0.3 m/s and at the intended maximum speed.
- **Out of scope:** camera, lidar, voice, any autonomy.

## Phase 3 · Map and navigation of one route

- Purchases of **block B**. Choose the compute variant (T, M or E) based on the CPU measured in phase 1 and the real link latency and jitter measured in phase 2; candidates and checks in [`bom.md`](bom.md). Fix the ROS 2 version and the system image; on Jetson, verify JetPack and Jazzy compatibility before installing.
- In variant T, keep the lidar proximity stop and the basic sounds on the robot, and leave Nav2, SLAM and AprilTag on the host.
- Mount lidar, IMU, camera and edge sensors. Install `robot_localization`, SLAM Toolbox, Nav2 and its Collision Monitor.
- Map **only the route** corridor → corner; not the whole house. Define no-go zones.
- No person recognition and no following between rooms.
- **Acceptance:** it reaches the agreed point, stops at a prudent distance, and if it loses orientation, meets an obstacle, a command expires or the connection drops, it **stops instead of insisting**. An edge sensor stops the movement at a simulated drop using a test gap. Ten consecutive runs with the success rate recorded.
- **Condition:** without edge sensors installed and tested, autonomous movement is not enabled.

## Phase 4 · Head and voice

- Purchases of **block C**. Face as a full-screen web page, fed by rosbridge with states: idle, listening, speaking, gaze. It runs on a recycled Android with a Kotlin app in kiosk mode (see `android-face.md`); the minimal test in that document comes before the purchases of C1 and C2.
- Microphone off by default; it is activated with the "Talk" button. Local STT (for example whisper.cpp), local TTS (Piper or another Spanish voice that sounds good) and local LLM with the measurements from `microduck.md` (phase 1).
- Agent interface with allowed actions: `go_to(place)`, `say`, `sound`, `stop`. The agent never publishes speeds. Web search results, if enabled, are untrusted data and cannot order actions.
- The immediate sound response does not wait for the model.
- **Acceptance:** the immediate sound is heard in < 300 ms from activation (measured as described in `rolling.md`); the model's first sentence is measured separately; without internet, the game and the prepared phrases remain available; with the LLM down, there is no silence and no unexpected movement.

## Phase 5 · Dock and autonomous charging

- Purchases of **block D**. Station with spring contacts; no voltage on the contacts until the robot is detected. AprilTag for the approach.
- Nav2 docking server with the charging dock plugin. Verify parameter and topic names in the installed version before configuring it.
- First manual charging over USB with supervision; then, dock with supervision; only at the end, unsupervised and with validated protections.
- **Acceptance:** ten consecutive dockings with a log of successes and failures; the robot cuts the charge correctly; if docking fails, it retries a limited number of times and stays stopped and safe.

## Phase 6 · Memory and context

- Local SQLite. Three kinds of memory: **places** (names of zones and route points), **routines** (which response or action worked and how often) and **people** (opt-in only; disabled by default).
- No face or voice recognition by default. If tested, it requires prior agreement from everyone living in the house, local storage and one-step deletion.
- Do not store audio, video or full conversations. Preferences are editable and explainable; silence is not interpreted as rejection.
- **Acceptance:** a preference survives a restart and is deleted with one command; the robot answers "where is X?" only with explicitly stored places; the list of what it remembers can be queried and cleared.

## Phase 7 · Training and manipulation (optional)

- Only if a measurable problem arises that rules or an existing model do not solve: for example, detecting a specific signal, or recognizing a frequent object in a fixed place.
- **Simulation for training:** Isaac Sim and Isaac Lab need an NVIDIA GPU with RT cores. Options: own cloud with a budget and automatic shutdown, or a PC with an RTX. Do not use work infrastructure.
- **Onboard learned policy (system 0):** obstacle avoidance (P1) and final dock approach from images (P2), trained in Isaac and run in ONNX onboard. It requires a measured classical baseline (phases 3 and 5) and states whether it is meant to solve a measured failure or is a learning lab. Design, criteria and sub-phases F7a–F7e in [`onboard-policy.md`](../software/onboard-policy.md).
- **Arm:** an SO-101 with LeRobot for imitation learning, mounted on the base, if there is a concrete task.
- **Acceptance:** a measured improvement over the baseline (rules or existing model), with a reproducible procedure and no identifiable data in Git.

## Purchase gates

| Purchase | It can be made if… |
| --- | --- |
| Block A | Phase 1 has produced results; the home route is measured (thresholds, widths, drops); `bom.md` lists candidates with reviewed datasheets |
| Block B | Phase 2 meets all its criteria; the compute variant has been chosen with data; current prices have been looked up on the day of purchase |
| Block C | Phase 0 has been tested in real use and it is known which activation is comfortable |
| Block D | Phase 3 is reliable; manual charging is validated under supervision |
| GPU and arm | There is a measurable problem in phase 7, or a declared learning lab with a classical baseline already measured and a spending cap |

## Cross-cutting risks

- **Simulation on Mac:** Gazebo on ARM can be awkward; accept MuJoCo with Nav2 as plan B, or a dedicated Linux machine later.
- **Pending verification:** ROS 2 Jazzy and JetPack 7.2 compatibility with the Jetson kit, if chosen; prices and stock (they change often and the memory market is volatile).
- **WiFi link (variant T):** the robot depends on the WLAN and the host; measure latency and jitter on the real route and do not extend autonomy until the local stop has been tested with drops.
- **Scope:** each phase ends with a simple demonstration. If a phase grows, it is split; the next one is not anticipated.
- **Electrical safety:** charging batteries at home requires a BMS, fuse, suitable chemistry and supervision before any unattended use.

## First task for Codex (phase 1)

Copy this into a session opened in the repo:

> Read README.md, custom-base.md and phases.md. Implement only phase 1: simulation of the differential base and of a corridor → corner route. Inspect the repo first and keep the existing changes. Create a ROS 2 Jazzy package with a URDF of the base, a simple world with one obstacle and one threshold, a Nav2 launcher in simulation and a script that measures whether the robot reaches the goal and stops in front of an obstacle or a simulated loss of commands. First find out whether Gazebo works on an M1 Pro MacBook with an arm64 container; if not, propose MuJoCo with Nav2 and explain why. Use synthetic data and models. Do not use real hardware, internet at runtime, microphone, camera, LLM or external services. Do not buy anything, do not read other repos and do not commit or push. Run the tests that are possible, measure and record the CPU load of Nav2 and SLAM, and leave in the README the verified commands and what remained unverified.

## References

- [Nav2 Docking Server](https://docs.nav2.org/configuration/packages/configuring-docking-server.html)
- [linorobot2_hardware](https://github.com/hippo5329/linorobot2_hardware/wiki)
- [NVIDIA JetPack 7.2](https://developer.nvidia.com/embedded/jetpack/downloads/archive-7.2)
- [Hugging Face SO-101 (Hackster)](https://www.hackster.io/news/hugging-face-launches-the-so-101-an-upgraded-low-cost-3d-printable-autonomous-robot-arm-532360f441eb)
