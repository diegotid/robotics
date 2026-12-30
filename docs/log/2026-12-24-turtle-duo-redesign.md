# From the custom base to Turtle Duo (Dec 24th 2026)

> **Evidence — 24 Dec 2026.** Dated record of the approved concept; read it with the current README. Not detailed engineering or purchasing approval. See the [current Turtle Duo technical baseline](../platform/turtle-duo.md).

[Index](README.md) · Previous: [The base navigates in simulation on the Mac](2026-12-20-base-simulation.md) · Next: none yet

**Design:** Quillo Turtle Duo V1 · **Status:** visual concept approved; detailed engineering, physical tests and final cost not yet validated

## TL;DR

24 Dec redesign: the €500 accumulated cap drove a commercial chassis and fixed two-phone face, preserving accessible play, local safety, bounded movement and distributed Physical AI research.

## Original dated record — preserved

This entry records that milestone, including the next steps known then. It is not a live implementation or acceptance checklist; consult the [current Turtle Duo roadmap](../platform/turtle-duo-roadmap.md) for present gates and status. Original observations and media below are unchanged.

## Goal

Keep the things that make Quillo worth building: an expressive companion for sound games and conversation, some autonomous movement, and an open platform for learning robotics from end to end. Build the first version within a total budget of €500, without making safe operation a budget option.

## Where it started

The original idea was to build a small home robot from parts rather than buy an assembled robot and adapt its behaviour. Wheels made more sense than legs for this project: what interested me was how a robot perceives its surroundings, decides what to do and interacts with people. A custom base gave me room to choose the sensors, motors and software.

The design slowly took on a personality of its own. Two recycled iPhones formed a single face, with eyes on the upper screen and a mouth on the lower one. A fabric-covered round body hid the electronics, a short fabric neck concealed the head mechanism, and the head was designed to look up, down and sideways. A lidar, larger wheels and a custom chassis were meant to support mapping and navigation with ROS 2. Returning to a charging dock was a longer-term idea.

<p align="center">
  <img src="../../renders/blender/robot_final.png" alt="Original Blender proposal with a round fabric-covered body, two drive wheels, a bumper and a two-phone face on a short neck" width="620">
</p>

*The original Blender design. It was a preliminary model, not an assembled robot. The [model and expression renders](../../renders/blender/) are still in the repository.*

The work was not only visual. The two screens were made to act as one face on real phones, the Raspberry Pi 4 passed a CPU-only thermal and power check, and ROS 2 messages reached the Mac from the Pi over Wi-Fi using zenoh. A simulated version of the original base mapped a route and reached a goal with Nav2. Those were useful results, even though the simulation also exposed limitations around the network and the model of the base.

## What changed

I had been reviewing the cost of each block separately. Adding everything up made the problem clear. Even a reduced version of the original design was well above the €500 cap; the more complete estimate was around twice that amount. These were estimates of the accumulated cost to complete the robot, not a record of what had actually been spent.

The expensive part was not one extravagant component. The large drive system, power and protection, lidar, printed frame and shell, head joints, fasteners, fabrication iterations and deliveries all added up. Some features, such as automatic charging and rug crossing, had already been deferred. Looking for slightly cheaper versions of the remaining components would not close the gap.

So I changed the question. Instead of asking how to make the same robot cheaper, I asked what the smallest robot was that could still do the things I cared about. Reuse the phones, the Raspberry Pi and the existing controller. Keep intelligence expandable through software running outside the robot. Keep a way to move autonomously, detect obstacles and stop safely. Everything else, including the shape of the robot, was open to change.

## What was done

I looked at small educational robot chassis, a custom low deck and several more integrated kits. The shortlist came down to three architectures:

| Candidate | What made it interesting | What held it back |
| --- | --- | --- |
| A · Pocket | A small custom deck with very slow geared motors, flexible layout and a low centre of mass | Still needs chassis fabrication and wheel feedback integration |
| B · Turtle | A compact, commercially available aluminium platform with two driven wheels and a passive rear support; accessible mounting points for standard parts | The load, speed control, encoder fit and stability with the added face are not yet proven |
| C · Romi | A modular plastic chassis with an encoder option and a good expansion path | Its smaller available mounting area and the drive and mounting integration need checking |

I initially considered moving just one phone with the robot and using the other as a separate interaction surface. That would make the base lower and simpler. The sketches with both phones made me realise how much the face mattered, though: the pair of screens is one of the most distinctive parts of Quillo, and we had already invested in the software that drives them together.

<p align="center">
  <img src="media/2026-12-24-design-alternatives.png" alt="Early concept sketches comparing Pocket, Turtle and Romi chassis with either one phone or a pair of stacked phones" width="780">
</p>

*The six visual alternatives explored before settling on the Turtle chassis. These are generated exploratory sketches, not drawings of the actual kits or final controls.*

Turtle offered a promising compromise: a standard metal chassis instead of a bespoke body, enough flexibility to investigate two fixed phone mounts, and a plausible route to the budget. It is not necessarily the cheapest chassis on the market, nor has it passed a load or safety test. It is the one I want to engineer next.

## Result: Turtle Duo

<p align="center">
  <img src="media/2026-12-24-turtle-duo.png" alt="Turtle Duo concept from the front, side and rear, with two stacked inclined phones, yellow drive wheels, a rear ball caster, green rectangular play button, bumper and rear drive cutoff" width="780">
</p>

*The approved medium-fidelity visual concept, generated to explore the layout. It is not CAD, a photograph of hardware or proof that the pictured parts fit.*

*Exact sensor count/placement, guards, OFF/ARM implementation, dimensions and wiring follow the current Rev A references and remain unqualified; the concept image is not engineering evidence.*

The custom body is gone. In its place is the DFRobot Turtle ROB0005, a commercial two-tier aluminium chassis with a nominal diameter of 170 mm. The two driven side wheels remain visible, subject to safe clearances and guarding, and a ball caster supports the rear. Batteries and electronics sit low. The upper phone is positively retained in a rigid braced mount; the lower phone sits in a cradle attached to the deck. Both mounts are fixed in use, without powered joints.

The face is slightly faceted: the lower screen initially leans back 30° from vertical and the upper one 15°. The aim is to give the two front cameras different views: the more upright upper phone looks relatively more towards the surroundings and floor, and the lower one more towards people. This is a geometric idea, not a measured camera result. The phone roles for audio and cameras are still to be tested.

In front of the face is a green rectangular button for play and interaction. A separate physical drive cutoff at the rear is intended for the supervising adult. The bumper, proximity sensors and wheel feedback are part of the local stop and obstacle-handling concept, not optional cosmetic details.

| Original direction | Turtle Duo V1 direction |
| --- | --- |
| Custom round body, fabric and printed structural parts | Stock metal chassis, standard brackets and simple adaptations; no requirement for custom printing |
| Powered head tilt and planned pan | Fixed two-phone face; the base turns when appropriate |
| Lidar, metric mapping and Nav2 navigation | Bounded movement on clear hard floors, short-range sensing and contact detection; stop and ask for help if needed |
| Larger running gear, charging dock in the longer-term plan | Compact differential drive, manual charging, no intentional rug crossing |
| Offboard intelligence and an expressive face | Both retained, with a lean ROS 2 runtime and a dedicated play button |

## Interaction comes first

Accessibility is a design constraint, not a feature to add at the end. I want Quillo to respond to one easy action with immediate visual or audible feedback, without requiring speech, a menu, precise touchscreen gestures or a fast response. The rectangular button is a starting point for that: it can mean next sound, continue or request attention, according to the activity. Pictograms, short Spanish phrases and predictable turn-taking can complement it.

Its reach, size and actuation force still need a mock-up and usability checks. Pressing it must never arm the drive or restart motion. Play starts with the robot parked and the drive disarmed; a physical drive stop should leave the face and games available where their separate power permits. The point is to make the interaction enjoyable and accessible, not to make claims about therapeutic outcomes.

## A Physical AI laboratory

The redesign makes the other goal of Quillo clearer, too. I want to use it as an experimental platform for Physical AI: a small working system in which I can change where perception, inference and decisions happen, and explore architectural questions that also arise in industrial Physical AI applications.

ROS 2 Jazzy remains part of the proposed runtime. A lean set of nodes on the Raspberry Pi handles the bridge, bounded commands, telemetry and diagnostics. The ESP32 and independent hardware keep control and stopping local. A computer on the local network acts as the edge host for speech, vision, language-model inference, task planning and optional memory. A future remote edge or cloud service can be plugged in without replacing the robot. Basic play should not depend on a paid cloud service.

That split makes experiments with latency, jitter, bandwidth, placement of inference, energy, cost and behaviour during link loss possible. The earlier zenoh and Gazebo work is a useful starting point for these experiments. It is not a requirement to run SLAM, Nav2 or a language model on the Pi. And remote intelligence may propose actions, but it does not get authority over the local safety limits.

## Not yet done

The concept is chosen; the engineering is not. Before buying or building the new base I need to:

- Check the actual chassis revision, mounting holes, available space, wheel and caster loads, centre of gravity and stability. Test phone retention with dummy loads and representative contact, including protection of the glass and reachable wheel gaps.
- Measure both real phones' camera fields of view in the capture modes the app uses, at the proposed angles and heights. Check blind areas, screen visibility, battery condition, temperature and audio.
- Design and qualify the drive, power distribution, encoder feedback, bumper, proximity coverage and independent cutoff. The provisional cruise target is 0.25 m/s on clear hard floor, **not** a demonstrated safe operating speed. Loaded performance, stopping distance and speed limits need measurement.
- Test local watchdogs, command freshness, power and connection faults. Recovery from a fault must not automatically restart motion. The previous simulation used different geometry and a different resume policy, so its navigation and stopping results cannot be carried across.
- Test the full ROS 2 and audio/video workload, and close the complete cost with the actual required parts, fabrication, tools and delivery. The €500 accumulated cap remains; the earlier one-phone estimates are not a price for Turtle Duo.

Physical testing will progress from a restrained bench setup, to supervised floor trials away from people, to interaction only after the relevant checks pass. No new hardware capability or final affordability is claimed by this entry.

## Next step

Work out the detailed mechanical and electrical design for Turtle Duo, then check whether the complete, safe assembly fits the budget. In parallel, define the ROS 2 interfaces and the distributed inference experiments.

The form changed substantially, but the reason for building Quillo has not. The original design helped me find out what mattered. Turtle Duo is the next deliberate step: put those things in a simpler robot and leave more room to learn through software.

## References

- [Two-phone face](2026-12-14-two-phone-face.md): the original working screen split
- [Compute thermal and power check](2026-12-15-pi-case-power.md) and [ROS 2 link](2026-12-16-ros2-wifi-link.md): measured starting points
- [The base navigates in simulation on the Mac](2026-12-20-base-simulation.md): earlier synthetic results and their limits
- [Original custom base](../platform/historical/custom-base.md), [two-phone head](../design/historical/multi-screen-head.md) and [materials](../design/historical/materials.md): earlier design references, not Turtle Duo specifications
- [Original Blender render](../../renders/blender/robot_final.png) and [new concept](media/2026-12-24-turtle-duo.png)
