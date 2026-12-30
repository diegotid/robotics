# Command freshness: rejecting old velocity commands after a link outage

> **Historical — 24 Dec 2026.** The 19 December option B (automatic bounded resume after a brief outage) is explicitly superseded. A motion fault must stop the drive; restoration of communications or power must never restart it automatically. Deliberate manual rearm and a fresh authorized goal are required. Neither legacy option A nor B is the new safety specification. Preserve the simulation results below as evidence. See the [current motion contracts](../../software/turtle-duo-ros2-contracts.md) and [safety requirements](../turtle-duo-safety.md).

## TL;DR

Historical command-age experiments rejected stale velocity messages and compared recovery policies. The former bounded auto-resume option is superseded by manual rearm and a fresh authorized goal.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Draft policy for what the robot does with `/cmd_vel` commands that arrive late or in a burst after the Wi-Fi link stalls (variant T, where Nav2 runs on the host). It answers a gap found in the phase 1 simulation and leaves one decision open.

**Status:** proposal, not implemented on any robot. **Decision taken on 19 December 2026: option B (bounded resume), see below.** The simulation evidence is real; every threshold below marked **[H]** is a hypothesis to set with the phase 2 link measurements. Complements [`compute-topology.md`](compute-topology.md) (the `velocity_gate` on the SBC), [`wifi-network.md`](../wifi-network.md) and the results in [`apps/sim-env`](../../../apps/sim-env/README.md).

## The problem

Today's stop logic is receipt-based. The simulated watchdog (and the ESP32 watchdog it models, ~500 ms) counts the time since a command **arrived**, not since it was **created**. In the phase 1 link tests:

- A synthetic outage holds the messages (as a TCP queue does) and releases them when it ends. The watchdog expired as designed during the outage in every case from 1 s to 5 s, and the robot stopped.
- After the release, old queued commands arrived at once and **re-armed the watchdog**, because a command that is old on creation looks new on receipt. In the 5 s runs the extra displacement was only 1.0, 1.2 and 4.5 mm, because the robot had already stopped and Nav2 had aborted, but nothing in the design guarantees that.
- Navigation itself survived outages up to 1.75 s with 3 of 3 arrivals; at 2 s it reached the goal 1 of 3 times, because Nav2's controller refused transform data that was about 1.0 s old (its tolerance in the simulation is 0.3 s). That is Nav2 protecting itself, not a robot-level guarantee.

So the robot has a stop for **silence** but not for **staleness**. Both are needed.

## Where it lives

| Link | Stop mechanism | Why there |
| --- | --- | --- |
| Host to SBC, over Wi-Fi (flow ⑦ in `compute-topology.md`) | **Freshness gate in `velocity_gate`** (this document) | The only link that can queue and release old data |
| SBC to ESP32, USB serial | Receipt watchdog (~500 ms), unchanged | A wire does not queue minutes of commands; the gate has already filtered them |
| Variants M and E | Not needed for navigation | Nav2 runs on the SBC; no command crosses Wi-Fi |

## Proposed rules

1. **Stamp at creation.** The host adds a sequence number and a creation time to each command (a stamped message, or an envelope around `Twist`). The simulation harness already carries such an envelope and reports its age; the production form has to be chosen against the Nav2 and `rmw_zenoh` versions in use (Nav2 on Jazzy publishes plain `Twist`; check before assuming a stamped type).
2. **Reject on age.** The gate drops a command when `now - created > max_age`. Start at **250 ms [H]**: half the 500 ms watchdog, the same figure the probe uses as a pass criterion, and well above the measured one-way typical delay (about 8 to 60 ms).
3. **Reject on order.** A sequence number lower than the last accepted one is dropped. Duplicates are dropped.
4. **Do not rely on the transport to drop old data.** Whether `rmw_zenoh` honours a message lifespan or a shallow history for this topic must be checked; if it does not, the gate is the only protection. Prefer `best_effort` with depth 1 for `/cmd_vel`, since a late velocity is worth less than no velocity.
5. **Clocks.** Age needs the host and the SBC clocks within a small error. Keep `chrony` running on both (already needed for `rmw_zenoh`'s timestamp check), have the gate measure the offset against the host, and treat an offset above **50 ms [H]** as a fault: stop and report. Without this, rule 2 either rejects good commands or accepts old ones.
6. **After an expiry.** The gate zeroes the output, counts the expiry and, to leave the stopped state, needs **N consecutive fresh, ordered commands (N = 5 at 20 Hz, 250 ms [H])**, so a single lucky packet does not release a stop. This is separate from the resume decision below.
7. **Report.** Publish counters (accepted, stale, out of order, expiries, offset) so every phase 2 and phase 3 run records how often the gate acted.

Optional later: scale the allowed speed down as the age of the latest accepted command grows (a taper from full speed at 0 ms to zero at `max_age`). Not recommended in the first version; it adds a parameter that is hard to test.

<a id="decision-for-the-author-does-the-robot-resume-by-itself"></a>

## Open design decision: does the robot resume by itself?

[`custom-base.md`](custom-base.md) and [`phases.md`](phases.md) say that loss of communication means stop with **no automatic resume**. The simulated watchdog, as built, resumes on fresh valid commands, and the measured Wi-Fi had between two and five stalls over 250 ms in every one of four 1-hour runs (two on channel 112, two on channel 44; one network, one pair of machines; see [`wifi-network.md`](../wifi-network.md)). On channel 44 about two stalls per hour were long enough to trip a 500 ms watchdog (echoes delayed by 0.6 to 1.0 s, longest time without an echo 750 and 994 ms); on channel 112 the worst cases were 2.07 s and 1.7 s in the second hour, and 508 ms in the first. A strict rule would stop the robot, and wait for a new decision, every time.

| Option | Behaviour | Cost |
| --- | --- | --- |
| **A. Strict** | After any expiry the robot stays stopped until the host sends an explicit re-arm (a new `go_to` from the agent, or a button) | Safest and simplest to explain; the robot would stop for harmless 0.6 s stalls and abandon its goal |
| **B. Bounded resume (chosen)** | Fresh commands resume the **same active goal** only if the gap was at most `resume_window` (**2 s [H]**, from the 1.75 s simulated boundary) **and** Nav2 has not aborted; beyond that, or after a Nav2 abort, a new goal is required | Matches what the simulation showed Nav2 does anyway; changes the wording of "no automatic resume" to "no automatic resume of a new or aborted motion" |
| **C. Free resume** | Fresh commands always resume | Not recommended: it hides link problems and relies on Nav2 alone |

**Decision (19 December 2026): B**, with A kept as a configuration switch in the gate. The 2 s resume window stays a hypothesis: confirm or shorten it with the phase 2 link data, and do not turn B into a requirement until the simulation test below shows its measured cost. The safety wording in `custom-base.md`, `phases.md` and `compute-topology.md` was updated in the same change; loss of orientation still never resumes by itself.

## How to test it in the simulation first

1. Extend the existing link harness with a stale-release case: hold commands for 0.3, 0.6, 1, 2 and 5 s, then release them in a burst, with the gate on and off.
2. Check, on ground truth, that **no motion follows a command older than `max_age`**, and record the displacement after release (today: 1.0 to 4.5 mm without the gate).
3. Inject a clock offset of ±50 and ±100 ms between host and robot sides and check that the gate faults rather than silently accepting.
4. Repeat the outage sweep (1, 1.5, 1.75, 2 s) with option A and option B and compare arrivals, expiries and time to goal with the current numbers.
5. Keep the obstacle stop test: the local collision monitor must still stop the robot with the gate active.

**Acceptance for the draft to become a requirement:** zero commands older than `max_age` reach the motors in every run; zero displacement attributable to released stale commands; the obstacle stop unchanged; and the chosen resume option documented with its measured cost.

## Unverified

- Every **[H]** value.
- Whether `rmw_zenoh` drops queued messages by lifespan or history for this topic.
- Behaviour with asymmetric outages (the simulation holds both directions alike) and with stalls on the way up only, which the probe showed can happen.
- Behaviour on the real ESP32, the real USB link and real clocks; the simulation uses one machine's clock.
- Whether a stamped command type is compatible with the Nav2 version used in phase 3.


## Simulation results, 19 December 2026 (steps 1–4)

Implemented the robot-side simulated `velocity_gate`, default **B**, with **A**
as a parameter. The existing host envelope carries sequence, creation time and
goal ID through the unchanged replay as `std_msgs/String`. The local collision
monitor and final receipt watchdog remain downstream and unchanged. Detailed
commands, every attempt and limitations are in the [phase 1 report](../../../apps/sim-env/phase1/README.md#command-freshness-policy-19-december-2026-steps-14).

The physical matrix retained **78 attempts: 59 timing-valid, 19 invalid**. Both
overall RTF and every complete 10 s window had to be at least 0.95. All requested
slots obtained their valid repetitions except B at the 0.3 s hold: its third
repetition exhausted three timing attempts, leaving **2/3 valid**. Unit checks
passed (11 final tests); final scripted ROS checks passed **70/70**, after two
retained test-harness failures in separate earlier attempts.

No envelope over 250 ms was admitted in any physical attempt; maximum admitted
age was **131.824 ms**. In the timing-valid 5 s release trials, first-second
ground-truth displacement was **1.194 / 4.107 / 0.852 mm** without the gate and
**0 / 0 / 0 mm** with B. At 2 s it was **11.049 / 16.537 / 20.614 mm** without
and **0 / 0 / 0 mm** with B. Shorter holds include braking and legitimate fresh
resume motion: an isolated stale-only causal displacement test was not run.
Exactly **±50 ms did not fault**, following the rule “above 50 ms”; **±100 ms**
each reported a fault and admitted zero commands in timing-valid simulation runs.
Clock calibration was a separate known-offset oracle, not real network clock
estimation.

For the original 50 ms-link outage sweep, off / B / A arrivals were
**3/3 / 3/3 / 0/3** at each of 1, 1.5 and 1.75 s, and **1/3 / 0/3 / 0/3** at
2 s. B's median successful goal-time increases against the recorded gate-off
runs were **0.434 / 1.166 / 0.232 s**, with median goal-error changes of
**+12.1 / +0.2 / +8.8 mm**. A required a new goal; nine blocked actions were
observed for five seconds and then explicitly canceled, not counted as natural
Nav2 aborts. Each outage run had one gate expiry. At the shorter points B still
had two receipt-watchdog expirations including idle expiry, versus one with A;
the gate's earlier zero changed moving-watchdog counts from the historical one
to zero, without eliminating the physical stop. Both local obstacle tests
passed, with clearance **0.242409 m (B)** / **0.243778 m (A)**, zero measured
final-second drift and an unexpired watchdog at the proximity stop.

These small, nonconcurrent samples do not establish deterministic arrival rates
or isolate CPU cost. Every **[H]** threshold remains a hypothesis. Missing valid
B/0.3 s coverage, shorter-hold causal attribution, sample-scale/hard motor
deadlines, real clocks, delayed goal status, source restarts, production QoS,
asymmetric links and hardware remain unverified. Final invalid-input and
new-goal-during-motion/interrupted-recovery hardening passed unit/ROS regression but the full Gazebo
matrix was not rerun after it; those physical edge cases remain unverified.
The draft is not promoted to a hardware requirement. Work stopped after step 4.
