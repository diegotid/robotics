<h1 align="center">Personal Robotics — Quillo</h1>

<p align="center">
  <b>A small home companion for accessible play, sounds and phrases, and a laboratory for Physical AI.</b><br>
  An open design for a wheeled robot with an expressive two-phone face, local safety and distributed intelligence.
</p>

<p align="center">
  <b><a href="docs/guide/README.md">Understand Quillo — Read the guide</a></b><br>
  Learn how Turtle Duo works, from mechanics and power to Physical AI and safety.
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

<p align="center"><sub>Turtle Duo V1 — approved visual concept, not dimensional CAD or validated hardware.<br>Sensor count/placement, safeguards and power/control connections follow the Rev A references, not this illustration.<br>
<a href="renders/blender/robot_final.png">Original Blender design</a> · <a href="docs/log/2026-12-24-turtle-duo-redesign.md">Why Quillo was redesigned</a></sub></p>

## TL;DR

Quillo is a small wheeled companion for accessible play and distributed Physical AI experiments. Turtle Duo must fit a €500 accumulated-cost cap; its complete commercial reference remains conditional and over cap. A is accepted only for an isolated software profile; runtime availability B, physical timing C and robot integration D remain open.

## What it is

Quillo is a small home robot for playing with music, sounds and short phrases in Spanish. Play comes first. The interaction is designed so that the person playing need not speak, pick from a menu or make precise touchscreen gestures. A large green button provides a simple input, complemented by expressive screens, pictograms and immediate feedback. Reach and ease of use remain to be tested.

The current direction, **Turtle Duo**, replaces the original custom body and powered head with a compact commercial DFRobot Turtle ROB0005 aluminium chassis, two visible drive wheels and a rear ball caster. The two reused iPhones form a fixed, gently inclined face. The design calls for low-mounted electronics, a compliant bumper, proximity sensing, wheel feedback and a separate independent drive cutoff. The exposed wheels and phone mounts must meet physical safety and retention checks. The first version targets bounded autonomous movement on clear hard floors, not whole-home mapping or automatic docking.

Quillo is also an experimental platform for Physical AI: mechanics, electronics, firmware, ROS 2, simulation and conversational agents in one small system. The aim is to study distributed inference across robot, local edge and, optionally, remote edge or cloud, while keeping motion control and safety independent of that infrastructure. These experiments address placement, latency, jitter, throughput and failure behaviour relevant to industrial Physical AI applications, without implying industrial validation.

> **Status reviewed 30 Dec 2026 (including the 30 Dec E2 readiness diagnostic).** The Turtle Duo concept is approved; Rev A engineering, the conditional economic analysis and the distributed architecture are documented designs, with physical qualification and budget closure still pending. **[A is PASS / ACCEPTED](docs/software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) only for the isolated E1 software reference profile and supported synthetic forward subset**, after the approved clock-a2 decision and directed validation. **B remains OPEN / NO-GO; C and D remain OPEN.** [E2 typed Pi/edge integration and timing diagnostics](docs/software/turtle-duo-e2-authority-integration.md) have executed with disconnected numeric stubs; sustained distributed availability, production trust/recovery and causal F3 qualification are incomplete. Historical FAILs retain their original criteria and results. No assembled Turtle Duo safety or movement test has passed, and no purchase, construction or physical release follows from software acceptance. The applicable engineering, safety and €500 accumulated-cost gates remain mandatory.

## Follow the build

Curious how this gets made, not just what it is? The **[build log](docs/log/README.md)** records each milestone in order: what was tried, what was measured, what broke and what came next. The latest entry is [From the custom base to Turtle Duo](docs/log/2026-12-24-turtle-duo-redesign.md).

## The face

Two recycled landscape iPhones act as one face: eyes on the upper screen and a mouth on the lower one. Both have front cameras, with fixed nominal inclinations (15° upper and 30° lower back from vertical). The app currently supports eyes-role camera metadata; lower camera and actual coverage require adaptation and measurement. The braced supports remain unvalidated.

Expressions are software, not mechanical joints. The original seven expressions (`happy`, `sad`, `surprise`, `sleepy`, `wink`, `listening`, `angry`) illustrate the approach that Turtle Duo carries forward.

<p align="center">
  <img src="renders/blender/robot_expressions.png" alt="Seven expressions rendered on the original two-phone face: happy, sad, surprise, sleepy, wink, listening and angry" width="780">
</p>

*Expression study from the original Blender design; the new physical mounts and visual styling are still being developed.*

## Architecture at a glance

```text
Optional remote edge / cloud          authenticated inference only
               ↕
Local edge host                       AV · speech · vision · planning · session memory
               │ typed goal + live caregiver authorization; no raw actuator command
               ↕
Raspberry Pi 4                        lean ROS 2 Jazzy · reactive controller · motion gate
               │ exclusive wired USB serial
               ▼
ESP32-S3                              local wheel feedback · proximity · watchdog
               │ independently gated
               ▼
Motors + independent physical drive cutoff / manual ARM latch

Two iPhones ↔ local edge              eyes/mouth · local cues · camera metadata / audio
```

The proposed runtime separates intelligence from authority: the Pi executes a bounded local classical primitive, the ESP validates local conditions, and independent hardware can cut traction regardless of Wi-Fi, ROS or inference. Motion requires physical ARM, a fresh authorized goal and a live edge permit. Communication restoration never restarts motion. Existing phone batteries are retained; permanently attached Lightning leads and Pi-managed, independently switched parked charging are the conditional power design, not a released circuit. V1 uses bounded reactive primitives; lidar, SLAM, Nav2 and cloud are not delivery requirements. [E13 visual SLAM and Nav2](docs/software/turtle-duo-inference-experiments.md#9-e13-post-v1-visual-slam-and-nav2) is retained as separately gated post-V1 research with existing cameras, not a reinstatement of the old lidar pipeline.

Read the [distributed architecture](docs/software/turtle-duo-distributed-architecture.md) for the full design.

### Technical diagrams

| Physical design | Software and control |
| --- | --- |
| [Dimensioned mechanical layout (SVG)](docs/design/layout.svg) | [Deployment and trust boundaries](docs/software/diagrams/deployment.md) |
| [Functional electrical diagram and parked charging (SVG)](docs/design/electrical.svg) | [Motion authorization and recovery](docs/software/diagrams/motion-authorization.md) |
| | [Inference dispatch](docs/software/diagrams/inference-dispatch.md) |

The mechanical and electrical diagrams describe the proposed Rev A design; they are not manufacturing or wiring-release drawings.

## Roadmap

The [current execution roadmap](docs/platform/turtle-duo-roadmap.md) defines dependencies, measurable acceptance gates and my explicit authorization. A is accepted only for its isolated reference scope; B, C and D remain independent and open. Separately authorized Phase 0, disconnected E2 and parked audiovisual preparation can progress within their respective gates. Later phases require commercial/electrical qualification, unpowered mechanical checks and restrained fault tests before supervised floor movement. Distributed inference experiments do not authorize motion. No purchases or real motion are authorized by documentation.

## Documentation

Use the [documentation index](docs/README.md) to find engineering references, experiments and historical records.

| Current reference | Scope |
| --- | --- |
| [Turtle Duo technical baseline](docs/platform/turtle-duo.md) | Approved scope, Rev A mechanics, power, perception and integration status |
| [Technical BOM](docs/platform/turtle-duo-bom.md) · [Safety requirements](docs/platform/turtle-duo-safety.md) | Candidate components, local authority and verification matrix |
| [Architecture](docs/software/turtle-duo-distributed-architecture.md) · [ROS 2 contracts](docs/software/turtle-duo-ros2-contracts.md) | Proposed nodes, protocols, authority, fault handling and interfaces |
| [Roadmap](docs/platform/turtle-duo-roadmap.md) · [Inference experiments](docs/software/turtle-duo-inference-experiments.md) · [Open decisions](docs/platform/turtle-duo-review.md) | Measurable phase gates, research plan and unresolved decisions |

**Historical:** [original custom chassis](docs/platform/historical/custom-base.md), [BOM](docs/platform/historical/bom.md), [compute topology](docs/platform/historical/compute-topology.md) and [old roadmap](docs/platform/historical/phases.md). The [command freshness study](docs/platform/historical/command-freshness.md) preserves earlier experiments; automatic bounded resume is superseded.

**Evidence:** [build log](docs/log/README.md), [simulation record](apps/sim-env/phase1/README.md), [narrow-route results](apps/sim-env/phase1/NARROW_RESULTS.md), [Pi measurements](docs/log/2026-12-15-pi-case-power.md), [Wi-Fi measurements](docs/platform/wifi-network.md), [H1 bench results](docs/software/head-h1-results.md). Preserve their conditions and limitations; no earlier test is acceptance of the changed robot.

## Principles

1. **Local first.** Basic interaction is intended to work without internet, accounts or cloud services. Resource-intensive inference is offboard on the local edge host; remote edge and cloud services are optional.
2. **The agent proposes; the controller validates.** The model does not control motors or free-form actions.
3. **Physical drive stop, independent** of the assistant and the network. Motion faults must stop the drive; restoration of the link or power must not restart it. Manual rearm and a fresh authorized goal are required.
4. **Privacy by default.** No recording of audio, video or full conversations. Camera/mic sessions are scoped; no persistent face identification in V1.
5. **One stimulus, one immediate response.** Target immediate local feedback without waiting for the model; the physical green-input path and offline fallback still require validation.
6. **Do not buy before measuring.** Every purchase has a gate, and the complete design must stay within the €500 accumulated cap without compromising safety.

## Regenerating the original Blender renders

The commands below regenerate the historical custom-body design, not the Turtle Duo concept. Requires [Blender](https://www.blender.org/) (the script is compatible with 3.x–4.x). From `renders/blender`:

```bash
blender -b -P robot_render.py -- --save-blend --expressions   # preview, final render, 7 expressions and robot.blend
blender -b -P robot_render.py -- --expression sad             # expression of the main render
blender -b -P robot_render.py -- --pan 45                     # head panned 45° (-90 to 90)
blender -b -P robot_render.py -- --palette teal --face-style visor   # first colorway and flat face (files get a suffix)
```

The original `robot_final.png` and `robot_expressions.png` are plain files in the repository. The Turtle Duo concept is a separate generated illustration kept with the redesign log, not an output of the Blender script. The generator now strips PNG source-file text stamps without changing image pixels. Review saved Blender scene metadata separately before publication; see the [historical visual archive](renders/README.md). Nothing updates automatically.

Options and geometry assumptions are in [`multi-screen-head.md`](docs/design/historical/multi-screen-head.md#how-to-render).

## For coding agents

- Read [AGENTS.md](AGENTS.md), the [documentation index](docs/README.md) and the current [Turtle Duo technical baseline](docs/platform/turtle-duo.md). Historical and Evidence documents are not implementation instructions; ask me for private measurements or commercial data only when needed.
- Implement only the requested phase; do not jump ahead.
- Do not commit, push or buy hardware without explicit approval.
- Separate what is verified automatically from what needs manual or audible checking.
- Mark deliberate shortcuts and known limits in the document itself.
- Do not store credentials, recordings, photos or personal configuration in Git.
- Before working on the iPhone head app, consult my private development setup note (machines, iOS versions, device state and toolchain rules). If it is missing, ask me instead of assuming a setup.

## License

[MIT](LICENSE), for code, documentation and renders alike.

## Privacy

Keep personal, professional and identifying household information out of public files and Git. Use only synthetic data in fixtures and demos. Keep private setup, route, order and engineering notes outside the public index; review each proposed publication separately.
