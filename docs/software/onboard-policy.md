# Onboard learned policy (system 0)

> **Historical — 24 Dec 2026.** Earlier learned-policy and docking proposal, not Turtle Duo V1 scope. Any future policy remains subordinate to independent local safety; automatic restart after motion faults is not permitted. See the [current distributed architecture](turtle-duo-distributed-architecture.md).

## TL;DR

Historical optional learned-policy proposal explores simulation training and onboard ONNX after a classical baseline; it is outside V1 and cannot replace independent local safety.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Design of a small learned policy that is trained in simulation with Isaac and runs **on board the robot in ONNX**, as the local reactive loop that complements the host agent. It is optional and comes after a working classical baseline exists. It belongs to phase 7 of [`phases.md`](../platform/historical/phases.md).

**Status:** design; nothing implemented. Claims that come from sources are linked; my own proposals are marked as **proposal**.

**Note of 23 December 2026.** The first version has no dock (`v1-scope.md` (23 Dec scope, pending publication)), so the final dock approach (P2) has nothing to approach until a dock is built. P1 (obstacle avoidance) is unaffected.

## What it is for

- **Learn the embodied / host split** with a real case: the onboard policy closes the reactive loop (10–20 Hz) and does not depend on the WLAN; the host decides goals (see [`custom-base.md`](../platform/historical/custom-base.md)).
- **Practise the full Physical AI cycle** at household scale: digital twin, reinforcement learning, distillation, export, deployment, and measurement against a baseline.
- **Fix a measured failure**, if needed, of classical navigation (for example, docking fails under certain lighting).

It does not replace safety: the policy **proposes** velocities and the system **validates** them. The stop, the watchdog, and the edge sensors stay on the microcontroller, as in the rest of the project.

## Which policies

| | **P1 · Obstacle avoidance** | **P2 · Final dock approach from image** |
| --- | --- | --- |
| Input | Reduced lidar reading (e.g. 36–72 beams), vector to the goal (distance, heading), and the previous action | Small image (e.g. 64×64 or 96×96, grayscale or RGB) and the previous action; optionally odometry |
| Output | Linear and angular velocity (v, ω) | Linear and angular velocity (v, ω) |
| Frequency | 10–20 Hz | 10–15 Hz |
| Network | Small MLP | Small CNN (or MLP on CNN features) |
| Simulated sensor | Isaac Lab RayCaster with a lidar pattern (check the exact name in the installed version) | Tiled camera (`TiledCamera`) |
| Difficulty | Lower: no rendering, cheap training | Higher: rendering, appearance gap (light, textures) |
| Classical baseline | Nav2 Collision Monitor and costmap | AprilTag and the Nav2 docking server (phase 5) |
| Order | First | After P1 and phase 5 |

## When training is justified

1. **A measured classical baseline exists.** The policy is compared with the classical solution, not with nothing. For P1, Nav2 with its Collision Monitor; for P2, AprilTag plus Nav2 docking.
2. **There is a reason.** Either a measured failure of the baseline (success rate, specific cases), or the explicit decision to do it as a learning lab. The second reason is valid, but it is declared as such and never blocks use of the robot.
3. **An RTX GPU is available.** Isaac Sim needs an NVIDIA GPU with RT cores; the project's Mac does not qualify. Options: a personal cloud instance with a spending cap and automatic shutdown, or a PC with an RTX card. No work infrastructure is used.

## Training flow (proposal)

1. **Digital twin of the base.** USD or URDF with masses, wheel radius, wheel separation, motor response, and latency measured in phase 2. Without measurements, there is no training.
2. **Environment.** One episode per attempt: a room or corridor with random obstacles for P1; a dock with random position, orientation, and conditions for P2.
3. **Teacher with privileged information (P2).** A policy trained with PPO that knows the exact dock pose (it does not use the image). It is cheap to train and fixes the desired behaviour.
4. **Student from image (P2).** A CNN that imitates the teacher using simulated images (DAgger-style distillation or behaviour cloning). This avoids learning from pixels with pure reinforcement learning, which is more expensive and unstable.
5. **Domain randomisation.** Light, floor and dock textures, camera noise and blur, camera height and angle, friction, motor delay and backlash, lidar noise. The literature on visual docking uses exactly this randomisation of lighting, textures, and sensor noise to close the simulation-to-reality gap (DVDP, references).
6. **Export.** ONNX with input normalisation built in and the action bounded in the graph. It is tested with ONNX Runtime on the Mac before touching the robot, comparing the output with PyTorch on the same inputs.

**Versions:** Isaac Lab 2.3 relies on Isaac Sim 5.1 and Isaac Lab 3.0 on Isaac Sim 6.0. There is also a path without Isaac Sim (Newton backend). Check which version is the current stable one before starting and pin it. This follows the same logic as Pollen's Microduck project (train in simulation, export to ONNX, and load on board at 50 Hz), although they use MuJoCo and PPO.

## Onboard deployment

- **ROS 2 node** `learned_policy`, which loads the ONNX model with ONNX Runtime and publishes to its own topic (`/cmd_vel_policy`), never to `/cmd_vel`.
- **Velocity gate** (`velocity_gate`): chooses between Nav2 and the policy depending on the mode, applies velocity and acceleration limits, and discards the command if it is stale. The local stop and the microcontroller watchdog remain in charge.
- **Where it runs:** on board, also in variant T; it is a reactive loop and must not depend on the WLAN. It needs measuring on a small SBC: a Pi 4 or Pi 5 should be enough for a small CNN; on a Zero 2 W, check latency and memory.
- **Latency:** a 224×224 MobileNetV2 takes about 15 ms on a Pi 5 and about 57 ms on a Pi 4 with ONNX Runtime, according to a third-party measurement; a 64×64 CNN is much smaller, but the real figure must be measured on the chosen board. Static INT8 quantisation gave about a 2.2× improvement on the Pi 4 in that same source.
- **Variant E (Jetson):** TensorRT is optional; it is not needed for these networks.

## Acceptance criteria (proposal)

| Policy | Criterion | How it is measured |
| --- | --- | --- |
| P1 | Equal to or better than the baseline on a set of scenarios not seen in training | The same 50 scenarios in simulation; then 20 real runs on the corridor → corner route under supervision; collisions, time, and stops |
| P2 | Docking success ≥ the AprilTag baseline over 50 attempts from random positions | Log per attempt; failed cases analysed; same attempts for both |
| Both | Inference latency per cycle, on the board, below half the period | Measured with warm-up and several repetitions |
| Both | The stop and the watchdog act with the policy active and the network cut | Cut test with the robot lifted, then at low speed |

**Safety fallback:** if the policy exceeds a maximum time, loses the dock marker, or its confidence drops below a threshold, the system returns to the classical baseline or stops. There are no unlimited retries.

## Risks

- **Simulation-to-reality gap in P2.** The width of the light in a home and the reflections on the floor differ from those in simulation. Mitigation: strong randomisation and an AprilTag baseline that is always available.
- **GPU cost.** Without a prior measurement, set a spending cap and automatic shutdown. The cost of a training run depends on the instance and the time and has not been estimated here.
- **Disproportionate complexity.** A policy may lose against PID plus AprilTag. This is a valid result: it is documented as evidence and not deployed.
- **Version changes** in Isaac Sim and Isaac Lab (version 3.0 is in transition). Pin versions and save the configuration with each experiment.
- **Data.** The simulation is synthetic. Real images from the home are used only for validation, are not uploaded to Git, and are deleted after the test.

## Proposed phases

1. **F7a · Measured classical baseline** (requires phases 3 and 5): success, collisions, and times with Nav2 and AprilTag.
2. **F7b · P1 twin and environment:** twin validated against one real run; P1 training.
3. **F7c · P1 on board:** node, velocity gate, and tests with the network cut.
4. **F7d · P2:** teacher, student, randomisation, export, and onboard tests against the baseline.
5. **F7e · Report:** results against the baseline, the decision to deploy or not, and what was learned.

## References

- [Isaac Lab: release notes](https://docs.nvidia.com/isaaclab/references/release-notes)
- [Isaac Lab: simulation framework for multimodal robot learning](https://arxiv.org/html/2511.04831v1)
- [DVDP: end-to-end policy for visual docking with RGB-D](https://arxiv.org/html/2509.13024v1)
- [Dai and Lee: docking with PPO and sensor fusion (MDPI Processes, 2025)](https://www.mdpi.com/2227-9717/13/9/2842)
- [ONNX Runtime with INT8 on Raspberry Pi 4 and 5 (third-party measurement)](https://zenn.dev/ux_xu/articles/ort-int8-ptq-cnn)
- [Microduck: MuJoCo policy and PPO exported to ONNX](https://github.com/pollen-robotics/microduck_rl)
- [`custom-base.md`](../platform/historical/custom-base.md), [`phases.md`](../platform/historical/phases.md), and [`diy-vs-microduck.md`](../decisions/historical/diy-vs-microduck.md)
