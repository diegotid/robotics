# 11. Glossary

[Guide index](README.md) · [Previous: roadmap and status](10-roadmap-and-status.md)

These entries are reminders; the linked chapters develop their meaning in Quillo.

| Term | Meaning and where to learn more |
| --- | --- |
| Actuator | A component that produces physical action; Quillo's drive motors are examples. [Power](03-electronics-and-power.md). |
| ARM / inhibit | Deliberate local enabling of the hardware latch / a condition that prevents drive. Software cannot physically ARM it. [Safety](08-safety-and-recovery.md). |
| Caster | A passive support allowing heading changes; Turtle Duo uses a rear ball caster. [Mechanics](02-mechanics.md). |
| Centre of gravity | Effective location of an assembly's weight; its height and relation to contacts affect stability. [Mechanics](02-mechanics.md). |
| Differential drive | Steering by controlling two side wheels at different speeds. [Mechanics](02-mechanics.md). |
| Encoder / odometry | Rotation feedback / estimated relative travel derived from motion measurements. Slip limits the estimate. [Perception](06-perception-and-navigation.md). |
| Firmware | Device-level software associated with hardware interfaces and control. [Software](04-software-and-communications.md). |
| ROS 2 node | A logical participant in the Robot Operating System 2 application graph. [Software](04-software-and-communications.md). |
| Topic / service / action | Stream / request-response / longer task with feedback and termination. [Software](04-software-and-communications.md). |
| Middleware / QoS | Communication infrastructure / Quality of Service policies such as reliability and history depth. [Software](04-software-and-communications.md). |
| Monotonic clock | A time source for elapsed intervals, independent of calendar corrections. [Software](04-software-and-communications.md). |
| Epoch | Context boundary separating sessions or periods of authority, preventing old data from reviving new behavior. [Software](04-software-and-communications.md). |
| Lease / watchdog | Expiring permission / a monitor that inhibits when qualifying activity ceases. [Safety](08-safety-and-recovery.md). |
| Grant / live permit | Authorization for one bounded goal / continuing expiring authorization during its execution. [Safety](08-safety-and-recovery.md). |
| Edge | Nearby computing outside the robot, used for heavier tasks. [Physical AI](05-physical-ai.md). |
| Inference | Applying a trained model to an input; it does not confer authority. [Physical AI](05-physical-ai.md). |
| Worker / broker | Running capability service / coordinator selecting an eligible service for a task. [Physical AI](05-physical-ai.md). |
| Latency / jitter / throughput | Request delay / timing variation / completed work per unit time. [Physical AI](05-physical-ai.md). |
| Percentile | A sample-distribution boundary, such as p95; its meaning depends on sample size. [Experiments](09-engineering-and-experiments.md). |
| FOV / calibration | Field of view / measured camera projection and mounting relationships. [Perception](06-perception-and-navigation.md). |
| SLAM / Nav2 | Simultaneous Localization and Mapping / a ROS 2 navigation framework. Post-V1 research here. [Navigation](06-perception-and-navigation.md). |
| NC / PWM | Normally closed contact / pulse-width modulation for bounded driver output. [Power](03-electronics-and-power.md), [safety](08-safety-and-recovery.md). |
| Debounce / state machine | Filtering switch chatter / explicit states and permitted transitions. [Interaction](07-accessible-interaction.md). |
| Shadow mode | Observing proposals without giving them actuator control. [Physical AI](05-physical-ai.md). |
| Fixture / positive control | Controlled test arrangement / proof that the intended normal path works before injection. [Experiments](09-engineering-and-experiments.md). |
| Gate | A prerequisite requiring specified evidence and applicable authorization, not merely a milestone date. [Roadmap](10-roadmap-and-status.md). |
| Approved / proposed / verified | Decision / design hypothesis / demonstrated result in the stated configuration; not interchangeable. [Introduction](01-meet-quillo.md). |
| A–D | Independent acceptance dimensions: reference semantics, runtime availability, physical timing and integration. [Status](10-roadmap-and-status.md). |

For the exact project status vocabulary, use the [technical baseline](../platform/turtle-duo.md#status-vocabulary).
