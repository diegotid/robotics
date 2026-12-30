# Quillo Turtle Duo V1 — technical baseline

**Current · 26 December 2026 · Concept approved; Rev A engineering and distributed architecture design complete; physical qualification and purchase release pending.**

**Status review — 30 December 2026:** the physical baseline date above is unchanged. [E1/A is accepted](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) only for its isolated reference profile and supported synthetic forward subset. [E2 Pi/edge integration](../software/turtle-duo-e2-authority-integration.md) has partial disconnected implementation and timing evidence; B remains OPEN / NO-GO, C/D remain OPEN. No assembled-robot test or commercial release follows. The [roadmap](turtle-duo-roadmap.md) owns current gate disposition.

## TL;DR

Approved concept: commercial DFRobot wheeled base, fixed dual-iPhone face, accessible button, local safety, ROS 2 and bounded hard-floor movement. Detailed engineering, physical qualification and the €500 budget remain unresolved for release.

This is the public system-level reference. It is not a manufacturing drawing, final circuit, purchase authorization, safety certification or evidence of an assembled robot. Use the [technical BOM](turtle-duo-bom.md), [safety requirements and verification](turtle-duo-safety.md), [distributed architecture](../software/turtle-duo-distributed-architecture.md), [interface contracts](../software/turtle-duo-ros2-contracts.md) and [execution roadmap](turtle-duo-roadmap.md) as the canonical references for their respective blocks. See the [design review and open decisions](turtle-duo-review.md) before changing any requirement.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| **Approved** | Explicitly approved concept, scope or constraint; does not release a particular part, circuit, purchase or build. |
| **Proposed / calculated** | Rev A engineering hypothesis, manufacturer reference, arithmetic or proposed software contract, with assumptions stated; not a measurement of this robot. |
| **Verified on bench** | Physical or software test performed on the stated bench configuration; preserve date, method and limits. A simulator-only result is not a physical bench result. |
| **Verified on the robot** | Acceptance test actually passed on the qualified assembled Turtle Duo configuration. None yet. |
| **Pending validation** | Measurement, verification, release or implementation still needed; a proposed target never counts as PASS. |
| **Deferred / out of scope** | Not required for V1; reintroduce only through an explicit reviewed decision. |

## 1. Approved scope

- Small wheeled interaction platform for accessible play, sounds, expressive eyes/mouth, pictograms and short Spanish phrases or optional conversation. No speech or precise gestures required; stationary games first.
- Commercial DFRobot Turtle ROB0005 aluminium differential chassis, two visible side wheels subject to safeguarding, stock rear ball caster, two fixed landscape iPhones with lower screen inclined 30° and upper 15° back from vertical. Positive retention, independent secondary retention, no powered head or decorative shell requirement.
- Green rectangular interaction input at front; compliant bumper and independent identifiable rear traction-energy cutoff. Separate physical manual ARM. Local obstacle detection, wheel feedback and bounded autonomous movement on qualified clear hard floors; reference cruise 0.25 m/s, not a released speed.
- Local deterministic stop irrespective of internet, inference, ROS or Wi-Fi. Faults require deliberate local rearm and a new authorized goal, never automatic resume.
- ROS 2 runtime on the Pi 4 (2 GB), ESP32-S3 local control, reuse the two phones and a local edge computer. Resource-intensive intelligence offboard; optional replaceable remote edge/cloud inference is research only, not a dependency. Learning goal: distributed inference and networking patterns applicable to industrial Physical AI.
- Accumulated hard budget EUR 500, preferred EUR 450 plus contingency. Complete commercial analysis exists but is conditional and above cap in its reference configuration. Purchases, returns, final circuit and fabrication are **not released**. Safety is not negotiable to meet cost.

**Deferred / out of scope:** custom chassis, moving head, new camera, lidar, IMU, mapping/SLAM, Nav2 baseline, dock, rug crossing, unrestricted home exploration, autonomous reverse/recovery after contact, extra GPU, obligatory 3D printing, paid cloud and learned motion policy on the physical robot. No stairs, unqualified surfaces or user-adjacent motion in test scope.

## 2. Mechanical Rev A — proposed / calculated

![Rev A nominal dimensioned layout, not a CAD or drill template](../design/layout.svg)

Origin: deck centre, x forward, y left, z from floor. Dimensions in millimetres. Actual kit revision, shaft/caster limits, hole map, contact points and component envelopes remain unmeasured.

| Block | Current design baseline and qualification |
| --- | --- |
| Chassis | Manufacturer reference: plate diameter 170, length including grille 199, upper deck at 75, nominal tyres Ø65 × 26; conflicting kit masses 400/445 g (use 445 g for screening). Two 120:1 TT motors, rear caster included; no duplicate drive kit. Confirm actual parts against supplier documentation. |
| Footprint and mass | Estimated complete envelope ≤225 L × 205 W × 235 H; nominal mass 1.648 kg and CG (-8.41, 0, 84.51) mm. Target ≤1.65 kg, re-evaluate above 1.8 kg or rated payload. These are screening values, not rated limits. |
| Support triangle | Hypothetical axle contacts (25, ±75, 0), caster (-65, 0, 0). Nominal min horizontal margin 33.4 mm, min intrinsic tilt ~21.6°; worst studied geometry 23.4 mm / 15.5°. Nominal caster load 6.0 N, each wheel ~5.08 N. Actual measured contact geometry, CG uncertainty and supplier load qualification required. |
| Low drive bay | Closed matched four-cell holder in stock rear volume, not stock five-cell holder as an approved substitution; driver/gate/fuse in protected fixed low pockets. Reserve motor, encoder and caster clearances. |
| Raised bridge | Two removable ~110 mm rails at y ±56, top z~100, x −60…+50; four riser feet, braced uprights/crossbars, low removable bank tray and ventilated Pi shelf above bank, ESP on insulated rear crossbar. Avoid structure resting on batteries/electronics. Actual holes, rail width, cable/plug keep-outs and backers depend on kit fit. |
| Compute bank/Pi | Candidate bank 148.4 × 73 × 15 mm, 227 g, transverse centre x≈−4/z≈84.5; its nominal corner margin on round plate is only ~0.4 mm. Pi case reserved 104 × 65 × 30 mm near x−40/z120; verify orientation, fan/plug clearance and retention. ESP reserve 65 × 33 × 17 mm, x−50/z158. |
| Phone assembly | Both 138.3 × 67.1 × 7.1 mm bare manufacturer dimensions; 7 upper/eyes and 6s lower/mouth provisionally. Lower bottom edge centre (40,0,100), upper bottom (4.5,0,164.5); target nearest-edge gap 3–5 mm and width with clips ≤150 mm. Two padded backers (~144 × 58 mm), ledges, captive top/side end clips and independent tether; two-bolt angle locking, braced upper support and lower integrated cradle. No friction-only clamp, adhesive or cable retention. Measured case/frame and camera/port clearance decide fit. |
| Sensing and controls | Four provisional sonar locations: centre (104,0,43), oblique (72,±51,43) ±30°, rear (-79,0,45); fixed to frame, not movable bumper. Green 50 × 30 mm face at x+77/z~87, panel ~65 × 45 and nominal Ø24 hole only after part fit; rear OFF and physically separate ARM panel. Four NC compliant bumper zones, trip ≤3 mm and target ≥15 mm usable travel where feasible. |
| Protection | Fixed inboard axle/wire guards, smooth captive hubs, rounded edges and anti-tip glide pads nominally 3–5 mm above floor; no extra continuous support wheel. Park and isolate traction for touch/play; use adult-controlled stationary restraint if contact exceeds measured stability. |

The [mass inputs](../design/masses.csv) and [screening calculator](../design/check_layout.py) reproduce the estimates. The [drawing generator](../design/draw_layout.py) is a geometry aid, not production CAD. At nominal geometry, a force of only ~2.36 N at z=229 mm can start tipping a free-standing robot; pressing the front button downward can also tip it. Bracket strength alone cannot solve stability. Dummy mount-load, tilt, pad engagement, parked restraint and accessible force tests are mandatory; see safety requirements. Standard metal stock, fasteners, thin stiff backers and protected cable routing are preferred; custom manufacturing only if needed and separately costed. Initial mock-up uses no purchases.

Manufacturer references consulted for Rev A: [Turtle kit](https://www.dfrobot.com/product-65.html/), [wiki](https://wiki.dfrobot.com/rob0005/), [assembly manual](https://dfimg.dfrobot.com/enshop/image/data/ROB0005/3PA%20InstructionManual%20V1.1.pdf), [wheel](https://www.dfrobot.com/product-352.html/), [motor](https://www.dfrobot.com/product-100.html), [encoder](https://wiki.dfrobot.com/sen0038/), [iPhone 6s](https://support.apple.com/es-es/111952), [iPhone 7](https://support.apple.com/es-es/111943). Conflicting catalogue values are deliberately not averaged.

## 3. Traction and electrical architecture

The [Rev A functional electrical diagram](../design/electrical.svg) records traction, compute and local gate nets, including the conditional parked AV charging extension in panel D. The two phone cells remain independent of traction and compute power; the Pi supplies charging policy only. Neither diagram is a pin-level schematic or approved wiring plan.

| Proposed branch | Function and unresolved qualification |
| --- | --- |
| Traction M+ | Four matched low-self-discharge AA NiMH cells, 4.8 V nominal; closed rated holder, protection near pack, latching DC physical OFF upstream of dual H-bridge, two TT motors. Actual cutoff DC/inductive rating, contact/fuse/time-current/interrupt ratings, wiring, current, regeneration and coast must be qualified. Stock 5 AA holder is not a released alternative. |
| Drive feedback and cap | SEN0038 pair candidate (20 PPR catalogue; actual ticks/wheel revolution, shaft fit and voltage/direction uncertain). At Ø65 and 0.25 m/s nominal need 73.46 rpm. Legacy motor stall 0.47 A per motor at 6 V versus linked FIT0016 max 2.8 A; continuous torque also differs. Candidate Pololu #2130 DRV8833 requires verified current limiting and fail-low nSLEEP or equivalent qualified carrier. Initial ~0.5 A/channel limit is a bench hypothesis, not a loaded operating rating; actual motor/driver/payload gate blocks circuit and procurement. |
| Independent hardware | Physical OFF, local ARM latch, NC inhibit, power-on/brownout and external retrigger watchdog, driver fault and MCU inhibit. Default-low enable even when logic dark; static high/low heartbeat must time out. Exact circuit, component/pin choices, debounce, DC isolation, power-up sequence and controlled assembly unresolved. |
| Compute P5 | Dedicated protected 5 V/3 A Pi bank candidate (Xiaomi P16ZM nominal 27.5 Wh delivered); separate from traction, Pi USB data/power to ESP, protected 5 V peripherals with verified level translation and no backfeed. Initial 5–9 W average hypothesis; verify actual combined load, current/rail/transient and thermal margin. |
| AV | Each phone retains healthy internal cell. Permanently attached Lightning leads; independent regulated protected stationary 5 V charging source and two independently switchable normally-off channels, one phone at a time parked first. Pi supervises control (not power from GPIO/Pi USB); hardware finite charge lease, current limiting, charge identification, feedback and no backfeed require separate release. Candidate 50–80% hysteresis and stale status >3 s → OFF; no OS fixed charge cap assumed. Motion charging disabled until separate power/thermal/strain qualification and cost review. Shared/mobile supply deferred unless tested; stationary source-side manual disconnect is temporary fallback, not automatic-charge completion. |

```mermaid
flowchart LR
  M["4 AA NiMH"] --> F["Fuse"] --> OFF["Physical OFF"] --> D["H-bridge"] --> W["Wheels"]
  H["NC / watchdog / ARM latch"] ==>|local enable / inhibit| D
  P["Dedicated 5 V bank"] --> Pi["Pi 4 ROS 2"] -->|wired serial / protected logic| MCU["ESP32-S3"]
  MCU ==>|qualified heartbeat / inhibit| H
  MCU ==>|PWM| D
  S["Independent protected stationary 5 V source"] --> A["Two normally-off charge channels"]
  Pi -.->|policy / control only| A
  A -.->|one at a time, parked| U["Upper iPhone + internal cell"]
  A -.->|one at a time, parked| L["Lower iPhone + internal cell"]
```

Rev A candidate technical references: [Pololu #2130](https://www.pololu.com/product/2130), [DRV8833 datasheet](https://www.ti.com/lit/ds/symlink/drv8833.pdf), [Pi power specifications](https://www.raspberrypi.com/documentation/computers/getting-started.html), [P16ZM specifications](https://www.mi.com/es/product/xiaomi-power-bank-10000mah-22w-lite/specs/), [Apple charge limits](https://support.apple.com/es-es/108055) and [long-connected charge management](https://support.apple.com/es-es/111822), as cited in the engineering reviews; qualify actual parts and app/OS behavior rather than infer a validated system.

The positive power rails are separate; reference/level arrangements must be qualified. Compute/AV may continue when the drive supply is cut. Battery warning or abnormal condition is not solved by permanent external power; health, supervised endurance and service decision are private validation gates, not proof either device is fit. No new dock, mandatory second bank or 12 V accessory rail.

## 4. Perception, interaction and navigation

Both cameras point nominally upward; actual app landscape field of view, lens offsets, pitch, occlusion and calibration unmeasured. Illustration: upper lens h=197 mm, pitch 15°, vertical FOV 50° → nearest visible flat floor ~1.12 m from lens; lower h=129 mm/pitch 30° sees no flat floor with that assumption. In general use the measured lower half-angle β and h/tan(β−pitch) only for β>pitch. Measure bumper-relative blind area, near low targets and screen visibility before locking angles. Upper is relatively better for floor; lower for faces. Manual pitch refinement needs fit/CG review and approval if changing the approved concept substantially.

Baseline upper eyes/AV master uses existing anonymous face metadata; lower mouth uses timed lips and is muted initially. Second camera, snapshots, onboard gaze, model workers and metric fusion require adaptation/qualification; existing app cannot be treated as a stereo or live video system. No perception inference declares a physical safety zone clear. Mic sessions explicit, local cues, no recording by default; accessible multimodal feedback, configurable timing/debounce and parked caregiver-approved play. Green while moving is a direct local stop request, never ARM.

Four sequential sonar candidates, encoder feedback and NC zones supply local safety evidence. No echo is unknown (not clearance); stop/ask for help is acceptable. The classical local controller executes one finite forward segment or qualified short turn after physical ARM, fresh caregiver grant and live edge permit. No automatic reverse or retry after contact/fault. Vision-assisted semantic goals and later mapping/policies remain gated research. See [safety](turtle-duo-safety.md) for all proposed speeds, test gates and faults, and [architecture](../software/turtle-duo-distributed-architecture.md#6-perception-and-progressive-navigation) for progressive navigation.

## 5. Software/system boundary

The design uses a lean local Pi ROS 2 Jazzy graph, ESP deterministic wired serial control and hardware veto, iOS head protocol over local Wi-Fi, native edge AV/inference plus Linux ROS 2 gateway, and authenticated optional remote workers without ROS or actuator access. The canonical [architecture](../software/turtle-duo-distributed-architecture.md) assigns nodes, protocols, data ownership, fault handling and migration; [contracts](../software/turtle-duo-ros2-contracts.md) govern typed interfaces, local monotonic clocks, leases, bounded actions, QoS, serial challenge, audio and inference interfaces. [Deployment](../software/diagrams/deployment.md), [authorization](../software/diagrams/motion-authorization.md) and [dispatch](../software/diagrams/inference-dispatch.md) are the current software diagrams. They describe the intended full system. The isolated E1 profile is implemented and accepted within A; an E2 subset runs only with disconnected synthetic authority and numeric stubs. This does not establish a deployed production stack or qualify physical firmware, sensors or drive hardware.

## 6. Evidence and release

- **Verified on bench (prior configurations):** [two-phone face demonstration](../log/2026-12-14-two-phone-face.md), [Pi CPU-only thermal/power](../log/2026-12-15-pi-case-power.md), [ROS 2 message delivery and link measurements](../log/2026-12-16-ros2-wifi-link.md). [H1](../software/head-h1-results.md) has automated/tool and earlier partial bench evidence, not physical PASS.
- **Evidence (simulation only):** [original base simulation](../../apps/sim-env/phase1/README.md), [narrow route](../../apps/sim-env/phase1/NARROW_RESULTS.md), [lidar mount study](../../apps/sim-env/phase1/LIDAR_MOUNT_RESULTS.md). Reuse methods/traces with attribution, never old geometry/navigation or automatic resume policy.
- **Verified in the isolated software lab:** [E1/A reference acceptance](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance), including directed clock-a2 evidence; this is software conformance, not physical stop timing. [Disconnected E2 results](../software/turtle-duo-e2-authority-integration.md) include actual Pi/edge tests but do not close B.
- **Proposed / calculated:** Rev A layout, mass/speed/force estimates, functional circuits, current BOM and remaining system interfaces/experiment designs; implemented lab subsets do not qualify the full design.
- **Pending validation:** actual component revision, fit, power, motor/cutoff and charge circuits, AV/cameras/thermal, local runtime/link, all physical safety, actual budget and full delivered quotes.
- **Verified on the robot:** none. Follow [roadmap](turtle-duo-roadmap.md), [safety acceptance](turtle-duo-safety.md) and [experiments](../software/turtle-duo-inference-experiments.md). Dated evidence and my authorization are required to advance each gate.
