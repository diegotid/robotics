# Decision: custom base (DIY) versus Microduck

> **Historical — 24 Dec 2026.** The custom-base decision is retained as a trade study, not the current chassis or budget. See [the current project direction](../../../README.md).

## TL;DR

Historical trade study chose a DIY wheeled base over Microduck for accessible interaction, controllable hardware and open experimentation, despite losing a mature gait and integrated platform.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

**Date:** 10 December 2026. **Status:** decided for the main project; revisable (see the last section). This document can be pushed to Git without personal data.

## Decision

The main project is a **wheeled base built from parts** ([`custom-base.md`](../../platform/historical/custom-base.md)). Pollen Robotics' Microduck is not the main platform. It remains an independent, complementary project ([`microduck.md`](../../earlier-options/microduck.md)).

The decision does not rest on DIY being better at everything: it rests on DIY fitting **these requirements** better, not on a lower minimum price. The price is almost the same (see below), so the criterion is what you get for that money.

## Price: they are equivalent, so it is not the argument

| Option | Cost | What it includes |
| --- | --- | --- |
| Microduck | About USD 400 (≈ €350–450) at pre-order, before tax and shipping | An assembled robot of about 25 cm. No host, no expansion |
| DIY, variant T (Light robot), first version | ~€442–728 (December 2026, after the cuts of `v1-scope.md` (23 Dec scope, pending publication); candidates in [`bom.md`](../../platform/historical/bom.md)) | Base, lidar, tilt-only head and voice, reusing the owned Raspberry Pi 4 and phones. Manual charging, no dock, no navigation camera, IMU or edge sensors. No host |

The DIY minimum is comparable to the Microduck price. What changes is what you get. Both need a host on the local network for voice, LLM, and memory, so the host does not differentiate them.

## Why DIY fits the requirements better

| Project requirement | Microduck | Custom base |
| --- | --- | --- |
| Move around the house and know it | 25 cm biped of about 800 g. It has `mapd` (onboard mapping and relocalisation with the ToF matrix and the legs) and an autonomous brain `autod`, both **disabled by default** and evolving. Planning toward a destination ("go there") is listed as pending. Native ROS 2 not verified | ~12 m 2D lidar, SLAM, and Nav2 with a saved map, proximity stop. This is the central use case |
| Charge itself, like a robot vacuum | Removable NP-F550 battery of 2,600 mAh (~1 h). No documented dock; swapping the battery is possible | Manual charging in the first version. A dock with the Nav2 docking server stays optional for later (`v1-scope.md` (23 Dec scope, pending publication)) |
| Sensors for the use cases | Front camera, **a compact "LiDAR" that is actually an 8×8 ToF matrix**, two IMUs, microphones, speaker, and two NFC antennas | 360° 2D lidar and bumper in the first version; edge sensors, IMU, microphone array and a second camera can be added; expandable |
| Talking and conversing | Speaker included; the custom audio path is not verified on the commercial unit | Microphones, speaker, and on-screen face to choose and test |
| Compute and expansion | 1 GB of RAM on board, reserved for its control; little payload | SBC or Jetson to choose, and expandable (for example with an SO-101 arm later) |
| Availability | Delivery uncertain. According to the notice cited in `microduck.md`, new orders fell after April 2027 | Phases 0 and 1 can be done now, without hardware; purchases go through gates |
| Applicability to industrial Physical AI | ROS 2, simulation, and edge: partial. Legged locomotion | ROS 2, Nav2, simulation (Isaac Sim, Gazebo), network inference offload, and safe stop: all transferable |
| Design control | Open software; the hardware is not fully open according to one review | Everything can be changed |

## Nuance: the Microduck architecture does support a system 2 on the host

Correction of 10 December 2026: a first version of this decision described the Microduck as having no map or autonomy and its sensor as "short range". This is fairer:

- **The system 0 / system 2 split is Pollen's design.** `robotd` runs the gait policy on board at 50 Hz and is the safety authority (joint limits, falls, stop if commands stop arriving). Clients send **intents** (velocity, gaze, sit), never motor writes. The documentation says an LLM-based agent is a high-level controller ("go to the kitchen") and that reactive control stays on the robot. This is exactly the split being sought.
- **A host on the LAN can control it today** through the WebRTC control channel (JSON-RPC) served by `mediad`, or through ssh with `robotctl`. The Python client and remote control outside the LAN are still pending on their roadmap.
- **The sensor is an 8×8 ToF matrix** (VL53L8CX at 15 Hz, 0.12–3.54 m, about 45° field of view). Pollen describes it in its own design as "a cane, not a lidar": valid returns have a median of 0.4–0.6 m and the sensor sits about 25 cm above the floor. It is useful for obstacle avoidance and for Pollen's map; it is **not suitable for Nav2 or SLAM Toolbox** the way the DIY 360° 2D lidar is.
- **Navigation on the host would be another project:** a custom planner over the occupancy grid served by `mapd` (`map.grid`, `map.status`), sending velocity intents. It is feasible and fits the learning goal, but it has to be built and depends on pieces that Pollen still marks as pending (planning, more robust relocalisation: in their tests, 6 of 8 kidnappings were solvable, with a median of 31 s).
- **The sensor path to the host is not direct:** the ToF matrix stream exists only on a local socket of the robot; the camera arrives over WebRTC or as PNG over HTTP at a low rate.

**What changes in the decision.** The Microduck architecture is a better example of "learned system 0 + remote system 2" than a wheeled base, where system 0 is a PID and a stop. But for the home requirements (knowing it reliably, charging itself, more sensors and compute) the DIY still fits better, and the Microduck depends on immature pieces. The conclusion stands, with one consequence: the Microduck moves from being a complementary toy to being the **laboratory for the system 0 / system 2 split**.

## What DIY gives up (and what the Microduck does better)

- **Learning locomotion RL and sim2real.** Pollen publishes the recipe in MuJoCo and PPO, and NVIDIA and Hugging Face bring it to Isaac Lab with Newton. A wheeled base does not train a gait. This is the most valuable thing lost, and the closest to a humanoid.
- **The character.** A duck with personality, already assembled, works as a toy from day one; a DIY chassis does not.
- **Less assembly work.** DIY requires choosing, buying, wiring, and programming.
- **Community and support** around a single platform.

This loss is offset in two ways: the Microduck remains a complementary project ([`microduck.md`](../../earlier-options/microduck.md)), and phase 7 of [`phases.md`](../../platform/historical/phases.md) plans simulation and training in Isaac if a measurable problem appears.

## When to revisit the decision

- If the goal becomes **only a toy or learning locomotion RL**: the Microduck wins.
- If the Microduck ships with a verified **audio path, planning toward destinations, and reliable relocalisation**, a documented Python client or SDK, and these are enabled by default.
- If the learning that matters most is the **learned system 0 / host system 2 split**: in that case, buy it before expanding the DIY.
- If the DIY price **rises notably** (for example, because of the memory market) or the Microduck price falls.
- If, after phases 1 and 2, the DIY **cannot sustain the WiFi link or the compute** and forces variant M or E at a clearly higher cost.

## References

- [Pollen Robotics: Microduck press kit](https://pollen-robotics.com/microduck/press-kit/)
- [Engadget: Microduck pre-order at USD 399](https://www.engadget.com/2245407/huggingface-and-pollen-robotics-opn-pre-orders-for-the-399-microduck/)
- [Microduck code (GitHub)](https://github.com/pollen-robotics/microduck)
- [Microduck: architecture (daemons, intents, safety, remote access)](https://raw.githubusercontent.com/pollen-robotics/microduck/HEAD/docs/design/architecture.md)
- [Microduck: map design (`mapd`, 8×8 ToF, relocalisation)](https://raw.githubusercontent.com/pollen-robotics/microduck/HEAD/docs/design/mapping-design.md)
- [Microduck: roadmap (what works and what is missing)](https://raw.githubusercontent.com/pollen-robotics/microduck/HEAD/docs/project/roadmap.md)
- [NVIDIA and Hugging Face: Microduck in Isaac Lab and Newton](https://huggingface.co/blog/nvidia/microduck-isaac-lab-sim-to-real)
- [`bom.md`](../../platform/historical/bom.md): DIY candidates and variants
