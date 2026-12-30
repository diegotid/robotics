# 8. Safety: permission has several independent gates

[Guide index](README.md) · [Previous: accessible interaction](07-accessible-interaction.md) · [Next: engineering and experiments](09-engineering-and-experiments.md)

Suppose a caregiver confirms a short forward segment in a synthetic example. Is the robot now permitted to move? That confirmation is necessary, but it is only one part of the authority chain. A bumper fault, stale range sample, lost live permit or independent hardware inhibit must still prevent movement.

Quillo's safety requirements address both incorrect commands and the loss of the systems that issue correct ones. A design that stops only while every computer is working would fail precisely when it is needed.

## Necessary conditions do not become sufficient alone

The independent physical OFF interrupts traction energy. A separate local manual ARM edge can set the proposed hardware latch only under healthy conditions. Normally closed (NC) bumper circuits, an external watchdog, power/reset conditions and driver faults can clear that latch independently of the network. The ESP can veto; software cannot physically arm it.

The ESP additionally checks local sensing, feedback, motion limits and the wired command lease. A **lease** is permission that expires unless valid qualifying renewal occurs within its rules. An invalid, stale or duplicated message cannot renew it. The Pi checks the bounded primitive, authenticated caregiver grant, exact authority context and a continuing live edge permit. Inference and phones hold no grant-making authority.

Open the existing [authorization, expiry and recovery diagram](../software/diagrams/motion-authorization.md). Its sequence explains an example lifecycle, not an instruction to energize a real motor. Hardware inhibit, ESP expiry and Pi expiry are independent vetoes; they do not have to wait for earlier steps in the drawing to finish. The full physical circuit and firmware remain unqualified.

Authentication establishes that a message comes from an admitted authority under the applicable session. It does not establish that the floor is clear. A valid grant for one goal cannot be used for a different goal or after its arm epoch is retired. A fresh network connection is not a fresh physical ARM edge.

## Why freshness is a safety property

The canonical targets include a 50 ms live-permit period, a receive-silence maximum of 150 ms, origin lifetime at most 250 ms, and local serial lease and independent watchdog limits at most 150 ms in their applicable windows. These are distinct bounds, not a sequence of grace periods to add together. Clock trust and required evidence can shorten the remaining lifetime further; neither a queue nor a new challenge may extend the original authorization.

Exact software expiry semantics have isolated evidence. Actual electrical timing remains C/E9 work with measurement uncertainty, component tolerance and the full relevant response path inside its ceiling. A Linux timestamp or virtual microcontroller cutoff cannot discharge that physical obligation.

A synthetic calculation explains another distinction. At 0.25 m/s, 150 ms corresponds to 37.5 mm of travel if speed remains constant during that interval. That arithmetic says nothing about subsequent coast or braking, and the real interval may contain changing speed. The separate proposed 150 mm stopping-distance target includes physical behavior that must be measured. **150 ms electrical disable and 150 mm stopping distance are not interchangeable.** Neither number is a released safe operating guarantee.

## Stop, inhibit and stationary are different observations

“Send zero” describes a command. “Driver disabled” describes an electrical state. “Wheels stationary” describes a physical outcome. An acknowledgment confirms acceptance at a protocol boundary; it does not prove all three.

If physical rest cannot be confirmed, the system must report unknown/fault and require OFF and inspection as applicable. Missing required range evidence is also unknown, not a reason to continue until contact. A compliant bumper and independent inhibit provide further protection; they do not make deliberate collisions acceptable.

Mechanical stability, phone retention, pinch protection, current limiting, thermal behavior and qualified surfaces remain part of the same safety case. A correct authorization state machine cannot prevent an inadequately retained phone from falling. Conversely, strong brackets cannot prevent a stale network command from being misused.

## Recovery starts a new decision

After a fault, restoration of power, Wi-Fi, host software or valid messages must not restart movement. Clear and inspect the cause, verify the safe state, require a new deliberate physical ARM edge and obtain a fresh authenticated caregiver-authorized goal. Holding ARM through a fault or reset is not a new edge.

The conservative proposed baseline also disarms on normal completion or cancellation and admits one primitive per physical arm. There is no automatic retry, reverse, resume or remote rearm. If that proves inconvenient, I must review a new authorization design; convenience cannot silently broaden the current one. Historical bounded-resume behavior from the earlier base is superseded.

No assembled Turtle Duo row in the safety matrix is verified. Restrained fault qualification itself needs qualified circuits, mechanical gates, the relevant software foundation, competent assistance, dummies and explicit authorization. Free-floor trials have further prerequisites. Operation near the intended user requires separate acceptance. The guide explains why these gates exist; it does not pass them.

**Explore further:** [safety requirements S01–S14](../platform/turtle-duo-safety.md), [motion contracts](../software/turtle-duo-ros2-contracts.md#2-motion-admission-lifecycle-and-exclusivity), [roadmap dependencies](../platform/turtle-duo-roadmap.md), [current review](../platform/turtle-duo-review.md).
