# 9. Engineering and experiments: what counts as evidence?

[Guide index](README.md) · [Previous: safety and recovery](08-safety-and-recovery.md) · [Next: roadmap and status](10-roadmap-and-status.md)

If a robot stops during a fault test, has its protection passed? Only if the test establishes the required cause, timing and outcome. It might instead have stopped before the fault was injected, lost an unrelated sensor or reached the end of the fixture. A conservative stop can be desirable behavior without proving the mechanism under test.

I use experiments to distinguish these possibilities. That requires more than a successful demonstration: the question, configuration, criterion, observations and interpretation must be recoverable afterward.

## Begin with a question and a boundary

A useful hypothesis is specific enough to fail. “The network is fast” is vague. “This registered task returns correct usable results within its original deadline under this workload” identifies something measurable. Record versions, message sizes, offered rate, queue policy, device conditions, repeats and uncertainty before interpreting the result.

A **fixture** is the controlled apparatus or software arrangement used to exercise a behavior. A mock microcontroller can receive numeric commands without an actuator. A phone simulator can validate protocol behavior without a screen or speaker. A physical phone on a bench can establish observations that neither simulator provides. None automatically qualifies the mounted Turtle Duo.

Simulation is especially useful for repeatable scenarios, regression and exploring assumptions. Its contact models and sensor geometry still need physical validation. The [original base simulation](../../apps/sim-env/phase1/README.md) and [narrow-route record](../../apps/sim-env/phase1/NARROW_RESULTS.md) preserve useful experiments and failures on the earlier design. Their lidar, geometry and recovery assumptions are not current Turtle Duo instructions.

## Controls make a fault interpretable

A **positive control** proves that the intended normal path is working before a fault is introduced. If a synthetic motion goal already lost output, subsequently withholding a permit cannot demonstrate that permit loss caused the stop. A **negative test** checks that forbidden or invalid behavior is denied, but also needs proof that its attempted input reached the relevant boundary.

For a causal claim, identify the actual injection, its effect, the protection's response and the outcome. Missing a log marker is not automatically proof of a defect; nor can a missing observation be invented. If normal controls fail, the fault test can be NOT ELIGIBLE rather than a qualified rejection result.

Observers also consume resources. Logging every message can change scheduling and queue behavior. Measurement must report observer cost, lost records and which intervals are actually instrumented. Timestamps from different machines require a qualified mapping and uncertainty; half a round-trip time is an estimate, not a directly measured one-way delay.

## Read distributions and denominators

The mean can hide occasional long pauses. A median, or p50, describes the middle of a distribution; p95 and p99 describe upper percentiles. They are summaries of a particular sample, not guarantees. A small experiment with thirty observations cannot establish a robust rare-tail p99. Report the sample size, maximum, missed deadlines and uncertainty alongside percentiles.

Denominators also define meaning. A hundred received replies may conceal twenty requests that never completed. Report offered, admitted, completed, correct, on-time and actually consumed results separately. Likewise, an acknowledgment observed after goal retirement is not an applied acknowledgment for a live task.

Comparisons need controlled factors. Changing network medium while also rebooting a device and disabling its radio does not isolate a single radio effect. A favorable queue-depth result does not select a new motion policy. The [E2 root-cause analysis](../software/turtle-duo-e2-root-cause-analysis.md) preserves these attribution limits rather than reducing every delay to “Wi-Fi.”

## A concrete lesson from E1

The complete historical E1 process matrix ended at **251/260 PASS with nine FAIL** under its original criteria. Some failures were unsuccessful positive controls; others involved virtual timing. They remain failures with their original denominators.

Later investigation exposed a causal-ordering issue in the clock tests. A conservatively bounded lease could expire before the clock mapping became untrusted. Requiring a trust-failure marker before every cutoff conflicted with that preventive route. I explicitly approved **clock-a2**, which distinguishes preventive original-clock-bound expiry from abrupt trust loss during a still-valid lease. Both routes require actual causal evidence, retirement, invalid-authority denial and no automatic restart. No deadline or margin was extended.

Directed validation then passed six clock cases across those routes, with the supporting native, Linux and ROS evidence recorded in the [acceptance decision](../software/turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance). This accepted A only for the isolated reference profile and supported synthetic forward subset. It did not retrospectively change the nine failures or qualify a physical watchdog.

## A second lesson from E2

The native W0 synthetic service recorded 1080/1080 useful on-time results in its registered cycle-1 profile. That demonstrates a finite non-authority fixture, not model quality or motion-permit availability. The adopted [E2-FLOW-1 allocation](../software/turtle-duo-e2-flow-review.md) evaluates each flow against its actual responsibility while preserving old diagnostic verdicts.

Later v10 distributed controls revealed premature numeric cutoff. One old evaluator counted a completed offer and a later planned stop as PASS even though cutoff occurred first. Correcting the analysis produced 0/6 qualifying distributed controls while retaining the original verdict and frozen captures. Local short controls passed 3/3 in each of two conditions; neither result closed B. This is a measurement-analysis correction, not a new runtime measurement or an excuse to move the deadline.

These distinctions make failure useful. A repaired evaluator, approved prospective criterion and new measured result are different events. Keeping them separate lets another reader understand what changed and decide whether the evidence supports the claim.

**Explore further:** [experiment design](../software/turtle-duo-inference-experiments.md), [E1 results](../software/turtle-duo-phase2-results.md), [E2 flow results](../software/turtle-duo-e2-flow-results.md), [typed integration and timing analysis](../software/turtle-duo-e2-authority-integration.md).
