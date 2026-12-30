# 10. Roadmap and current status

[Guide index](README.md) · [Previous: engineering and experiments](09-engineering-and-experiments.md) · [Next: glossary](11-glossary.md)

**Status reviewed 30 December 2026, including the 30 December E2 readiness diagnostic.** Turtle Duo has an approved concept, a conditional Rev A engineering design, existing audiovisual software and scoped laboratory evidence. It has no verified assembled-robot safety gate or movement release. The [execution roadmap](../platform/turtle-duo-roadmap.md) is the authoritative dependency map; this chapter explains how to read it.

## Four questions, four independent acceptance dimensions

| Dimension | Question | Current answer |
| --- | --- | --- |
| **A: semantics and function** | Does the supported reference software obey the exact authorization, expiry and lifecycle rules? | PASS / ACCEPTED only for isolated E1 and its supported synthetic forward subset, following clock-a2 and directed evidence. |
| **B: runtime availability** | Does the actual intended Pi/edge deployment sustain its contracts, trust, resources and recovery? | OPEN / NO-GO. Partial disconnected E2 implementation and diagnostics exist; full qualification is incomplete. |
| **C: temporal safety** | Do the real ESP lease and independent watchdog disable electrically within their applicable bounds? | OPEN. Virtual timing is not independent physical cutoff proof. |
| **D: physical integration** | Does the actual assembly meet the applicable electrical, sensing, stopping, mechanical and interaction requirements for its mode? | OPEN. No assembled Turtle Duo row S01–S14 is verified. |

There is no combined percentage that permits a strong A score to compensate for an open C or D. Nor does an open physical gate forbid every software learning activity: separately authorized physically disconnected work can address its own questions safely within its isolation scope.

## What the latest E2 work establishes

The [29 December v10 continuation](../software/turtle-duo-e2-authority-integration.md#29-december-2026--v10-actual-pimac-timing-continuation) exercised twelve short controls. The corrected distributed result is 0/6 qualifying controls. Two local conditions pass three cases each under their finite predicates. Short permit-silence-bound leases explain the observed distributed cutoffs; the traces do not uniquely assign the cause to radio, middleware or scheduling.

A [30 December readiness diagnostic](../software/turtle-duo-e2-authority-integration.md#30-december-2026--three-v10-readiness-and-dispatch-traces) added three instrumented distributed cases: 1/3 passed and 2/3 failed the corrected finite predicate. The observer changes the measurement context, and these traces do not isolate the cause or qualify sustained availability. The earlier 0/6 result and all historical failures remain unchanged.

F3 denotes task-required observations/services within E2's flow classification. It has no new eligible injection in that continuation; historical causal coverage remains 0/3. Whether a preventive-expiry route can satisfy that separate causal criterion requires my decision. E1's approved clock-a2 rule cannot be transferred to it editorially. This pending question is already recorded in the [current review, R07](../platform/turtle-duo-review.md#blockers-requiring-measurements-release-or-owner-review).

## Read arrows as prerequisites, not dates

The roadmap separates commercial/engineering release, software foundations, unpowered mechanical fit, restrained qualification, bounded floor trials and integrated demonstration. Its arrows do not authorize any of those activities. A released parts plan also needs affordability: the complete reference remains conditional and over the accumulated €500 cap, with contingency unresolved.

Other open decisions include the actual motor ratings and driver/cutoff circuit, phone retention and stability, usable sonar coverage, phone suitability and parked charging, deployed trust/recovery and representative resource/soak evidence. I cannot resolve these by choosing the most convenient catalog number, extending a lease or assuming a missing test would pass.

The minimum V1 remains parked accessible interaction plus separately qualified bounded reactive motion. Optional inference placement and post-V1 visual SLAM/Nav2 research need only qualify the capabilities actually proposed for a future release; the entire research program is not a prerequisite to every demonstration. Operation near the intended user still requires separate acceptance.

For the evolving story, follow the [build log](../log/README.md). For exact gates and decisions, return to the [roadmap](../platform/turtle-duo-roadmap.md), [safety matrix](../platform/turtle-duo-safety.md) and [review](../platform/turtle-duo-review.md).
