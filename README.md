<h1 align="center">Personal Robotics</h1>

<p align="center">
  <b>A home companion that plays with sounds and phrases, moves around the house and, over time, learns useful context.</b><br>
  An open design for a wheeled mobile base, built from parts and meant for learning the whole system end to end.
</p>

<p align="center">
  <img alt="Status: early build" src="https://img.shields.io/badge/status-early%20build-orange">
  <img alt="Hardware: not validated" src="https://img.shields.io/badge/hardware-not%20validated-lightgrey">
  <img alt="ROS 2 Jazzy" src="https://img.shields.io/badge/ROS%202-Jazzy-22314E">
  <img alt="Local-first AI" src="https://img.shields.io/badge/AI-local--first-2a7f79">
</p>

<p align="center">
  <img src="renders/blender/robot_final.png" alt="Render of the robot: a round base with two wheels, a fabric neck and a head made of two stacked phones" width="780">
</p>

<p align="center"><sub>Render of the current proposal (Blender, <a href="renders/blender/robot_render.py"><code>robot_render.py</code></a>). Dimensions and masses are unvalidated estimates.</sub></p>

## What it is

A small home robot for playing with music, sounds and short phrases in Spanish. The person playing does not need to speak, pick from a menu or use a screen. Play comes first; navigation, voice and memory are added in phases, and no hardware is bought before measuring.

The project is also a learning bench: mechanics, electronics, firmware, ROS 2, Nav2, simulation and conversational agents in one small system, with the same conceptual stack as a humanoid platform.

> **Status (20 Dec 2026).** The head app runs on the reused iPhones (face, camera, microphone, voice) and its acceptance measurements are pending. The base navigates in simulation and the ROS 2 link to a Raspberry Pi is validated over Wi-Fi. No part of the base has been bought; cost and mass figures are estimates. Each document states its own level of confidence.

## Follow the build

Curious how this gets made, not just what it is? The **[build log](docs/log/README.md)** records each milestone in order: what was tried, what was measured, what broke and what came next. The latest entry is [The base navigates in simulation on the Mac](docs/log/2026-12-20-base-simulation.md).

## The face

The head uses two recycled iPhones stacked in landscape: the upper one draws the eyes and carries the camera, microphone and speaker; the lower one, rotated 180°, draws the mouth. The head tilts ±20° and pans ±90° on two servos, with a pan servo inside the body, power cables running through the neck and a frame printed by a service. Expressions are software: seven states (`happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`) rendered by the same script.

<p align="center">
  <img src="renders/blender/robot_expressions.png" alt="Seven head expressions: happy, sad, surprise, sleepy, wink, listening and angry" width="780">
</p>

## Architecture at a glance

```text
Agent (Mac now; mini-PC later)               play · voice · memory · local LLM
        │  Narrow API: go_to(place), say, sound, stop
        ▼
Onboard computer                             ROS 2 Jazzy · drivers · safety gate
        │  USB serial (wired, not WiFi)
        ▼
Microcontroller (ESP32-S3)                   PID · odometry · watchdog · bumper · e-stop
        │
        ▼
Motors + battery + physical cut-off
```

The agent proposes and the controller validates: the model never sends speeds or power to the motors. There are three compute variants (**T** light, **M** Raspberry Pi 5, **E** Jetson) with the same architecture. Details and comparison are in [`custom-base.md`](docs/platform/custom-base.md).

## Roadmap

Each phase has a measurable acceptance criterion and a purchase gate: hardware for the next block is not bought until the gate is met. Details in [`phases.md`](docs/platform/phases.md).

| Phase | Outcome | New hardware |
| :-: | --- | --- |
| 0 | Sound game on the Mac | None |
| 1 | Simulation of the base and the route | None |
| 2 | Physical base with safe stop | Block A |
| 3 | Map and navigation of one route | Block B |
| 4 | Head and voice | Block C |
| 5 | Dock and autonomous charging | Block D |
| 6 | Memory and context | None |
| 7 | Training and manipulation (optional) | GPU and arm |

## Documentation

All content lives in [`docs/`](docs/README.md), organized by type.

| Folder | Content |
| --- | --- |
| [`docs/platform/`](docs/platform/) | What is built and how: [architecture](docs/platform/custom-base.md), [compute topology](docs/platform/compute-topology.md), [phases](docs/platform/phases.md) and [bill of materials](docs/platform/bom.md) |
| [`docs/design/`](docs/design/) | Mechanical and head design: [iPhone head sensors](docs/design/iphone-head-sensors.md), [Android face (alternative)](docs/design/android-face.md), [two-phone head](docs/design/multi-screen-head.md), [head cabling](docs/design/head-cabling.md), [head frame brief](docs/design/head-frame-brief.md), [tip-over stability](docs/design/tip-over-stability.md) and [materials](docs/design/materials.md) |
| [`docs/software/`](docs/software/) | [Head protocol](docs/software/head-protocol.md), [head kiosk runbook](docs/software/head-kiosk-runbook.md) and [onboard learned policy](docs/software/onboard-policy.md) (trained in Isaac, run in ONNX) |
| [`docs/decisions/`](docs/decisions/) | Why each path was chosen: [custom base vs Microduck](docs/decisions/diy-vs-microduck.md) and [PlayBook as a face](docs/decisions/playbook-screen.md) |
| [`docs/earlier-options/`](docs/earlier-options/) | Alternatives assessed before the custom base: [Microduck](docs/earlier-options/microduck.md) and [Rolling](docs/earlier-options/rolling.md) |
| [`docs/log/`](docs/log/README.md) | Build log: dated entries with measurements, photos and failures |
| [`renders/`](renders/) | Blender model and render, expression images and shell studies |

## Principles

1. **Local first.** The basics work without internet, accounts or external services.
2. **The agent proposes; the controller validates.** The model does not control motors or free-form actions.
3. **Physical stop, independent** of the assistant and the network. If anything fails, it stops and does not resume on its own.
4. **Privacy by default.** No recording of audio, video or full conversations. People are added only by opt-in and are easy to delete.
5. **One stimulus, one immediate response.** The sound response does not wait for the model.
6. **Do not buy before measuring.** Every purchase has a gate in [`phases.md`](docs/platform/phases.md).

## Regenerating the renders

Requires [Blender](https://www.blender.org/) (the script is compatible with 3.x–4.x). From `renders/blender`:

```bash
blender -b -P robot_render.py -- --save-blend --expressions   # preview, final render, 7 expressions and robot.blend
blender -b -P robot_render.py -- --expression sad             # expression of the main render
blender -b -P robot_render.py -- --pan 45                     # head panned 45° (-90 to 90)
blender -b -P robot_render.py -- --palette teal --face-style visor   # first colorway and flat face (files get a suffix)
```

The README images (`robot_final.png`, `robot_expressions.png`) are plain files in the repo: after regenerating, commit the new PNGs and GitHub shows them. Nothing updates automatically.

Options and geometry assumptions are in [`multi-screen-head.md`](docs/design/multi-screen-head.md#how-to-render).

## For coding agents

- Read this README and the project document before touching anything.
- Implement only the requested phase; do not jump ahead.
- Do not commit, push or buy hardware without explicit approval.
- Separate what is verified automatically from what needs manual or audible checking.
- Mark deliberate shortcuts and known limits in the document itself.
- Do not store credentials, recordings, photos or personal configuration in Git.
- Before working on the iPhone head app, read `docs/software/dev-environment.local.md` (local and ignored by Git: machines, iOS versions, device state and toolchain rules). If it is missing, ask the author instead of assuming a setup.

## License

[MIT](LICENSE), for code, documentation and renders alike.

## Privacy

This repository contains no personal data, private paths or household data. Use only synthetic data in fixtures and demos.
