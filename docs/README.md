# Documentation

Index of the project documents, grouped by type. For the overview, go back to the [main README](../README.md).

## Platform

| Document | Content |
| --- | --- |
| [`custom-base.md`](platform/custom-base.md) | Wheeled mobile platform built from parts: architecture, compute variants and safety |
| [`phases.md`](platform/phases.md) | Roadmap with acceptance criteria and purchase gates |
| [`drive-torque.md`](platform/drive-torque.md) | First torque estimate for the drive and the caster: rug edges, rolling resistance, traction and decision rules for the survey |
| [`bom.md`](platform/bom.md) | Bill of materials by block (no prices), three compute variants and pending checks |
| [`compute-topology.md`](platform/compute-topology.md) | Where each function runs (ESP32, SBC, iPhones, host, iMac, internet), flows between nodes, protocols and failure behaviour, with a [diagram](platform/compute-topology.svg) |
| [`wifi-network.md`](platform/wifi-network.md) | Wi-Fi latency spikes between the Mac and the Pi: cause (AWDL), measurements, workaround and checklist for the dedicated robot network |
| [`command-freshness.md`](platform/command-freshness.md) | Draft policy for rejecting old velocity commands after a Wi-Fi outage, with the resume options and how to test them in the simulation |
| [`phase1-to-phase2.md`](platform/phase1-to-phase2.md) | Phase 1 results against its acceptance criterion, the two closing checks, what is deferred to the robot, what to measure there and the block A purchase gate |
| [`home-route-survey.md`](platform/home-route-survey.md) | Procedure and template for measuring the home route (thresholds, widths, drops, floors, Wi-Fi) before buying block A |

## Design

| Document | Content |
| --- | --- |
| [`android-face.md`](design/android-face.md) | Robot face with a recycled Android: split of functions, kiosk mode, power and minimal test |
| [`multi-screen-head.md`](design/multi-screen-head.md) | Two-phone head (two landscape iPhones stacked, mouth on the lower one): decision record, geometry, mass and centre of mass, tilt and pan, neck, wiring, expressions and how to render |
| [`head-cabling.md`](design/head-cabling.md) | Head cabling: Lightning cables, strain relief, service loops for tilt and pan, detachable connector, servo wiring, data-over-charging risk and tests |
| [`head-frame-brief.md`](design/head-frame-brief.md) | Brief for the 3D-printed head frame: parts, phone slots and rails, interfaces, tolerances, assembly, tests and deliverables |
| [`tip-over-stability.md`](design/tip-over-stability.md) | Forward tip-over stability: drive axle, battery, deceleration limits, bumper and tilt test |
| [`iphone-head-sensors.md`](design/iphone-head-sensors.md) | iPhone 7 and 6s as eyes, ears, voice and mouth: roles, video and audio pipelines, latency, power, iOS setup, calibration, app–robot API and phases |
| [`materials.md`](design/materials.md) | Material and origin (purchased, printed, built) of each part in the render |

## Software

| Document | Content |
| --- | --- |
| [`head-protocol.md`](software/head-protocol.md) | Head protocol v1 between the iPhone app and `head_bridge`: transport, messages, units, timeouts, errors and versioning, with its [JSON Schema](software/head-protocol.schema.json) |
| [`toolchain-spike.md`](software/toolchain-spike.md) | Test of whether the MacBook Pro alone can build and debug the head app for iOS 15: three paths, a throwaway app, pass criterion and results table |
| [`apps/head`](../apps/head/HeadCore/README.md) and [`apps/head-bridge`](../apps/head-bridge/README.md) | Code of the head protocol: Swift packages `HeadCore` (codec, clock, session state machine) and [`HeadTransport`](../apps/head/HeadTransport/README.md) (WebSocket server, Bonjour, session glue), Python `head_bridge` (client and phone simulator) and the shared [conformance corpus](../apps/head/conformance/README.md) |
| [`head-kiosk-runbook.md`](software/head-kiosk-runbook.md) | Kiosk runbook for the head iPhones: supervision, Single App Mode, maintenance windows, recovery and yearly renewal |
| [`quillo-system-prompt.md`](software/quillo-system-prompt.md) | System message of the language model: who Quillo is, what it is for, what it cannot do yet, and how to keep it stable for the prompt cache |
| [`onboard-policy.md`](software/onboard-policy.md) | Onboard learned policy (system 0): obstacle avoidance and image-based dock approach, trained in Isaac and run in ONNX |

## Build log

| Document | Content |
| --- | --- |
| [`log/`](log/README.md) | Dated record of measurements, builds and failures, one entry per milestone |

## Decisions

| Document | Content |
| --- | --- |
| [`diy-vs-microduck.md`](decisions/diy-vs-microduck.md) | Why the main platform is the custom base and not the Microduck, what is given up and when to revisit the decision |
| [`wider-dock-zone.md`](decisions/wider-dock-zone.md) | The charging zone goes in a place wider than the 40 cm point of the survey: targets for the new spot, what it changes and when to revisit |
| [`playbook-screen.md`](decisions/playbook-screen.md) | Assessment of the BlackBerry PlayBook as the robot face |

## Earlier options

Alternatives assessed before settling on the custom base. Kept for reference; they are no longer the main path.

| Document | Content |
| --- | --- |
| [`microduck.md`](earlier-options/microduck.md) | Local sound-play agent and adaptation of the Pollen Robotics Microduck without changing its gait |
| [`rolling.md`](earlier-options/rolling.md) | "Wheeled Duck": small robot for sound play, first milestone on the Mac |
