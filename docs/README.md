# Documentation

## TL;DR

Start here for the current technical baseline, safety, roadmap and architecture; archived designs and dated evidence are explicitly separated from current specifications.

[Project overview](../README.md) · [Learning guide](guide/README.md) · [Build log](log/README.md) · [Current reference](#current) · [Historical archive](#historical--platform-and-decisions) · [Experimental evidence](#evidence)

**Current direction — Quillo Turtle Duo V1 (status reviewed 30 December 2026; including the 30 December E2 readiness diagnostic).** Concept approved; Rev A detail engineering, conditional commercial analysis and distributed architecture design are complete. The public references below consolidate the current design without requiring private documentation. Actual kit fit, circuit release, phone health/runtime, budget and all assembled-robot acceptance remain open. No purchase/return or construction release. Approved constraints prevail over incompatible historic assumptions; new engineering and interface targets remain proposed until qualified. **A is accepted only for the isolated E1 reference profile and supported synthetic forward subset under clock-a2. B remains OPEN / NO-GO; C and D remain OPEN.** See the [roadmap](platform/turtle-duo-roadmap.md) for gate ownership and the dated evidence below for results; these are not assembled-robot acceptance.

The required runtime design uses ROS 2 Jazzy and Zenoh on the Pi, a local bounded classical controller and gate, wired ESP control and independent hardware vetoes. Actual hardware, firmware and deployed runtime still require qualification. Edge intelligence is optional to the safety path, but a live local edge authorization permit is required for V1 movement. Remote inference has no motion authority. A motion fault requires a stop, deliberate manual rearm and a fresh authorized goal. No automatic resume.

## Classification

- **Current:** current design baseline, proposed/calculated requirements or existing reusable component documentation. Read the status of each claim; complete design does not establish physical acceptance. See the [status vocabulary](platform/turtle-duo.md#status-vocabulary).
- **Historical:** superseded designs, decisions, proposed requirements and procurement gates. Read for context, not instructions.
- **Evidence:** dated results, simulations, measurements and build-log entries; preserve their conditions, failures and limitations. They do not validate the new geometry or safety policy.

Mixed documents are classified by their primary purpose; historical proposals can contain preserved evidence. Private notes and local generated outputs are intentionally not linked from this public index.

## Current

| Document | Scope |
| --- | --- |
| [Main README](../README.md) · [Agent instructions](../AGENTS.md) | Overview and development constraints |
| [Technical baseline](platform/turtle-duo.md) | Approved scope and conditional Rev A physical design; status vocabulary |
| [Rev A layout](design/layout.svg) · [electrical](design/electrical.svg) · [mass inputs](design/masses.csv) · [calculator](design/check_layout.py) · [drawing generator](design/draw_layout.py) | Proposed/calculated geometry and functional nets, including conditional parked AV charging; not schematic release |
| [Technical BOM](platform/turtle-duo-bom.md) | Current functional candidate parts, no procurement data or approval |
| [Safety and verification matrix](platform/turtle-duo-safety.md) | Local independent authority, traceability and pending acceptance |
| [Distributed architecture](software/turtle-duo-distributed-architecture.md) · [ROS 2 contracts](software/turtle-duo-ros2-contracts.md) | System design and contracts; accepted isolated E1 reference semantics and partial disconnected E2 Pi/edge implementation, no accepted production or physical runtime |
| [Deployment](software/diagrams/deployment.md) · [Authorization](software/diagrams/motion-authorization.md) · [Inference dispatch](software/diagrams/inference-dispatch.md) | Current GitHub Mermaid views |
| [Execution roadmap](platform/turtle-duo-roadmap.md) · [Inference experiments](software/turtle-duo-inference-experiments.md) | Explicitly approved A–D acceptance gates (27 Dec); disconnected preparation can overlap E1, no physical release |
| [Phase 2 contract lab results](software/turtle-duo-phase2-results.md) · [Lab runbook](../apps/turtle-duo-contract-lab/README.md) | A PASS / ACCEPTED for the isolated reference profile under explicitly approved clock-a2: new clock routes 6/6, affected native 52/52, Linux 7/7 and retained Jazzy 13/13 PASS. B/C/D open; historical ordering FAILs and full matrix 251/260 unchanged |
| [Focused E1 engineering review](software/turtle-duo-e1-engineering-review.md) | Dispatch/cutoff root causes, deterministic versus physical timing, security phase allocation and historical NO-GO under then-mandatory process gate |
| [Independent E1 review](software/turtle-duo-e1-independent-review.md) | Historical evidence assessment and IR-S1–S4 findings; allocation subsequently approved in [R12](platform/turtle-duo-review.md#r12-acceptance-gate-realignment--owner-approved-27-dec-2026), subsequent corrections/integration in the Phase 2 results |
| [Phase 3 / E2 runtime lab results](software/turtle-duo-e2-results.md) · [Disconnected measurement kit](../apps/turtle-duo-e2-lab/README.md) | Matched host/Pi preflight and retained disconnected bench campaign; B remains OPEN / NO-GO |
| [E2 qualification by flow](software/turtle-duo-e2-flow-review.md) | E2-FLOW-1 adopted prospectively; separate inference task quality, actual motion permits and link characterization; qualification pending; E1/safety and historical FAILs unchanged |
| [Directed E2 flow validation](software/turtle-duo-e2-flow-results.md) · [Registered W0 fixture](software/turtle-duo-e2-flow-w0-native-profile.json) | Scoped synthetic F4 service/F6 provenance results; later typed authority work is recorded separately below. No production model or B motion qualification |
| [E2 typed authority and disconnected stub](software/turtle-duo-e2-authority-integration.md) · [Registered directed profile](software/turtle-duo-e2-authority-profile.json) | E2-only F0–F3 implementation, directed cases and v10 timing and 30 December readiness diagnostics; distributed availability remains unqualified, local short controls are scoped evidence, F3 remains unqualified and B OPEN / NO-GO. Historical and corrected analysis verdicts retained |
| [E1 reference integration profile](software/turtle-duo-e1-profile.md) | Tested software encoding, pairing, credentials and virtual IPC/serial profile; production trust boundaries unverified |
| [Consolidation review](platform/turtle-duo-review.md) | Conflicts, unresolved decisions and release blockers |
| [Head protocol](software/head-protocol.md) · [JSON Schema](software/head-protocol.schema.json) | Existing app/bridge contract; phone roles and deployment to be revisited |
| [Head app](../apps/head/HeadApp/README.md) · [HeadCore](../apps/head/HeadCore/README.md) · [HeadFace](../apps/head/HeadFace/README.md) | Existing iOS app, codec/state machine and face rendering |
| [HeadAudio](../apps/head/HeadAudio/README.md) · [HeadPerception](../apps/head/HeadPerception/README.md) · [HeadTransport](../apps/head/HeadTransport/README.md) | Audio, perception and communication components |
| [Head bridge](../apps/head-bridge/README.md) · [Conformance corpus](../apps/head/conformance/README.md) | Existing bridge, simulator and protocol fixtures |
| [ROS 2 link tools](../apps/ros2-link/README.md) | Reusable link measurement and replay tools |
| [H1 measurement procedure](software/head-h1-measurement.md) | Bench measurement method, not final mounted acceptance |

## Historical — platform and decisions

| Document | Retained context |
| --- | --- |
| [Custom base](platform/historical/custom-base.md) · [Compute topology and diagram](platform/historical/compute-topology.md) | Earlier custom chassis, compute variants and deployment; not the current runtime contract |
| [BOM](platform/historical/bom.md) · [Phases](platform/historical/phases.md) | Original candidate parts and purchase/phase gates; no current Turtle Duo pricing |
| [Drive torque](platform/historical/drive-torque.md) · [Route survey](platform/historical/home-route-survey.md) | Earlier wheels, route and rug assumptions; transferable measurement methods |
| [Command freshness](platform/historical/command-freshness.md) | Earlier option B and experimental comparison; automatic bounded resume is explicitly superseded |
| [Phase 1 to phase 2](platform/historical/phase1-to-phase2.md) | Former transition and purchase gate, with retained simulation evidence |
| [DIY vs Microduck](decisions/historical/diy-vs-microduck.md) · [Wider dock zone](decisions/historical/wider-dock-zone.md) · [PlayBook screen](decisions/historical/playbook-screen.md) | Previous platform, dock and display decisions |
| [Earlier Microduck](earlier-options/microduck.md) · [Rolling](earlier-options/rolling.md) | Initial concepts |
| [Onboard learned policy](software/onboard-policy.md) · [System prompt](software/quillo-system-prompt.md) | Earlier learning/docking and interaction proposals |
| [Kiosk runbook](software/head-kiosk-runbook.md) | Prior integration procedure requiring revalidation |
| [Original Phase 1 task brief](../apps/sim-env/PHASE1-PROMPT.md) | Completed historical instructions, not a new task |

The [23 December custom-base scope decision](decisions/historical/v1-scope.md) is historical and superseded. Its “first version” is not the Turtle Duo V1 baseline.

## Historical — mechanical and visual design

| Document | Retained context |
| --- | --- |
| [Two-phone head](design/historical/multi-screen-head.md) · [Head frame](design/historical/head-frame-brief.md) · [Head cabling](design/historical/head-cabling.md) | Superseded moving head, mounts and wiring |
| [iPhone sensors](design/historical/iphone-head-sensors.md) · [Android face](design/historical/android-face.md) | Earlier camera/audio roles, phone integration and alternative |
| [Tip-over stability](design/historical/tip-over-stability.md) · [Materials](design/historical/materials.md) | Original geometry, stability method and construction |
| [Original Blender renders](../renders/README.md) · [Shell studies](../renders/) | Original visual design, not Turtle Duo CAD |

## Evidence

| Document | What was recorded |
| --- | --- |
| [Two-phone face](log/2026-12-14-two-phone-face.md) | Physical bench demonstration |
| [Pi thermal/power check](log/2026-12-15-pi-case-power.md) | CPU-only thermal and power baseline |
| [ROS 2 Wi-Fi milestone](log/2026-12-16-ros2-wifi-link.md) · [Wi-Fi measurements](platform/wifi-network.md) | Message delivery, latency, jitter, and failure investigation |
| [E2 communication root cause analysis](software/turtle-duo-e2-root-cause-analysis.md) · [Diagnostic aggregates](software/turtle-duo-e2-rca-bench-20261228.json) | Retained Wi-Fi/local and Pi-Ethernet diagnostic windows, queue/burst and clock findings, confounders and teardown defects; B remains OPEN / NO-GO |
| [Simulation milestone](log/2026-12-20-base-simulation.md) · [Simulation environment](../apps/sim-env/README.md) · [Phase 1 record](../apps/sim-env/phase1/README.md) | Original model, link replay, watchdog, navigation, CPU and command freshness experiments |
| [Synthetic narrow-route results](../apps/sim-env/phase1/NARROW_RESULTS.md) | All attempts and limitations; no validated narrow-route configuration |
| [Toolchain spike](software/toolchain-spike.md) · [H1 results](software/head-h1-results.md) | Development tool and head bench evidence |
| [Turtle Duo redesign](log/2026-12-24-turtle-duo-redesign.md) | Transition from original design to current concept |

The [original lidar mounting experiment](../apps/sim-env/phase1/LIDAR_MOUNT_RESULTS.md) is retained evidence, not a Turtle Duo sensing requirement. [Visual SLAM/Nav2 E13](software/turtle-duo-inference-experiments.md#9-e13-post-v1-visual-slam-and-nav2) is separate post-V1 research; V1 does not require the original lidar, IMU, dock or automatic recovery.

**Availability of linked resources:** this index describes the local repository, including prepared or untracked additions. Local readability does not establish that a resource is published. Any later authorized publication must include the reviewed link targets without silently staging other tasks' changes.

These experiments provide methods and baselines for industrial Physical AI questions such as inference placement, end-to-end latency and tail jitter, network degradation, throughput, compute load, and separation of deterministic control from inference. Repeat tests on Turtle Duo before drawing conclusions about its performance, safety or cost.
