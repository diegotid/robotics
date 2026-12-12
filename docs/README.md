# Documentation

Index of the project documents, grouped by type. For the overview, go back to the [main README](../README.md).

## Platform

| Document | Content |
| --- | --- |
| [`custom-base.md`](platform/custom-base.md) | Wheeled mobile platform built from parts: architecture, compute variants and safety |
| [`phases.md`](platform/phases.md) | Roadmap with acceptance criteria and purchase gates |
| [`bom.md`](platform/bom.md) | Bill of materials by block (no prices), three compute variants and pending checks |

## Design

| Document | Content |
| --- | --- |
| [`android-face.md`](design/android-face.md) | Robot face with a recycled Android: split of functions, kiosk mode, power and minimal test |
| [`multi-screen-head.md`](design/multi-screen-head.md) | Three-screen head: geometry, mass and centre of mass, neck, wiring, expressions and how to render |
| [`tip-over-stability.md`](design/tip-over-stability.md) | Forward tip-over stability: drive axle, battery, deceleration limits, bumper and tilt test |
| [`iphone-head-sensors.md`](design/iphone-head-sensors.md) | iPhone 7 and 6s as eyes, ears and voice: roles, video and audio pipelines, latency, power, iOS setup, calibration, app–robot API and phases |
| [`materials.md`](design/materials.md) | Material and origin (purchased, printed, built) of each part in the render |

## Software

| Document | Content |
| --- | --- |
| [`head-protocol.md`](software/head-protocol.md) | Head protocol v1 between the iPhone app and `head_bridge`: transport, messages, units, timeouts, errors and versioning, with its [JSON Schema](software/head-protocol.schema.json) |
| [`onboard-policy.md`](software/onboard-policy.md) | Onboard learned policy (system 0): obstacle avoidance and image-based dock approach, trained in Isaac and run in ONNX |

## Decisions

| Document | Content |
| --- | --- |
| [`diy-vs-microduck.md`](decisions/diy-vs-microduck.md) | Why the main platform is the custom base and not the Microduck, what is given up and when to revisit the decision |
| [`playbook-screen.md`](decisions/playbook-screen.md) | Assessment of the BlackBerry PlayBook as the robot face |

## Earlier options

Alternatives assessed before settling on the custom base. Kept for reference; they are no longer the main path.

| Document | Content |
| --- | --- |
| [`microduck.md`](earlier-options/microduck.md) | Local sound-play agent and adaptation of the Pollen Robotics Microduck without changing its gait |
| [`rolling.md`](earlier-options/rolling.md) | "Wheeled Duck": small robot for sound play, first milestone on the Mac |
