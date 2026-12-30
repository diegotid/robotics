# Custom base: home mobile platform

> **Historical — 24 Dec 2026.** The custom chassis, moving head, hardware choices and navigation scope below are superseded. Do not use its BOM or resume rules for Turtle Duo. After a motion fault, automatic bounded resume is superseded by manual rearm and a fresh authorized goal. See the [current Turtle Duo baseline](../turtle-duo.md).

## TL;DR

Original DIY chassis proposal combined differential drive, mapping, a moving head and optional docking; its hardware, cost assumptions and navigation/safety policy are superseded.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

A wheeled base, built from parts, that serves as the common chassis for a programmable home robot: moving around the house, mapping it, returning to charge, talking and remembering. It is the candidate platform of [`rolling.md`](../../earlier-options/rolling.md), extended with navigation, perception and memory. The phases are in [`phases.md`](phases.md).

**Status:** initial design. No hardware has been chosen, bought or validated. Cost figures are unverified estimates; product data comes from datasheets and distributor websites consulted in December 2026. This document can be pushed to Git without personal data, private paths or household data.

## Why a custom base

- **Price and flexibility.** Each block (motors, compute, sensors, head) can be replaced without changing the rest.
- **Wheels, not legs.** Navigating, mapping and returning to a dock are perception and navigation problems. Legs add cost, noise and fragility without helping with them. Legged robots (Microduck) remain a separate project.
- **Versus the Microduck.** It costs the same at its minimum; what changes is what you get and what you give up. Full analysis in [`diy-vs-microduck.md`](../../decisions/historical/diy-vs-microduck.md).
- **Learning end to end.** Mechanics, electronics, firmware, ROS 2, Nav2, simulation and a conversational agent in one small system, with architectural patterns transferable to industrial Physical AI applications.

## Design principles

Inherited from [`microduck.md`](../../earlier-options/microduck.md) and [`rolling.md`](../../earlier-options/rolling.md):

1. **Stopping is physical and local.** An accessible power cut and a watchdog in the microcontroller. Neither the agent, nor the LLM, nor the network takes part in stopping.
2. **The agent proposes; the controller validates.** The model only calls allowed actions (`go_to(place)`, `say`, `sound`, `stop`). It never sends speeds or power to the motors.
3. **Local first.** Voice, navigation and memory work without internet. Web search is an explicit function, disabled by default.
4. **Privacy by default.** Microphone and camera stay outside the game logic unless explicitly activated. No audio, video or full conversations are stored. People are added only by opt-in; deletion is easy.
5. **Do not buy before measuring.** Each purchase block has a gate in [`phases.md`](phases.md).
6. **No work data or work infrastructure.**

## Architecture

```text
Agent (Mac now; mini-PC later)
  game · voice · memory · local LLM
        │  Narrow API: go_to(place), say, sound, stop
        ▼
Onboard computer (by variant: light SBC, Raspberry Pi 5 or Jetson)
  ROS 2 Jazzy · drivers · safety gate
  Nav2, SLAM and docking: onboard (M, E) or on the host over WLAN (T)
        │  USB serial (wired, not WiFi)
        ▼
Microcontroller (ESP32-S3)
  Wheel PID · odometry · watchdog · bumper · edges · e-stop
        │
        ▼
Motors + battery + physical cut
```

| Layer | Responsibility | Decision |
| --- | --- | --- |
| Microcontroller | Wheel loop, odometry, speed and acceleration limits, stop if no valid commands arrive within a set time (hypothesis: 500 ms) | ESP32-S3, firmware along the lines of `linorobot2_hardware` as a starting point. Link over USB serial, not WiFi |
| Onboard | Always: lidar, camera and audio drivers, bridge to the ESP32 and proximity stop. In variants M and E, also: `diff_drive_controller` or a custom node, EKF with IMU and odometry, SLAM Toolbox, Nav2 with Collision Monitor, docking server, AprilTag and rosbridge for the face | ROS 2 **Jazzy** (Nav2 docking documentation exists for Jazzy). In variant T, these nodes run on the host |
| Agent | Game session, local STT/TTS, local LLM, SQLite memory | As in `microduck.md`: Mac first, mini-PC after measuring |
| Simulation | Twin of the base and of a corridor with a corner | Gazebo or MuJoCo on the Mac; Isaac Sim/Lab only with an NVIDIA GPU (phase 7) |
| Learned policy (optional, phase 7) | Onboard reactive loop: obstacle avoidance and final dock approach from images, trained in Isaac and run in ONNX; it proposes speeds and does not command the motors | Details in [`onboard-policy.md`](../../software/onboard-policy.md) |

### Where the compute runs: three variants

Memory prices rose in 2026 and changed the comparison: in December, an 8 GB Raspberry Pi 5 costs about €250–350 in Spain and the Jetson Orin Nano Super kit about €500–650 (December 2026). Hence three variants with the same architecture:

| Variant | Onboard | On the host (WLAN) | When to choose it |
| --- | --- | --- | --- |
| **T · Light robot** | ESP32-S3 and a small SBC: lidar, camera and audio drivers; the SBC only transmits | Nav2, SLAM, AprilTag, perception, voice, LLM and memory | Default: cheaper and keeps the same code for moving up a variant |
| **M · Pi 5** | Nav2, SLAM and docking on an 8 GB Raspberry Pi 5 | Heavy perception, voice, LLM and memory | If the WLAN is not reliable along the route or docking needs low latency |
| **E · Jetson** | The above with CUDA | Voice, LLM and training | If you want to learn the NVIDIA stack onboard (Isaac ROS) or run heavy vision without a network |

**Verdict on variant T.** It is viable for this scope. Nav2 and SLAM Toolbox with a 2D lidar do not need a GPU; voice, LLM and memory were already on the host; and what is actually transmitted (lidar at ~10 Hz, 720p video at a few Mb/s) fits in a home WLAN. The trade-offs:

- **Safety on the robot.** Stop, watchdog, bumper and edge sensors live in the microcontroller. A proximity stop using the lidar must also run locally (on the SBC or the ESP32), not on the host.
- **Without WLAN or without the host, the robot stays stopped.** Keep the basic sounds local so the game is still there. This does not replace the autonomy of variant M or E.
- **Latency and jitter.** Nav2 runs at about 20 Hz and at 0.3 m/s tolerates a link with tens of milliseconds; measure it in phase 2 and simulate it in phase 1. The final docking (last 20–30 cm) is the most sensitive point and may require local detection.
- **ROS 2 over WiFi.** Multicast DDS discovery often causes problems over WiFi and from Docker on macOS. Try rmw_zenoh, a DDS discovery server or a bridged-network VM before buying block B.
- **The NVIDIA stack is not learned onboard.** Isaac Sim and Isaac Lab remain available for training (phase 7), but not Isaac ROS on the robot.

**What decides the variant.** Measure the CPU load of Nav2 and SLAM in phase 1, and the real latency and jitter of the host-robot link in phase 2. If the host handles Nav2 with margin and the link holds, stay with T; if not, move up to M. Choose E only if learning NVIDIA onboard justifies ~€400–600 extra.

For Jetson: JetPack 7.2 adds Orin support with Ubuntu 24.04, and a reply on the NVIDIA forum recommends ROS 2 Jazzy there. I have not found an official matrix that confirms it: verify before buying.

## Design targets (hypotheses to validate)

| Parameter | Initial target |
| --- | --- |
| Mass | ≤ 5 kg with battery and head |
| Base diameter | 25–30 cm |
| Total height with head | ≤ 40 cm |
| Maximum speed | 0.3 m/s in phases 2–3; raise only with braking measurements |
| Door thresholds | Able to cross 1–2 cm (wheels ≥ 90 mm) or leave ramps. Measured route: rug edges of 7 mm and 5 mm. In the first version the robot never crosses a rug (keep-out zones in the map, stall detection in the ESP32), so about 1 kg·cm per wheel on flat floor is enough and a small caster works (`v1-scope.md` (23 Dec scope, pending publication), [`drive-torque.md`](drive-torque.md)). The 8 kg·cm and Ø 50 mm caster of the rug-edge case apply only if rug crossing returns |
| Chassis attitude | Level chassis and level lidar plane, pitch below about 1° **[H]**: in the narrow-route simulation a pitch of 0.056 rad (about 3.2°) probably made the 2D lidar see the floor at about 3.7 m ([`NARROW_RESULTS.md`](../../../apps/sim-env/phase1/NARROW_RESULTS.md); cause not isolated) |
| Stop zone | Do not shorten the forward stop zone for the real robot until the braking distance is measured; the 0.25 m polygon of the simulation is only a candidate |
| Runtime | ≥ 2 h of mixed use |
| Center of gravity | Low; battery in the base |

## Candidate bill of materials

The tables below are a summary. **The detail on candidates, quantities and what to verify on each datasheet is in [`bom.md`](bom.md)**, which is the reference: if they differ, `bom.md` prevails. Prices are from December 2026 and several remain estimates.

### Block A · Base and control (phase 2) · ~€306–460

| Item | Candidate | Qty | € | Verify on datasheet |
| --- | --- | --- | --- | --- |
| Chassis | Two 4–6 mm plates of aluminum, ABS or plywood; or a 2WD kit | 1 | 20–40 | Weight, battery space, ground clearance |
| Motors | 12 V DC gearmotor with encoder at about 66 rpm (Aslong GB37-520B class; Pololu 37D 100:1 as the faster, dearer fallback) | 2 | 35–60 | Rated torque, stall current, encoder type and voltage |
| Wheels | Ø 90 mm with rubber tire, and hubs | 2 | 15–25 | Shaft diameter, grip on the floor |
| Passive support | Small caster wheel or ball caster | 1–2 | 5–15 | Height relative to the drive wheels |
| Driver | Cytron MDD10A, dual H-bridge, 10 A continuous per channel | 1 | 25–42 | Current against the stall current, 3.3 V logic |
| Microcontroller | Freenove ESP32-S3 board (USB serial, micro-ROS) | 1 | 16 | Encoder and e-stop pins |
| Battery | 4S LiFePO4 pack (≈ 12.8 V) with BMS: 6 Ah (lowest cost) or 10 Ah | 1 | 36–70 | BMS cut-off against the motor stall current, connector |
| Charger | Specific to 4S LiFePO4, 2–3 A | 1 | 15–30 | Chemistry and charge cutoff |
| Protection | Inline fuse holder and accessible physical cutoff switch | 1 | 24 | Fuse rated current |
| Conversion | DC-DC 12 V → 5 V (3–5 A) for the computer | 1 | 9–32 | Peak current of the computer |
| Bumper | Soft front with micro switches | 1 | 13 | Actuation force |
| Wiring and mechanics | XT30 connectors, silicone wire, soldering kit, ring terminals, heat-shrink tubing, M3 hardware, jumper wires | — | 93 | Wire gauge against the main-line current |

LiFePO4 is the preferred chemistry for safety, since the robot charges at home. With standard Li-ion, use a BMS and do not charge unattended until the assembly is validated.

### Block B · Perception and navigation (phase 3) · ~€63–800 depending on variant

| Item | Candidate | Qty | € | Notes |
| --- | --- | --- | --- | --- |
| 2D 360° lidar | Lowest cost: LDROBOT STL-06N; fallbacks D500 kit or LD19 | 1 | 53–105 | Supply, UART levels, cable, ROS 2 driver on the real sensor |
| IMU | **Not bought in the first version.** BNO085 or another with fusion | 1 | 0 (15–30) | Mount away from motors |
| RGB camera | **Not bought in the first version** (the iPhone 7 camera is used). USB, wide angle | 1 | 0 (25–40) | — |
| Edge sensors | **Not bought in the first version** (earlier operating envelope excludes level changes). ToF or IR pointing at the floor | 3–4 | 0 (12–32) | Required before moving autonomously near drops |
| microSD | 32–64 GB (A2) | 1 | 10–15 | — |
| Compute, variant T | Raspberry Pi 4 (already owned); Zero 2 W or a new 2 GB Pi 4 otherwise | 1 | 0 (20–30 or 70–80) | Measure RAM before depending on it |
| Compute, variant M | 8 GB Raspberry Pi 5 plus cooling, power supply and SSD | 1 | 330–425 | 8 GB Pi 5 alone: ~€250–350 |
| Compute, variant E | Jetson Orin Nano Super plus SSD | 1 | 385–680 | Kit alone: ~€500–650 |
| Depth camera (optional) | Luxonis OAK-D Lite | 1 | 200–300 | Postpone |

Block B subtotal by variant: **T ~€63–120**, **M ~€393–545**, **E ~€448–800**.

### Block C · Head and voice (phase 4) · ~€73–148

| Item | Candidate | Qty | € | Notes |
| --- | --- | --- | --- | --- |
| Screens | iPhone 7 (eyes) and iPhone 6s (mouth) already owned, stacked in landscape (native Swift app, supervised Single App Mode) | 2 | 0 | See [`iphone-head-sensors.md`](../../design/historical/iphone-head-sensors.md) |
| Tilt | One tilt servo (~5 kg·cm), ±20° | 1 | 10–20 | Tilt only: the base turns to look at someone. The pan servo and bearing (about €18–43) are not part of the first version; see `v1-scope.md` (23 Dec scope, pending publication) and [`multi-screen-head.md`](../../design/historical/multi-screen-head.md#pan-horizontal-turn) |
| Head frame | Spine, cradles with retention rails and a fixed tilt mount, printed by a service | 1 set | 15–45 | Brief in [`head-frame-brief.md`](../../design/historical/head-frame-brief.md); own printer (C9) only as contingency |
| Physical buttons | "Stop" and "Talk", clearly visible | 2 | 6–10 | Microphone off unless pressed |
| Head power | 5 V step-down with 2–3 outputs, charge switch per phone; separate 5–6 V servo supply | 2 | 18–37 | Outside the Pi USB ports |
| Cabling | 3 right-angle Lightning cables (one spare), inline connectors, sleeve and clamps | 1 set | 24–36 | See [`head-cabling.md`](../../design/historical/head-cabling.md) |

Contingency outside the total: XVF3800 microphones and speaker (~€71–102, only if the H1 echo test fails), 3D printer, and a USB hub with an OTG adapter (phase 5). See `bom.md`.

### Block D · Dock (phase 5) · not built in the first version (~€30–60 if built later)

The base is charged by hand (`v1-scope.md` (23 Dec scope, pending publication)). The totals below count 0 for this block.

| Item | Candidate | Qty | € | Notes |
| --- | --- | --- | --- | --- |
| Charging base | Plate with two spring contacts, power supply and protection | 1 | 30–60 | Dock contacts must carry no voltage until the robot is detected |
| Dock marker | Printed AprilTag | 1 | ~0 | Used by the Nav2 docking server |

### Block E · Optional arm (phase 7) · ~€130–220

SO-101 with LeRobot, for imitation learning. Only if a concrete task arises that justifies manipulation.

### Summary

| Variant | A + B + C + D |
| --- | --- |
| **T · light robot** | ~€442–728 |
| **M · Pi 5 onboard** | ~€772–1,153 |
| **E · Jetson onboard** | ~€827–1,408 |

Adding the arm (E) and a depth camera: about €380–470 more.
| Agent host (mini-PC) or NVIDIA GPU | Outside this budget; decide after measuring (see `microduck.md`) |

## Safety

- Accessible physical cutoff, fuse and BMS from phase 2. No unattended charging until charging and the dock are validated.
- First test with wheels lifted; then at 0.3 m/s with supervision, in a clear area and without stairs.
- Without edge sensors installed and tested, there is no autonomous movement near drops.
- No pinch points in wheels and cover; edges without sharp corners; cables secured.
- Loss of communication, of orientation or of valid commands means stop. Loss of orientation never resumes by itself. After a communication loss the base resumes only the same active goal, only if fresh valid commands return within a resume window (2 s, a hypothesis to confirm in phase 2) and Nav2 has not aborted; otherwise it stays stopped until a new goal is given ([`command-freshness.md`](command-freshness.md)).

## Risks and open decisions

| Topic | Question | How it is resolved |
| --- | --- | --- |
| ROS 2 on the Mac | Does Gazebo or an equivalent simulation work on an M1 Pro MacBook (arm64 container or VM)? | **Wi-Fi (measured):** a Colima container with `rmw_zenoh` 0.2.13 in client mode, through a router on the Pi 4, acts as the ROS 2 host of the Pi over Wi-Fi; the details, the AWDL effect and the stalls are in [`wifi-network.md`](../wifi-network.md). **Simulation (measured, one machine):** Gazebo Harmonic (gz-sim 8.15.0) runs headless in the arm64 container, and its `gpu_lidar` works without a GPU through EGL and CPU rendering, with ranges matching a known wall to 1 mm. With the lidar and a camera running it holds a real-time factor of 0.94 (same as an empty world) using about 0.4 cores, with about 10x headroom. Nav2 and SLAM Toolbox install and their nodes start. `link_replay.py` adds about 4 ms at the median over the delay the model predicts. **Phase 1, first part (measured):** a URDF of the base (4.6 kg, synthetic allocations inside the design targets) and a corridor world run in Gazebo with `/cmd_vel`, `/odom`, tf, `/scan` and `/clock` bridged; scripted forward, reverse, turn and stop commands move the robot as commanded, and the real-time factor was 1.00 over 20 s. After calibrating the effective track in the simulator (0.250 m, empirical, not a hardware dimension), wheel odometry yaw error was under 0.1 % over 36 turns, and the timed corridor-to-corner route reached the goal in 3 of 3 runs, within about 16 mm. The route first failed three times because fixed supports unloaded the drive wheels at the ramp entrance; the fix is a synthetic 5 mm support clearance. The runs are deterministic: they do not estimate real-robot repeatability. A simulated command watchdog (0.5 s timeout) stopped the base about 0.77 s and 96 mm after the loss at 0.15 m/s. SLAM Toolbox mapped the route by teleoperation, and Nav2 reached the corner goal in 3 of 3 completed runs (111 to 127 mm from the goal, judged on ground truth) and stopped 0.23 m in front of the obstacle. Measured load: Nav2 about 0.8 cores while navigating, SLAM about 0.08 cores while mapping, simulation real-time factor 0.986 to 0.998; these figures are an indication of the host load for variant T, from one machine and without noise. **Link between host and robot (simulated, measured):** with the host side (Nav2, AMCL) and the robot side separated by the replay tool, navigation reached the goal 3 of 3 times at 50, 100 and 200 ms each way and on the measured Wi-Fi traces. Outages of 1 to 1.75 s still reached the goal 3 of 3 times but made the 0.5 s watchdog expire while moving; a 2 s outage reached it 1 of 3 times (the transform was too old when Nav2 converted the end pose, against a 0.3 s tolerance), and 5 s never did. The obstacle stop held in all link trials because the collision monitor runs on the robot side. Ten trials first violated the real-time requirement (lowest 10 s window 0.69); they were kept, and every repeat was valid (lowest window 0.979), so these results hold with the simulation at real time. The cause of the original drops was not found. The 1.75 s figure is for one short route and three seeds, and is not a link budget: any outage above 0.5 s stops the robot. Not verified: a production policy for rejecting old buffered commands (a released queue can re-arm the watchdog), SLAM running together with navigation, asymmetric links, real caster and threshold behaviour, and a live 3D view. Details in [`apps/sim-env`](../../../apps/sim-env/README.md). MuJoCo was not needed |
| Compute | Variant T, M or E | Measure Nav2 CPU in simulation (phase 1) and robot-host link latency and jitter (phase 2) |
| Host network | Can a Mac with Docker talk ROS 2 to the robot over WiFi? | Try rmw_zenoh, a DDS discovery server or a bridged-network VM; if it fails, a Linux host |
| Home | Are there stairs, high thresholds or thick rugs along the route? | Measure the corridor → corner route before phase 2 |
| Motors | Are brushed gearmotors enough? | Calculate torque for 1–2 cm thresholds; alternative: hoverboard motors with ODrive |
| Merge with `rolling.md` | Is this the Rolling base or a separate project? | My decision pending; meanwhile, this base is the candidate chassis |
| Training | Own cloud GPU or an RTX PC | Only if phase 7 is justified |
| Charging | Safe contact design | Prototype with protections; review before leaving it unattended |

## References

- [Nav2 Docking Server: configuration](https://docs.nav2.org/configuration/packages/configuring-docking-server.html) and [docking tutorial (Jazzy)](https://docs.nav2.org/jazzy/tutorials/general_tutorials/using_docking/)
- [linorobot2_hardware: ESP32 and micro-ROS](https://github.com/hippo5329/linorobot2_hardware/wiki)
- [NVIDIA JetPack 7.2: notes](https://developer.nvidia.com/embedded/jetpack/downloads/archive-7.2) and [ROS 2 Jazzy with JetPack 7.2.1 (forum)](https://forums.developer.nvidia.com/t/is-ros2-jazzy-the-correct-version-to-use-with-jetpack-7-2-1-ubuntu-24-04/382439)
- [Jetson Orin Nano Super: launch](https://blogs.nvidia.com/blog/jetson-generative-ai-supercomputer)
- [LD19/D500 lidar (Hiwonder at RobotShop)](https://www.robotshop.com/products/hiwonder-ld19-d500-lidar-developer-kit-360-dtof-laser-scanner-supports-ros1-2-raspberry-pi-jetson-nano)
- [Luxonis: OAK-D Lite price change](https://shop.luxonis.com/pages/pricing-change-oak-lite-oak-1)
- [ReSpeaker XVF3800 (The Pi Hut)](https://thepihut.com/products/respeaker-xmos-xvf3800-ai-powered-4-mic-array-for-clear-voice-even-in-noise)
- [Base with hoverboard motors and ODrive (Cornell)](https://irl.tech.cornell.edu/mobile_hoverboard_robot_base/assembly/drive)
