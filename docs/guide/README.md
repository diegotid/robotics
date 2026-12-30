# Understanding Quillo Turtle Duo

Quillo is a small robot project with two connected ambitions: accessible play and learning how intelligence can work across physical devices. This guide explains the ideas behind it, from keeping two phones upright to deciding whether a delayed message may still be used. You do not need to know robotics, electronics or artificial intelligence before starting.

Read the chapters in order for a progressive introduction. Each also introduces the terms needed for its own subject and links to the engineering references that contain the exact requirements. First-person passages describe my project decisions and learning goals. Examples explicitly described as synthetic illustrate reasoning; they are not new test results.

## Reading route

| Chapter | The question it develops |
| --- | --- |
| [1. Meet Quillo](01-meet-quillo.md) | What am I building, and what does the current design actually establish? |
| [2. Mechanics](02-mechanics.md) | How can a small robot move, stay upright and hold its face securely? |
| [3. Electronics and power](03-electronics-and-power.md) | How do energy, commands and independent cutoff differ? |
| [4. Software and communications](04-software-and-communications.md) | Which computer owns each job, and when is a message still usable? |
| [5. Physical AI](05-physical-ai.md) | Where should intelligence run, and how does it remain separate from authority? |
| [6. Perception and navigation](06-perception-and-navigation.md) | What do sensors tell us, and what remains unknown? |
| [7. Accessible interaction](07-accessible-interaction.md) | How can one input produce a clear, predictable experience? |
| [8. Safety, authorization and recovery](08-safety-and-recovery.md) | What must agree before motion, and what happens after a fault? |
| [9. Engineering and experiments](09-engineering-and-experiments.md) | What does a test demonstrate, and how do we learn from a failure? |
| [10. Roadmap and current status](10-roadmap-and-status.md) | What has been accepted, and what must still be demonstrated? |
| [11. Glossary](11-glossary.md) | Where can I look up an unfamiliar term? |

Two examples connect the chapters: pressing the green button during a parked activity, and a caregiver explicitly authorizing one bounded movement primitive in a synthetic scenario. The first teaches interaction; the second teaches authority. Neither represents a physically qualified integrated Turtle Duo behavior.

For interaction first, read 1 → 7 → 8, then return to the technical chapters. For distributed systems, read 1 → 4 → 5 → 9 → 10, using 8 for the safety boundary. The [build log](../log/README.md) provides the complementary chronological story. For the project overview, return to the [main README](../../README.md); the [documentation index](../README.md) separates current engineering references from historical designs and experimental evidence.

## How to read claims in this guide

**Reviewed 30 December 2026, including the 30 December E2 readiness diagnostic.** The Turtle Duo concept is approved. Rev A is a proposed/calculated engineering design. Existing phone software and disconnected laboratories provide scoped evidence. A is accepted only for the isolated E1 reference profile and supported synthetic forward subset; B remains OPEN / NO-GO, and C and D remain OPEN. No assembled Turtle Duo safety test has passed.

This guide teaches the design; the [technical baseline](../platform/turtle-duo.md), [safety requirements](../platform/turtle-duo-safety.md), [contracts](../software/turtle-duo-ros2-contracts.md) and [roadmap](../platform/turtle-duo-roadmap.md) retain authority for their requirements. A chapter, diagram, software PASS or complete design does not authorize purchases, fabrication, energizing, movement or operation near people. The project retains its accumulated €500 cost limit and requires explicit release at the applicable gates.

The distinction is part of the subject itself: understanding a robot includes understanding what we have not yet proved about it.
