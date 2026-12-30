# 5. Physical AI: intelligence across devices

[Guide index](README.md) · [Previous: software and communications](04-software-and-communications.md) · [Next: perception and navigation](06-perception-and-navigation.md)

Suppose Quillo is shown a synthetic picture and asked what object it contains. The task might run on a phone, the local edge computer or an approved remote worker. The answer can be correct in every location while the experience differs: one response arrives immediately, another waits in a queue, and another arrives after the activity has ended.

This is the project's central distributed Physical AI question: where should a capability run under the actual constraints of a physical interaction?

## Intelligence is one part of a feedback system

A robot senses, interprets, decides and acts, then senses again. This forms a **feedback loop**: the outcome influences the next decision. A wheel controller might compare measured wheel speed with a bounded target and adjust its output. An object detector might estimate that a visible shape belongs to a class. These jobs operate on different timescales and tolerate different kinds of uncertainty.

**Training** adjusts a model using data. **Inference** uses the resulting model to produce an output from a new input. A language model generates plausible text; a detector produces boxes and classes; speech recognition estimates words from audio. Their outputs require task-specific validation. A correctly structured JavaScript Object Notation (JSON) response does not prove an object was classified correctly, and correct classification does not establish safe floor clearance.

I separate these model capabilities from motion authority. A model may suggest “offer a short forward movement” as a bounded semantic intention. A trusted caregiver must explicitly confirm an admissible goal, and Pi, ESP and independent hardware retain their checks. Neither a persuasive sentence nor a confident score creates a grant or overrides a sensor veto.

The local classical controller remains the V1 execution baseline. A learned policy can be studied in simulation or **shadow mode**, where its proposals are recorded and compared without controlling actuators. Comparing proposals is a research activity; enabling a new physical proposal source requires its own review.

## Model, worker and broker are different things

A **model** is the learned computation. A **worker** is a running service that hosts a capability and its runtime. The proposed **broker** receives a typed task and chooses an eligible worker according to compatibility, health, privacy, deadline, resource use and cost policy.

The existing [inference-dispatch diagram](../software/diagrams/inference-dispatch.md) shows that logical design. Follow a request through policy checks before worker selection. Then follow a result through freshness, context and quality checks before consumption. The optional semantic-suggestion branch still passes through separate caregiver confirmation and the local motion boundary.

This is not evidence that the full broker or every provider is deployed. Production models, optional phone/Pi workers and remote endpoints remain unselected or unqualified. The native W0 fixture exercises synthetic service behavior; it is not a vision or language model.

The edge is the nearby computer outside the robot that performs heavier work. A remote edge or cloud service is farther across a network and outside the robot's trust boundary. Moving a task means selecting a compatible preinstalled worker, not moving the physical safety loop or transferring hidden conversational state without a contract.

## Compare the whole path

End-to-end latency includes input capture/preparation, transfer, queue waiting, compute, return and result validation. A fast accelerator can lose its advantage if transfer or queueing dominates. **Throughput** counts completed work per unit time; **latency** measures how long an individual request takes. High throughput can coexist with poor interactive latency when requests wait behind one another.

**Jitter** describes timing variation. A predictable moderate delay may support a clearer activity than occasional very fast responses mixed with long unexplained pauses. Tail measurements and missed deadlines matter alongside averages.

A fair placement comparison holds the task, model weights, preprocessing and quality criterion constant where supported. Comparing a tiny phone classifier against a larger edge detector changes both model and location. That can be a useful quality trade-off study, but it does not isolate the effect of offloading. Unsupported combinations should remain explicitly unsupported.

Energy and resources also influence placement. Optional Pi inference competes with the lean robot runtime, so it remains parked and resource-gated. Native edge acceleration cannot be assumed available inside a Linux virtual machine. Device temperature can reduce sustainable performance even when a short benchmark looks good.

## A correct answer can still be unusable

In a synthetic example, picture request 17 belongs to interaction epoch A. The player cancels, and epoch B begins. A worker then returns a perfectly correct label for request 17. The broker must discard it: using it would let the old activity alter the new one.

The same applies to a result after the original deadline, a canceled attempt or revoked data permission. A fallback is allowed only within the original request's remaining budget and policy. When nothing eligible remains, a preloaded cue, deterministic rule or explicit unavailable result is preferable to an unbounded retry. No inference retry is a movement retry.

Data locality is a separate constraint. Metadata can still reveal something personal; “small” does not mean safe to upload. Remote experiments default to synthetic or public test inputs, need explicit permission and cannot create paid spend. Camera and microphone content are not retained by default. Metrics can record timings and counts without recording a person's image, voice or words.

I want to learn which placements remain useful under these constraints, including failure and cancellation. The answer may be a modest local capability rather than a larger remote one. That is a valid engineering outcome, and it leaves motion safety in the same local layers.

**Explore further:** [inference architecture](../software/turtle-duo-distributed-architecture.md), [provider contract](../software/turtle-duo-ros2-contracts.md#7-inference-provider-abstraction-independent-of-ros-transport), [experiment method and workloads](../software/turtle-duo-inference-experiments.md), [synthetic service evidence](../software/turtle-duo-e2-flow-results.md).
