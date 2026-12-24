<h1 align="center">Personal Robotics — Quillo</h1>

<p align="center">
  <b>A small home companion for accessible play, sounds and phrases, and a laboratory for Physical AI.</b><br>
  An open design for a wheeled robot with an expressive two-phone face, local safety and distributed intelligence.
</p>

<p align="center">
  <img alt="Status: early build" src="https://img.shields.io/badge/status-early%20build-orange">
  <img alt="Hardware: not validated" src="https://img.shields.io/badge/hardware-not%20validated-lightgrey">
  <img alt="ROS 2 Jazzy" src="https://img.shields.io/badge/ROS%202-Jazzy-22314E">
  <img alt="Local-first AI" src="https://img.shields.io/badge/AI-local--first-2a7f79">
</p>

<p align="center">
  <img src="docs/log/media/2026-12-24-turtle-duo.png" alt="Quillo Turtle Duo concept: two stacked inclined phones, open drive wheels, rear ball caster, green rectangular play button, compliant bumper and separate rear drive cutoff" width="780">
</p>

<p align="center"><sub>Turtle Duo V1 — approved visual concept, not dimensional CAD or validated hardware.<br>
<a href="renders/blender/robot_final.png">Original Blender design</a> · <a href="docs/log/2026-12-24-turtle-duo-redesign.md">Why Quillo was redesigned</a></sub></p>

## What it is

Quillo is a small home robot for playing with music, sounds and short phrases in Spanish. Play comes first. The interaction is designed so that the person playing need not speak, pick from a menu or make precise touchscreen gestures. A large green button provides a simple input, complemented by expressive screens, pictograms and immediate feedback. Reach and ease of use remain to be tested.

The current direction, **Turtle Duo**, replaces the original custom body and powered head with a compact commercial DFRobot Turtle ROB0005 aluminium chassis, two visible drive wheels and a rear ball caster. The two reused iPhones form a fixed, gently inclined face. The design calls for low-mounted electronics, a compliant bumper, proximity sensing, wheel feedback and a separate independent drive cutoff. The exposed wheels and phone mounts must meet physical safety and retention checks. The first version targets bounded autonomous movement on clear hard floors, not whole-home mapping or automatic docking.

Quillo is also an experimental platform for Physical AI: mechanics, electronics, firmware, ROS 2, simulation and conversational agents in one small system. The aim is to study distributed inference across robot, local edge and, optionally, remote edge or cloud, while keeping motion control and safety independent of that infrastructure.

> **Status (24 Dec 2026).** The Turtle Duo visual concept is approved. The two-phone face has been demonstrated, the Raspberry Pi has passed a CPU-only thermal and power check, and ROS 2 message delivery over Wi-Fi has been demonstrated. The original base navigated in simulation; those results do not validate Turtle Duo. The new mechanics, sensing, safety, full runtime and total cost remain open. The accumulated budget is capped at €500; affordability has not yet been confirmed.

## Follow the build

Curious how this gets made, not just what it is? The **[build log](docs/log/README.md)** records each milestone in order: what was tried, what was measured, what broke and what came next. The latest entry is [From the custom base to Turtle Duo](docs/log/2026-12-24-turtle-duo-redesign.md).

## The face

Two recycled landscape iPhones act as one face: eyes on the upper screen and a mouth on the lower one. Both have front cameras, and the proposed fixed inclinations (15° and 30° back from vertical, respectively) are intended to give them complementary views. Actual camera coverage, the device roles for audio and cameras, and the brackets have yet to be verified.

Expressions are software, not mechanical joints. The original seven expressions (`happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`) illustrate the approach that Turtle Duo carries forward.

<p align="center">
  <img src="renders/blender/robot_expressions.png" alt="Seven expressions rendered on the original two-phone face: happy, sad, surprise, sleepy, wink, listening and angry" width="780">
</p>

*Expression study from the original Blender design; the new physical mounts and visual styling are still being developed.*

## Architecture at a glance

```text
Optional remote edge / cloud                 pluggable inference services
        ↕
Local edge host (Mac)                        speech · vision · LLM · planning · memory
        │  Narrow API: bounded goal, say, sound, stop
        ↕
Onboard Raspberry Pi 4                      lean ROS 2 Jazzy · action gate · diagnostics
        │  USB serial (wired, not Wi-Fi)
        ▼
Microcontroller (ESP32-S3)                   wheel control · feedback · watchdog · bumper
        │
        ▼
Motors + battery + independent physical drive cutoff

Two iPhones ↔ face/game and audio/video services (separate interaction path)
```

This is the proposed Turtle Duo runtime split, not an integrated system already running. The agent proposes and the controller validates: the model never sends raw motor speeds or power. ROS 2 stays in the runtime; the resource-intensive inference runs offboard. The local safety boundary must work regardless of ROS 2 or network availability. Nav2, SLAM and a lidar are not required for V1; richer perception or navigation can be explored later.

The earlier [compute topology](docs/platform/compute-topology.md) and [Wi-Fi link milestone](docs/log/2026-12-16-ros2-wifi-link.md) provide a starting point for experiments with placement, latency, jitter, throughput and failure behaviour. The new system must be benchmarked on its own.

## Roadmap

Each stage has a measurable acceptance criterion and a purchase gate. The following is the revised direction for Turtle Duo, pending detailed engineering; the [original phased plan](docs/platform/phases.md) remains a historical reference.

| Stage | Outcome / gate |
| --- | --- |
| Concept and engineering | Measure phones and camera coverage; validate chassis fit, stability and interaction mock-up; design and re-cost the assembly |
| Drive and power | Bench-test drive feedback, power, protection and independent cutoff with restrained hardware |
| Mechanical integration | Verify phone retention, bumper coverage, reachable gaps and stability before using the real phones |
| Local autonomy and fault handling | Demonstrate bounded movement, obstacle stop and help request; reject stale commands and prevent unintended restarts in supervised tests |
| Accessible play | Validate the button, sound, face and interaction while parked |
| Distributed Physical AI | Integrate ROS 2 and the edge host; benchmark inference placement, link degradation and combined workload |
| Supervised demonstration | Verify the combined behaviour, operating limits and accumulated cost before user-adjacent autonomous movement |

## Documentation

All content lives in [`docs/`](docs/README.md), organized by type. The [Turtle Duo redesign entry](docs/log/2026-12-24-turtle-duo-redesign.md) describes the current concept. Many of the technical documents below predate the redesign and still describe the original custom base, moving head, lidar and purchase phases. They remain useful design and test records, not specifications or a validated BOM for Turtle Duo.

| Folder | Content |
| --- | --- |
| [`docs/platform/`](docs/platform/) | Earlier platform design and technical references: [architecture](docs/platform/custom-base.md), [compute topology](docs/platform/compute-topology.md), [phases](docs/platform/phases.md) and [bill of materials](docs/platform/bom.md) |
| [`docs/design/`](docs/design/) | Earlier mechanical and head design: [iPhone head sensors](docs/design/iphone-head-sensors.md), [Android face (alternative)](docs/design/android-face.md), [two-phone head](docs/design/multi-screen-head.md), [head cabling](docs/design/head-cabling.md), [head frame brief](docs/design/head-frame-brief.md), [tip-over stability](docs/design/tip-over-stability.md) and [materials](docs/design/materials.md) |
| [`docs/software/`](docs/software/) | [Head protocol](docs/software/head-protocol.md), [head kiosk runbook](docs/software/head-kiosk-runbook.md) and [onboard learned policy](docs/software/onboard-policy.md) (trained in Isaac, run in ONNX) |
| [`docs/decisions/`](docs/decisions/) | Why each path was chosen: [custom base vs Microduck](docs/decisions/diy-vs-microduck.md) and [PlayBook as a face](docs/decisions/playbook-screen.md) |
| [`docs/earlier-options/`](docs/earlier-options/) | Alternatives assessed before the custom base: [Microduck](docs/earlier-options/microduck.md) and [Rolling](docs/earlier-options/rolling.md) |
| [`docs/log/`](docs/log/README.md) | Build log: dated entries with measurements, photos and failures |
| [`renders/`](renders/) | Original Blender model and render, expression images and shell studies |

## Principles

1. **Local first.** Basic interaction is intended to work without internet, accounts or external services; remote inference is optional.
2. **The agent proposes; the controller validates.** The model does not control motors or free-form actions.
3. **Physical drive stop, independent** of the assistant and the network. Motion faults must stop the drive; restoration of the link or power must not restart it. Manual rearm and a fresh authorized goal are required.
4. **Privacy by default.** No recording of audio, video or full conversations. People are added only by opt-in and are easy to delete.
5. **One stimulus, one immediate response.** The sound response does not wait for the model.
6. **Do not buy before measuring.** Every purchase has a gate, and the complete design must stay within the €500 accumulated cap without compromising safety.

## Regenerating the original Blender renders

The commands below regenerate the historical custom-body design, not the Turtle Duo concept. Requires [Blender](https://www.blender.org/) (the script is compatible with 3.x–4.x). From `renders/blender`:

```bash
blender -b -P robot_render.py -- --save-blend --expressions   # preview, final render, 7 expressions and robot.blend
blender -b -P robot_render.py -- --expression sad             # expression of the main render
blender -b -P robot_render.py -- --pan 45                     # head panned 45° (-90 to 90)
blender -b -P robot_render.py -- --palette teal --face-style visor   # first colorway and flat face (files get a suffix)
```

The original `robot_final.png` and `robot_expressions.png` are plain files in the repository. The Turtle Duo concept is a separate generated illustration kept with the redesign log, not an output of the Blender script. Nothing updates automatically.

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
