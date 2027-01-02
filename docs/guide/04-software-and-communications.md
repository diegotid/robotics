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

Start with this simplified map. Read from the face towards the wheels: each device owns a different part of the job. Both Mac boxes run on the same local support computer; interaction and inference remain separate from the trusted caregiver service.

**This is the intended architecture, not a fully implemented or qualified robot.** Solid arrows show the baseline communication paths; dashed arrows show optional remote inference. Arrow style does not indicate implementation status.

```mermaid
flowchart TB
  phones["Two iPhones · iOS, no ROS 2<br/>Upper: eyes, audio, camera metadata<br/>Lower: mouth; optional camera"]
  apps["Mac · native macOS<br/>Head bridge + interaction<br/>Local speech, vision, dialogue"]
  gateway["Mac · caregiver authorization<br/>ROS 2 gateway in Linux VM"]
  apps <-->|suggestions<br/>state / events| gateway
  remote["Optional remote server / cloud<br/>Speech, vision or dialogue inference"]
  pi["Raspberry Pi · ROS 2 Jazzy<br/>Motion gate + reactive controller<br/>Sensor relay + serial gateway<br/>Zenoh router"]
  esp["ESP32-S3 · firmware, no ROS 2<br/>Wheel feedback + proximity + button<br/>Local control, checks and expiry"]
  drive["Driver + wheels<br/>Independent physical OFF / ARM<br/>Bumper + watchdog inhibit"]

  phones <-->|Wi-Fi · WebSocket<br/>cues, audio, metadata, health| apps
  apps -.->|HTTPS · allowed task| remote
  remote -.->|result only| apps
  %% Invisible layout link only; remote has no authorization connection.
  remote ~~~ gateway
  gateway <-->|LAN · Zenoh<br/>goal + live permit / state + events| pi
  pi <-->|Wired USB serial<br/>bounded command + lease / sensors + events| esp
  esp ==>|gated output| drive
```

The **existing pieces** include phone expression/audio software, upper-camera metadata and the native head bridge. The lower camera, image streaming and full interaction/inference stack need new work. E1 has an accepted isolated motion-reference subset; E2 has a partial disconnected Pi/edge subset. These do not qualify the full deployment or its production authorization boundaries. B remains OPEN / NO-GO; physical timing C, integration D and actual ESP firmware/circuit qualification remain open.

**Zenoh carries small ROS 2 messages** between the Mac's Linux environment and the Pi router; it does not grant permission. Native apps use a restricted local API to the gateway. Relevant sensor state and button events return through ESP → Pi → gateway to interaction. Phone audio and metadata go directly to the Mac bridge; raw media does not detour through Pi.

The Mac's broker may use **optional** remote speech recognition/synthesis, vision or dialogue over authenticated HTTPS. Only allowed tasks and results cross that boundary. The intended baseline needs no cloud or internet. Optional phone inference and a resource-gated, initially parked Pi worker are further experiments, omitted here; ESP is not an inference worker.

A movement suggestion still needs a fresh authenticated caregiver-authorized bounded goal and a continuing live local-edge permit. Pi checks admission, ESP checks local sensing and expiring commands, and independent hardware can inhibit drive without the network or inference. The thick output arrow still requires hardware enable. Lost required permission stops movement; reconnection never rearms it.

Continue with the [technical deployment and trust-boundary diagram](../software/diagrams/deployment.md) for individual nodes, conditional charging and detailed boundaries. The following sections explain how messages remain usable along these paths.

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
