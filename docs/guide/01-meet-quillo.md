# 1. Meet Quillo: a companion and a learning platform

[Guide index](README.md) · [Next: mechanics](02-mechanics.md)

What makes a robot different from a conversational application? A conversation can be delayed or misunderstood; a robot also has weight, stored energy and objects within reach. Its software must work through a body whose behavior needs measurement. Quillo brings these concerns together in a deliberately small project.

I want Quillo to support accessible play through sounds, expressive eyes and mouth, pictograms and short Spanish phrases. Speaking, navigating a menu or making precise touchscreen gestures should not be necessary. A large green button is the intended main interaction input. A useful first activity might be a predictable cause-and-effect game: press, receive a clear acknowledgment, then hear or see the selected response. Actual reach, effort, timing and enjoyment remain to be validated while parked.

The second aim is learning. **Physical AI**, or artificial intelligence applied to interaction with the physical world, connects perception, decisions and action. Quillo is a place to investigate where those computations belong, how devices exchange information, and what happens when a network or model fails. The lessons can inform broader robotics thinking; they do not establish industrial or medical suitability.

## Why Turtle Duo looks this way

![Turtle Duo concept illustration with two inclined phone screens, side wheels, front interaction button and rear cutoff](../log/media/2026-12-24-turtle-duo.png)

*Approved visual concept, not a photograph of an assembled robot or dimensional engineering. Exact sensors, guards, retention and connections follow the Rev A references, not this generated illustration.*

The current concept uses a DFRobot Turtle ROB0005 aluminium chassis, two driven side wheels and a rear ball caster. Two reused landscape iPhones form a fixed face: eyes above, mouth below. Their nominal backward inclinations are 15° and 30° from vertical. A Raspberry Pi (a small computer) coordinates robot-side software, an ESP32-S3 (a microcontroller, or small hardware-focused computer) is assigned local control and sensing, and independent circuitry is required to inhibit traction, meaning prevent drive power from producing movement.

I moved away from the earlier custom body and powered head to reduce mechanical scope and concentrate on a compact platform. Expression can come from pixels rather than moving joints. Reusing the phones also retains screens, cameras and audio in devices already supported by project software. That choice creates its own questions: retention, battery suitability, heat, visibility and camera coverage must all be checked in the actual arrangement.

The [redesign story](../log/2026-12-24-turtle-duo-redesign.md) explains the transition. Older renders and simulations remain useful history, but their chassis, moving head, lidar and docking assumptions do not define Turtle Duo V1.

## Start with a useful parked robot

“Parked” means interaction is organized with traction isolated; it does not mean every electrical or mechanical hazard has disappeared. Phones still need secure supports and suitable batteries. The button must be reachable without making the robot tip. Sound and visual feedback must be understandable and comfortable.

Movement is a separate capability: a local classical controller is intended to execute one finite forward segment or a qualified short turn on a clear, qualified hard floor. **Classical** here means explicit rules and feedback rather than a learned model choosing motor outputs. Whole-home exploration, rug crossing, autonomous reverse after contact and docking are outside V1. Later visual mapping research has its own gates.

A local manual ARM control deliberately enables the hardware latch; it does not by itself authorize a movement. A caregiver's movement confirmation is distinct from a player's green-button press. The green button never arms the motors; while moving, it requests a direct local stop. This separation lets the interaction remain simple while movement authority remains deliberate.

## Learn to separate design from evidence

A concept may be approved while the bracket that implements it remains unvalidated. A calculated mass may guide a layout without proving that the caster can carry the actual load. A software controller may reject stale commands in a laboratory without proving how quickly physical wheels stop.

The project therefore distinguishes approved constraints, proposed/calculated design, bench verification, robot verification, pending validation and deferred scope. No assembled Turtle Duo is currently verified. A software acceptance exists only for a defined isolated reference profile; the [status chapter](10-roadmap-and-status.md) explains the independent A–D dimensions.

I also treat affordability as a design constraint: the accumulated project cost must remain within €500, preferably leaving contingency. The complete commercial reference remains conditional and over cap. Reuse is an opportunity to reduce cost, not evidence that a part is suitable or that fabrication, repair and safety equipment cost nothing.

As you read, keep asking three questions: what is intended, what exists, and what has been demonstrated in the relevant configuration? That habit will make both the expressive face and the distributed software easier to understand.

**Explore further:** [technical baseline and status vocabulary](../platform/turtle-duo.md), [current open decisions](../platform/turtle-duo-review.md), [build log](../log/README.md).
