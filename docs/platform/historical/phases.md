# Phases of the custom base

> **Historical — 24 Dec 2026.** Original phased plan and purchase gates, superseded by the Turtle Duo roadmap. Do not execute these phases or buy against these gates. The old automatic bounded-resume policy is superseded: after a motion fault, require manual rearm and a fresh authorized goal. See the [current Turtle Duo roadmap](../turtle-duo-roadmap.md).

## TL;DR

Superseded custom-base roadmap staged sound play, simulation, hardware, navigation, head, dock and later learning with criteria to meet before purchasing; use the Turtle Duo roadmap instead.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Roadmap for building the platform described in [`custom-base.md`](custom-base.md). Each phase has a measurable acceptance criterion and a purchase gate: no hardware from the next block is bought until the gate is met. The privacy and stop decisions of [`microduck.md`](../../earlier-options/microduck.md) and [`rolling.md`](../../earlier-options/rolling.md) apply to all phases. The head app on two reused iPhones (eyes, microphone, voice) runs as a parallel **track H** from the start; its design is in [`iphone-head-sensors.md`](../../design/historical/iphone-head-sensors.md).

**Status (20 Dec 2026):** phase 1 closed in simulation; track H0 passed and H1 built, with its acceptance measurements pending; phases 0 and 2 onwards not started, and no block of the base has been bought. Phase 0 is defined in `rolling.md`; here it is only linked. Updated on 12 December 2026 to bring the iPhone head forward (track H) and replace the Android plan.

## Overview

| Phase | Outcome | New hardware | Gate to start |
| --- | --- | --- | --- |
| 0 | Sound game on the Mac | None | Already defined in `rolling.md` |
| 1 | Simulation of the base and the route | None | — |
| H | Head app on the bench: eyes that listen, voice, optional second phone for the mouth (parallel track) | None (iPhones owned; paid developer account) | — |
| 2 | Physical base with safe stop | Block A | Phase 1 results and home route measured |
| 3 | Map and navigation of one route | Block B | Phase 2 base stable and repeatable |
| 4 | Mounted head and voice | Block C (reduced) | Phase 0 approved in real use and H1 passed |
| 5 | Dock and autonomous charging (**not in the first version**: charged by hand, see `v1-scope.md` (23 Dec scope, pending publication)) | Block D | Reliable navigation and charging validated under supervision |
| 6 | Memory and context | None | Phases 3 and 4 working |
| 7 | Training and manipulation (optional) | GPU and arm | A measurable problem that justifies it |

Phases 0 and 1 and track H can run in parallel. Track H fills the waiting time of the block A shipments and of the simulation. From phase 2 on, the order of the base phases matters; track H stops at H1 (or H2) until the base exists.

## Phase 0 · Sound game on the Mac

Defined in [`rolling.md`](../../earlier-options/rolling.md) (first milestone) and [`microduck.md`](../../earlier-options/microduck.md) (phase 0). It is not duplicated here. This roadmap assumes that its result informs the type of activation signal and the sound response. Once H1 exists, repeat the sound-latency measurement with the iPhone speaker and microphone, since that is the hardware the robot will use; phase 0 stays the acceptance reference and H1 only improves it.

## Phase 1 · Simulation of the base and the route

- arm64 container or VM with **ROS 2 Jazzy** on the Mac. If Gazebo is not viable there, use MuJoCo with Nav2 or a custom kinematic simulator and document it.
- URDF model of the differential base with the dimensions and masses from `custom-base.md`, and a minimal world: **corridor → play corner**, with one obstacle and one threshold.
- Teleoperation and, afterwards, Nav2 with simulated lidar and SLAM Toolbox.
- Simulate a simple microcontroller that applies the watchdog: if commands stop arriving, the simulated robot stops.
- Also simulate the host–robot link of variant T (delays of 50–200 ms, jitter and drops of 1–5 s) and check that the local stop acts. Besides the synthetic profiles, replay the home Wi-Fi as measured between the Mac and the Pi (traces and a delay node in [`apps/ros2-link`](../../../apps/ros2-link/README.md#replaying-the-real-link-in-the-simulation-phase-1)) and note the delay at which navigation degrades; it sets the link criterion for the compute variant choice in phase 3 ([`wifi-network.md`](../wifi-network.md)).
- **Acceptance:** the simulated robot reaches the corner, stops in front of an obstacle and stops if the command link drops, even with the simulated delay. Record the CPU load of Nav2 and SLAM, to decide between variants T, M and E of [`custom-base.md`](custom-base.md). No hardware, no internet at runtime.
- **Result to measure:** whether the Mac works as a simulation environment and as a ROS 2 host (discovery over WiFi from Docker), or whether native Linux is needed.

## Track H · Head app on the bench (parallel to phases 0–2)

Native iOS app (Swift, iOS 15 target) on the reused iPhone 7 (master: eyes, face detection, microphone, speaker) and, optionally, the iPhone 6s (mouth screen, no sound). Full design and risks in [`iphone-head-sensors.md`](../../design/historical/iphone-head-sensors.md) (sections 6 and 9); message protocol in [`head-protocol.md`](../../software/head-protocol.md), used from H1 through phase 4. H0–H2 here correspond to phases 0–2 of the design document. No robot and no purchases are needed: the iPhones, the paid Apple developer account and the iMac with Xcode 26.3 are already available.

**Time box:** two weeks for H0 + H1. If exceeded, cut scope; do not extend, so the base phases are not delayed.

**Battery precaution before long bench sessions:** check *Battery Health*, supervise while charging, and replace a degraded battery before leaving a phone plugged in unattended. Replacement batteries are a safety item, not block C, and can be bought during this track.

### H0 · Tooling (½ day)

- Release the iPhone 6s from its Apple Account by legitimate routes only (see risk 9b in the design). H0 and H1 can start with the iPhone 7 alone.
- Xcode 26.3 on the iMac (macOS 15.8.3), with automatic macOS updates off. The iMac only builds, installs and debugs the app on the phones; the host (bridge, STT, LLM, TTS, ROS 2) is the MacBook Pro, where the code is also edited with Xcode 27.2.
- Empty Swift app, iOS 15 target, installed on each phone.
- **Acceptance:** the app opens after unplugging the cable and after a phone restart; a breakpoint is hit on each phone; the profile expiry date is recorded. No H1 work until this passes.
- **Status (13 Dec 2026):** passed on both phones (breakpoint hit, opens after unplugging and restart); profile expires 13 Dec 2027. The iPhone 6s has no Apple Account (confirmed by me). H0 passed. Details in `docs/software/toolchain-spike.md`.
- **Host check (on the MacBook Pro, M1 Pro, the host):** measure whisper.cpp on a 5 s Spanish utterance and the candidate 3–4B Q4 model with `llama-bench`. If STT takes more than ~1 s or the model's time to first token more than ~1.5 s (starting thresholds, adjust), try a smaller model or quantisation, or bring forward the host decision of `custom-base.md` (a separate mini-PC). The 8 GB Intel iMac is not measured: it is not a host.
- **Status (20 Dec 2026):** STT partly measured: whisper.cpp 1.9.6 with the multilingual `base` model took 0.943 s for a 6.32 s synthetic utterance ([`head-h1-results.md`](../../software/head-h1-results.md)); 21 Dec 2026, MacBook Pro M1 Pro, 5.0 s synthetic utterance, warm `whisper-server`: `base` 0.25 s and `small` 0.33 to 0.34 s per request (CLI `total time` 260 and 565 ms), both under the ~1 s threshold. The first test audio was read with a non-Spanish voice, so its transcripts are not valid. Repeated with Spain Spanish system voices (4.9 s phrase, warm server): `small` 0.30 to 0.35 s and transcribed the phrase exactly with the voices Mónica and Eddy (it failed with Flo); `base` 0.13 to 0.18 s but changed the meaning of the command in all four voices, so `base` is discarded for Spanish and `small` is the starting STT model. Clean synthetic voices only: accuracy with a real voice through the iPhone 7 microphone is measured in piece 7, and `medium` or `large-v3-turbo` are the next candidates if `small` falls short (to measure with the LLM loaded). LLM, MacBook Pro M1 Pro (`llama-bench`, Qwen3-8B Q4_K_M, 6 threads): with the GPU (`-ngl 99`) `pp200` 198.7 tok/s and `tg32` 24.4 tok/s, so about 1.0 s to the first token for a 200-token prompt; on the CPU (`-ngl 0`) `pp200` 50.3 and `tg32` 19.4 tok/s, about 4 s. The GPU is required. A longer prompt with tool definitions needs a cached prefix, and a thinking answer of 500 tokens takes about 20 s. Prefix cache, 21 Dec 2026: with a system prompt of about 1000 tokens, the first request took 7.3 s and the following ones, with the prefix cached and a new user turn, 0.185 to 0.188 s to the first token (so the static part of the prompt must stay first and be warmed at start). Under load (Qwen3-8B and `small` resident, the Nav2 simulation running in Colima with 4 vCPUs and 8 GiB, requests every second for the 25 s of navigation): LLM first token 0.20 to 0.26 s and STT 0.35 to 0.41 s, within the thresholds; the simulation still arrived 127 mm from the goal with a valid real-time factor of 0.999; memory 56 % free, no thermal warning. Limits: LLM and STT requests were sequential, not simultaneous; one generated token, not a long answer; no TTS, no online SLAM, a headless CPU-only simulation (no GPU contention). Not yet measured: Qwen3-4B, TTS, a long generation under load, and the real first-sentence latency from the voice to the sound.

### H1 · The eye that listens (iPhone 7, bench)

- Two eyes drawn on the landscape screen that follow faces detected on the phone; only metadata leaves the phone, not video.
- Microphone opened from a key on the Mac (the "Talk" button replaces it in phase 4), PCM to STT on the Mac, TTS audio back; heartbeat with battery and thermal state.
- Preloaded game sounds from phase 0, played locally by the app.
- **Acceptance:**
  - the pupil follows a face with < 150 ms p95, measured by filming at 240 fps;
  - local sound < 300 ms after the event;
  - with the robot speaking and the microphone open, the STT does not transcribe its own voice in a 5-minute test; if it does, plan B (XVF3800 + speaker, C1 and C2) is bought;
  - 2 h plugged in with no `thermalState ≥ serious` and no crash;
  - reconnection < 5 s after cutting Wi-Fi.

### H2 · Eyes and mouth on two phones (optional, iPhone 6s)

- The iPhone 6s draws the mouth; the opening follows the voice with `mouth.track` timed from `tts.playout`, and expressions and blinks stay synchronized across both phones with the common clock.
- **Acceptance:** expression and blink offset between the phones ≤ 1 frame (16.7 ms) in 240 fps video over 50 repetitions over Wi-Fi; the mouth moves within 100 ms of the voice starting (to be refined once measured).
- If H1 used up the time box, defer H2 until phase 3.

**Out of scope for track H:** mounting in the head, calibration, supervised Single App Mode, debug video (WebRTC), USB link and hysteresis charging. They belong to phase 4 and later.

## Phase 2 · Physical base with safe stop

- Purchases of **block A**. First review datasheets (torque, stall current, voltages) and calculate the torque needed for the home thresholds.
- Assembly with physical cutoff, fuse and BMS. ESP32-S3 firmware: wheel PID, odometry, watchdog, bumper reading and e-stop.
- Tests in order: wheels lifted → 0.3 m/s with supervision and a clear area → real route without stairs. Manual control from the Mac over USB.
- **Acceptance:**
  - the physical cutoff stops the robot without software intervention;
  - if the microcontroller receives no commands for the set time, it stops; it never restarts an old command by itself, and it moves again only on valid new commands (when the resume rules of [`command-freshness.md`](command-freshness.md) allow it);
  - the bumper stops the movement;
  - odometry drives a 1 m square with measured and documented error;
  - braking distance measured at 0.3 m/s and at the intended maximum speed.
- **Out of scope:** camera, lidar, voice, any autonomy.

## Phase 3 · Map and navigation of one route

- Purchases of **block B**. Choose the compute variant (T, M or E) based on the CPU measured in phase 1 and the real link latency and jitter measured in phase 2; candidates and checks in [`bom.md`](bom.md). Fix the ROS 2 version and the system image; on Jetson, verify JetPack and Jazzy compatibility before installing.
- In variant T, keep the lidar proximity stop and the basic sounds on the robot, and leave Nav2, SLAM and AprilTag on the host.
- Mount the lidar. The IMU, the navigation camera and the edge sensors are not bought in the first version (`v1-scope.md` (23 Dec scope, pending publication)); mount them only if their conditions are met. Install `robot_localization`, SLAM Toolbox, Nav2 and its Collision Monitor.
- Map **only the route** corridor → corner; not the whole house. Define no-go zones, including every rug (the robot never crosses one).
- No person recognition and no following between rooms.
- **Acceptance:** it reaches the agreed point, stops at a prudent distance, and if it loses orientation, meets an obstacle, a command expires or the connection drops, it **stops instead of insisting**. The ESP32 stops the base when a wheel is blocked (stall detected from motor current or encoder), tested by holding the base. Ten consecutive runs with the success rate recorded.
- **Condition:** the surveyed route has no drops, so no edge sensors are installed in the first version. Autonomous movement stays limited to that route and its keep-out zones. Install and test edge sensors before any route with a level change.

## Phase 4 · Mounted head and voice

- **Prerequisite:** H1 passed. The app already exists; this phase puts it in the robot.
- Purchases of **block C**, core (~€73–148): head power with a charge switch per phone (C7) and servo supply (C13), buttons (C5), tilt servo (C4a), frame (C8), and cabling (C10–C12: right-angle Lightning cables, inline connectors, sleeve). The head has tilt only; the base turns to look at someone, and the pan servo and bearing (C4b, C4c) are not bought in the first version. There is no LED mouth to buy: the mouth is drawn on the iPhone 6s. The microphone array and external speaker (C1, C2) are bought only if H1 failed the echo test; the USB hub and OTG adapter (C14) only if the head link moves to USB in phase 5. No Android is bought; the screens are the owned iPhones (C3).
- Eyes and mouth: iPhone 7 (master, upper, eyes) and iPhone 6s (lower, mouth, rotated 180°) with the native Swift app, in supervised Single App Mode. The app is the WebSocket server (Bonjour); `head_bridge` on the Mac, later on the onboard computer, is the client and publishes to ROS 2. Face states: idle, listening, speaking, gaze, mouth opening. This replaces the Android + rosbridge plan of [`android-face.md`](../../design/historical/android-face.md), which stays as an alternative.
- Head mechanics: tilt ±20° (servo, stops; pan is not part of the first version), frame printed by a service from [`head-frame-brief.md`](../../design/historical/head-frame-brief.md) (2–3 iterations, starting with fit coupons), and cabling per [`head-cabling.md`](../../design/historical/head-cabling.md) (right-angle Lightning, plug clamps, detachable connector, power-only cables; data over USB waits for phase 5 and a charge-current test).
- Mounting and system work: phones in the printed head, intrinsic and extrinsic calibration (one joint: tilt), charging between 40 % and 80 % controlled by the robot, and the thermal ladder in the app (design sections 5 and 7).
- Microphone off by default; it is activated with the "Talk" button, and the app closes it after 15 s even if the host does not. Local STT (for example whisper.cpp), local TTS (Piper or another Spanish voice that sounds good) and local LLM with the measurements from `microduck.md` (phase 1).
- Agent interface with allowed actions: `go_to(place)`, `say`, `sound`, `stop`. The agent never publishes speeds. Web search results, if enabled, are untrusted data and cannot order actions.
- The immediate sound response does not wait for the model.
- **Acceptance:** the immediate sound is heard in < 300 ms from activation (measured as described in `rolling.md`); the model's first sentence is measured separately; without internet, the game and the prepared phrases remain available; with the LLM down, there is no silence and no unexpected movement.
- **Acceptance (head mechanics):** tilt reaches ±20° with no collision or pinch point at the neck; the cable bundle passes the cycle test for tilt (target ≥ 50,000 cycles [A]); each phone stays seated under a 10 N pull and can be removed without cutting anything; the servo supply is cut by the physical stop.
- **Acceptance (mounted head):** after a phone restart the app comes back on its own; extrinsic calibration error < 1° rotation and < 5 mm translation; 8 h in a row without intervention; if the bridge disappears for 3 s, the face goes to the safe state with the microphone closed.

## Phase 5 · Dock and autonomous charging

**Not part of the first version** (`v1-scope.md` (23 Dec scope, pending publication)): the base is charged by hand. This phase applies only if a dock is added later.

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
- **Onboard learned policy (system 0):** obstacle avoidance (P1) and final dock approach from images (P2), trained in Isaac and run in ONNX onboard. It requires a measured classical baseline (phases 3 and 5) and states whether it is meant to solve a measured failure or is a learning lab. Design, criteria and sub-phases F7a–F7e in [`onboard-policy.md`](../../software/onboard-policy.md).
- **Arm:** an SO-101 with LeRobot for imitation learning, mounted on the base, if there is a concrete task.
- **Acceptance:** a measured improvement over the baseline (rules or existing model), with a reproducible procedure and no identifiable data in Git.

## Purchase gates

| Purchase | It can be made if… |
| --- | --- |
| Block A | Phase 1 has produced results; the home route is measured (thresholds, widths, drops); `bom.md` lists candidates with reviewed datasheets |
| Block B | Phase 2 meets all its criteria; the compute variant has been chosen with data; current prices have been looked up on the day of purchase |
| Block C | Phase 0 has been tested in real use and it is known which activation is comfortable; H1 has passed. Buy only what H1 showed is needed: C1 and C2 only if the echo test failed |
| iPhone replacement batteries | A safety item, not block C: can be bought during track H, after checking *Battery Health* |
| Block D | Phase 3 is reliable; manual charging is validated under supervision |
| GPU and arm | There is a measurable problem in phase 7, or a declared learning lab with a classical baseline already measured and a spending cap |

## Cross-cutting risks

- **Simulation on Mac:** Gazebo on ARM can be awkward; accept MuJoCo with Nav2 as plan B, or a dedicated Linux machine later.
- **Pending verification:** ROS 2 Jazzy and JetPack 7.2 compatibility with the Jetson kit, if chosen; prices and stock (they change often and the memory market is volatile).
- **WiFi link (variant T):** the robot depends on the WLAN and the host; measure latency and jitter on the real route and do not extend autonomy until the local stop has been tested with drops.
- **Scope:** each phase ends with a simple demonstration. If a phase grows, it is split; the next one is not anticipated.
- **Electrical safety:** charging batteries at home requires a BMS, fuse, suitable chemistry and supervision before any unattended use.
- **Frozen iOS toolchain (track H):** Xcode 27 does not debug iOS 15. Keep the iMac on macOS 15 or 26 with automatic updates off; if it upgrades or is retired, the fallbacks are in the design (section 6).
- **Old iPhone batteries:** ten-year-old cells inside a printed head are a fire and swelling risk. Check health, replace, and limit charging to 40–80 % before mounting.
- **Yearly signing expiry:** with the paid account the app stops opening after about a year. Put the renewal date in the calendar a month ahead.
- **Echo cancellation:** it decides whether C1 and C2 are needed. Measure it in H1, before the block C purchase.
- **iPhone 6s account lock:** if it cannot be released, run the head with one phone (eyes only) and defer H2 (design risk 9b).

## First task for Codex (phase 1)

Copy this into a session opened in the repo:

> Read README.md, custom-base.md and phases.md. Implement only phase 1: simulation of the differential base and of a corridor → corner route. Inspect the repo first and keep the existing changes. Create a ROS 2 Jazzy package with a URDF of the base, a simple world with one obstacle and one threshold, a Nav2 launcher in simulation and a script that measures whether the robot reaches the goal and stops in front of an obstacle or a simulated loss of commands. First find out whether Gazebo works on an M1 Pro MacBook with an arm64 container; if not, propose MuJoCo with Nav2 and explain why. Use synthetic data and models. Do not use real hardware, internet at runtime, microphone, camera, LLM or external services. Do not buy anything, do not read other repos and do not commit or push. Run the tests that are possible, measure and record the CPU load of Nav2 and SLAM, and leave in the README the verified commands and what remained unverified.

## References

- [Nav2 Docking Server](https://docs.nav2.org/configuration/packages/configuring-docking-server.html)
- [linorobot2_hardware](https://github.com/hippo5329/linorobot2_hardware/wiki)
- [NVIDIA JetPack 7.2](https://developer.nvidia.com/embedded/jetpack/downloads/archive-7.2)
- [Hugging Face SO-101 (Hackster)](https://www.hackster.io/news/hugging-face-launches-the-so-101-an-upgraded-low-cost-3d-printable-autonomous-robot-arm-532360f441eb)
