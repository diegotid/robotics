# 4. Software and communications: who owns each job?

[Guide index](README.md) · [Previous: electronics and power](03-electronics-and-power.md) · [Next: Physical AI](05-physical-ai.md)

Imagine one green-button press during a parked game. Detecting the switch, deciding what the press means, playing a response and drawing the mouth need not happen on the same computer. Distribution lets each device do an appropriate job. It also introduces failure points: a press might be duplicated, a response delayed or a connection lost.

The system needs explicit ownership of events, state and permission. Otherwise every device can have a plausible but different idea of what should happen next.

## From firmware to a distributed application

**Firmware** is software closely associated with a device and its hardware interfaces. The ESP32-S3 is assigned local wheel feedback, proximity scheduling, switch handling, bounded control and expiring serial permission. This intended firmware still requires physical implementation and qualification; a virtual microcontroller in a lab does not establish that the real board meets its deadlines.

The Raspberry Pi runs the robot-side **ROS 2**, the second generation of the Robot Operating System framework. ROS 2 supplies communication and application structure on top of the operating system. Quillo requires it at runtime, using the Jazzy distribution and a lean ROS Base environment. Removing it to make a benchmark easier would change a project constraint.

A **process** is a running program with its own operating-system resources. A ROS **node** is a logical participant with a responsibility, such as publishing range data or validating goals. Several nodes can share a process, and several processes can run on one machine. Therefore a box in an architecture drawing does not necessarily mean a separate computer or executable.

The Pi's proposed jobs include the motion gate, a small reactive controller, sensor adapters and an exclusive serial gateway. Serial communication carries framed sequences of bytes over the wired connection to the ESP. The local edge computer handles heavier audiovisual coordination, interaction and inference. Its native macOS processes can use supported local accelerators; a Linux virtual-machine/container environment participates in ROS 2. A **virtual machine** runs a guest operating system; a **container** packages an application environment while sharing its host kernel. Their scheduling and communication boundaries matter to timing.

The phones run iOS applications, not ROS nodes. They communicate with the existing head bridge over local Wi-Fi using the head protocol. Wi-Fi describes the local wireless link; internet access is a separate matter. Quillo can be local-first while still depending on that link and the edge host.

## Read the deployment diagram by responsibility

Open the existing [deployment and trust-boundary diagram](../software/diagrams/deployment.md). Read it in three passes. First locate the independent traction circuit: it owns physical inhibit. Then locate ESP and Pi: they own local evidence, bounded execution and admission. Finally follow the phones, native edge processes, Linux ROS gateway and optional remote worker.

The drawing describes the intended full system. E1 implements an accepted isolated reference subset; E2 implements a partial disconnected Pi/edge subset. It does not show a fully deployed production stack. In particular, phone cameras, inference workers, charging and authenticated production boundaries do not become implemented merely because their boxes are present.

The diagram also separates ordinary data from authority. Camera information and an expression command can influence interaction without acquiring the right to move the robot. Raw images and audio should not pass through the small Pi merely to reach the edge. Small typed robot messages have different bandwidth and timing needs from media.

## Three communication patterns

ROS **topics** carry streams: a sensor repeatedly publishes observations and interested nodes subscribe. A topic suits range or state updates because there is no single final answer. A **service** is a bounded request and response, such as querying capabilities. An **action** represents a longer task with admission, feedback, cancellation and a terminal result, such as a bounded movement primitive.

These patterns describe communication, not trust. A topic named “authorized” is not authenticated by its name. A successful service response does not prove a physical stop. An action cancellation must retire local permission even if a later acknowledgment never arrives.

The proposed robot interfaces use explicit types and bounds. A malformed number, oversized message or unsupported version must not acquire permissive meaning. Capability negotiation lets a receiver say what it actually supports. For example, the head protocol describes snapshot media, but the current HeadApp refuses snapshots and Web Real-Time Communication (WebRTC), a live-media technology, on both roles. Existing camera metadata support is eyes-role only; the lower camera needs adaptation.

## Delivery is different from freshness

**Quality of Service** (QoS) settings describe policies such as reliability and how much message history is retained. Reliable delivery can be useful for information that must eventually arrive. For motion authority, an old permission arriving intact is still old. A queue that preserves every sample can preserve a backlog the robot must refuse to use.

Quillo's contracts therefore check original timestamps, sequence numbers and context. **Sequence numbers** establish ordering within a defined stream. **Boot identifiers** distinguish restarts. An **epoch** identifies a particular period of authority or interaction; a new physical arm or game session must not inherit old events. A duplicate parked-button event should not cause two selections, and a delayed utterance should not start after its activity has been canceled.

A **monotonic clock** measures elapsed time without jumping when calendar time is corrected. Different devices still have different clock readings. To interpret another device's creation time, a receiver needs a qualified mapping with uncertainty and a limited lifetime. Receipt time cannot simply replace capture time: doing so would make a queued message appear new.

The same principle follows a command through the wired Pi–ESP path. The original authority deadlines are preserved; the remaining serial lease is capped further by a fresh single-use microcontroller challenge. A late write cannot restart its lifetime from arrival. Corruption checks help detect damaged serial frames, but are not authentication; exclusive device access and the defined trust boundary remain necessary.

## Return to the button

The intended path is local switch detection → a contextual event → Pi relay → edge interaction state → head bridge → visible and audible response. Each stage needs bounded processing, duplicate handling and an intelligible unavailable state. This integrated physical button game remains pending, even though its phone-side pieces exist.

Reconnection can restore communications for interaction. It cannot revive a retired motion goal, reopen an old microphone session or replay yesterday's button presses. The distinction between restoring a transport and restoring permission will recur in the [safety chapter](08-safety-and-recovery.md).

**Explore further:** [architecture](../software/turtle-duo-distributed-architecture.md), [ROS 2 and boundary contracts](../software/turtle-duo-ros2-contracts.md), [head protocol](../software/head-protocol.md), [HeadApp capability table](../../apps/head/HeadApp/README.md).
