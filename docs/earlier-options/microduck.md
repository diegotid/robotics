# Microduck: local sound-play agent

> **Historical — 24 Dec 2026.** Earlier platform alternative; not the current Quillo build. See [the current project direction](../../README.md).

## TL;DR

Earlier Microduck concept prioritized accessible sound play, local intelligence and factory locomotion before navigation; it is not the chosen Quillo platform.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Personal robotics project. Goal: create a small companion that speaks Spanish, makes sounds and music, moves around, and responds to a simple signal. The person playing does not have to speak, choose among several commands, or use a screen. The first thing is that they can trigger another response because they want to hear it, at their own pace.

**Status:** initial design; no code yet. The prototype must be testable on a MacBook Pro M1 Pro without owning the Microduck. This document can be pushed to Git without adding personal data, private paths, or household data.

## Starting decisions

- **Keep the factory gait.** Do not train locomotion, replace the controller, or send joint positions. Add perception, navigation, and interaction on top of the manufacturer's software.
- **Local first.** No ChatGPT API, ChatGPT account, external services, or internet connection for the basic game. Downloading dependencies or weights is a preparation step, not a dependency during play.
- **One stimulus, one immediate response.** Start with a sound or a prepared phrase. Generate voice and conversation later, without making the player wait in silence.
- **The agent proposes; the controller validates.** The model does not touch motors, does not call the network directly, and has no free access to files, credentials, Apple Home automations, or system commands.
- **Robotics and conversation evolve separately.** Audio does not depend on navigation. Walking and stopping do not depend on the model, Siri, or the network.
- **No need to train a model from scratch.** The initial adaptation is tuning preferences and timings from explicit signals. Evaluate training only if a specific limitation justifies it.

## Architecture

```text
Accessible signal / test key / Apple Shortcut
                        │
                        ▼
              Session controller
              ├── immediate response ──→ local audio
              ├── preferences ─────────→ local SQLite
              ├── optional dialogue ───→ local LLM + TTS
              └── validated action ────→ robot adapter
                                          ├── simulated (first)
                                          └── Microduck (later)

Optional: ROS 2 for navigation/telemetry · web search on request
```

| Layer | Where | Responsibility |
| --- | --- | --- |
| Game, memory, and voice | MacBook in development; Linux mini-PC with Ethernet if left running at home | Session state, sounds, phrases, preferences, and access to permitted functions. |
| Motion control | Microduck | Manufacturer's gait and balance; validate the commands it receives. Local stop independent of the assistant. |
| Navigation | Local node or home-network node, later | Localisation, map, routes, forbidden zones, and status. Do not delegate the immediate reaction to a problem to a remote LLM. |
| Optional interface | iPad, Shortcuts, or Home | Trigger specific actions without becoming a requirement to play. |

A mini-PC with **16 GB** is a starting point for a small model; **32 GB** gives headroom for voice, larger models, and ROS 2. These are references, not requirements or latency guarantees. Do not buy hardware until the prototype is measured on the Mac. A Mac mini is another option if macOS matters more than ROS 2. A personal cloud server can run the same model without paying for an LLM API, but it would add server cost, internet dependency, and data outside the home. The Microduck has **1 GB of RAM** according to its datasheet: reserve it for its control, sensors, and audio, not for the conversational model.

## Phases and acceptance criteria

### 0 · Sound game on the Mac (first PR)

- New repo in **Python 3.11+**, with `uv`, `pyproject.toml`, `uv.lock`, and tests with `pytest`. Do not use Docker, ROS 2, accounts, or AI services in this phase.
- A key in the test interface triggers a sound; one synthetic WAV file and three example responses are enough. The test audio must be generated without downloading recordings. On macOS, `afplay` can be used behind an adapter; the tests do not need a speaker.
- Only one active playback. Think explicitly about what happens if the signal repeats: group accidental presses without losing the ability to request another response when it ends. No infinite queue.
- Include **stop audio** and **quit**. Stop cancels the audio and any pending response; a result that arrives late is not played.
- Log with a monotonic clock the latency between the signal and the **requested** start of the player. Do not call it speaker latency: measure the audible start separately when needed. As a prototype target, aim for the immediate sound to start in under 300 ms on the Mac and document how it was measured.
- Acceptance: the game can be started on the Mac without the Microduck or internet; a signal produces sound; it can be repeated, cancelled, and quit; the tests validate repetition, cancellation, and player failure. Implement nothing from the following phases.

### 1 · Spanish voice and local preferences

- Separate the sound bank, speech synthesis (TTS), and text generation. Test fixed phrases first. Then evaluate a small model with Ollama or llama.cpp and local voice with Piper or another option that sounds good in Spanish. Start with a quantised 3–4B model as a hypothesis, not a requirement; compare latency and quality before going bigger.
- Do not enable the microphone by default. If voice input is added, enable it explicitly and test local STT (for example, whisper.cpp). The robot's voice must remain available without speech recognition.
- Store only minimal data: sounds repeated by explicit request, pauses, volume, and editable preferences. Do not interpret silence as rejection. Include easy deletion and reset; do not store full conversations, audio, video, or transcripts by default. Explainable preferences, with no mandatory training.
- Acceptance: it answers in Spanish through the Mac speaker, works without internet, the preference survives a restart and can be deleted. Measure the first sound and the first audible phrase separately. If the LLM goes down, keep the sound bank and the prepared phrases.

### 2 · Adapt the Microduck without changing its gait

- Verify on the **commercial unit** and its firmware: development access, control API, custom audio playback, ToF sensor reading, and privacy options. Having a speaker and open software does not guarantee that the custom audio path is ready out of the box.
- Test first **seated or still**, at moderate volume: one sound, one phrase, and stop. Try the theremin mode documented by Pollen if reaching a hand toward the robot turns out to be comfortable and appealing. Do not require a specific signal.
- Use the manufacturer's documented interfaces (for example, the local `robotd` API where appropriate); wrap them in an adapter. Do not expose the local API directly to the internet. If a remote service on the LAN is needed, limit actions and authenticate it.
- Acceptance: the duck responds to the trigger without being spoken to, losing the connection causes no movement and does not resume old commands, and the basic sound game stays available when the assistant does not respond. Keep the external speaker as an alternative during integration.

### 3 · Navigating a route at home

- First route: **corridor → play corner**, on level ground, at low speed, and under supervision. Use a known destination signal (for example, a fixed marker) before tackling a map of the whole house. Do not start with face recognition or following someone between rooms.
- The person following that Pollen documents is **visual tracking**, not individual identification or searching around the house. If it must know where to go, prefer a voluntary signal or an agreed point. Any use of a camera or identification requires prior agreement; do not store or send images by default.
- For a second route, consider **ROS 2/Nav2** with a custom bridge between its nodes and the Microduck interface. Native ROS 2 has not been verified on the duck. Review odometry, sensors, and real compatibility before depending on Nav2.
- Acceptance: it reaches the agreed point and stops at a distance; if it loses orientation, meets an obstacle, the command expires, or the connection drops, it **stops instead of insisting**. At the start, do not enable stairs, narrow areas, or unsupervised autonomous movement.

### 4 · Optional extras, one at a time

- **Apple Shortcuts / Home.** First a local shortcut "Que cante el pato" ("Let the duck sing"). If seeing it in Home is of interest, expose limited actions through Home Assistant + HomeKit Bridge. Do not assume native HomeKit or Matter support. Never make Home the emergency stop.
- **Web search.** Explicit function, disabled by default. Send only the necessary query, not audio, names, preferences, or private context. Results are untrusted data and cannot order robot actions.
- **Edge.** Compare the same interaction on the mini-PC and on a remote node, with simulated latency and outages. Measure time to first audio, time to the phrase, failures, and what local mode keeps. No credentials, data, or work infrastructure.
- **Selective training.** Evaluate a small detector only if there is a specific signal that rules or an existing model do not recognise reliably enough. It is not a requirement for voice, memory, navigation, or the first version.
- **Simulation.** MuJoCo on CPU allows testing an already trained policy on Apple Silicon. The massive training documented by Pollen uses CUDA; Isaac Lab + Newton offers another sim-to-real path with ONNX. Neither is needed for the MVP or for reusing the factory gait.

## Context and deferred decisions

- **Chosen hardware: Pollen Robotics Microduck.** It combines a small mobile character, sensors, speaker, and an open platform. The pre-order notice that motivated this plan placed new orders after April 2027; it is not a confirmed shipping date. That is why phases 0 and 1 do not depend on buying it. PuppyPi Pro (ROS 2 quadruped), MentorPi M1 (navigation rover), and Bittle X V2 (programmable pet) are references, not compatibility targets.
- **ChatGPT Plus and Dot are not the backend.** A commercial API would be another integration and another cost. No public API is assumed for connecting a personal Dot or transferring its memory. This project uses its own memory and prioritises a local model. If a provider is evaluated later, do it through an optional adapter with the same privacy limits.
- **Do not replace the existing communicator.** The game and assisted communication are different projects. If an iPad client is tested later, it should be an optional trigger and not a mandatory step to use the robot.
- **Avoid advance purchases.** Test the sound and the first phrase on the Mac first; use the observed latency to choose the permanent machine. A PC with an NVIDIA GPU would make sense only as a separate purchase if locomotion or other CUDA models are to be trained.

## Suggested initial structure

```text
README.md
pyproject.toml
uv.lock
src/duck_agent/
  __main__.py
  session.py
  audio.py
  robot.py
tests/
  test_session.py
.gitignore
```

`session.py` must not depend on hardware. `audio.py` and `robot.py` define small interfaces with fake implementations for tests. Avoid creating ROS, training, or deployment folders until a phase needs them. Ignore local databases, logs, real media files, model weights, and secrets in Git. Use only synthetic data in fixtures and demonstrations.

## First assignment for Codex

Paste this into a session opened in the new repo:

> Read README.md and any applicable AGENTS.md. Implement only phase 0: a local sound-play prototype for macOS on Apple Silicon. Inspect the repo first and keep existing changes. Use Python and uv; build a CLI that lets me trigger a sound, repeat it, and stop it. Separate the session logic from the player and from the simulated adapter, use synthetic data, and add hardware-free tests for playback, repetition, cancellation, and error. Make sure a pending audio does not play again after cancelling. Do not use internet at runtime, microphone, camera, LLM, ROS 2, HomeKit, or a real robot. Do not read other repos, do not buy hardware, and do not commit or push automatically. Run the tests and leave in the README the verified commands to try it on the Mac, how it measures latency, and what remained unverified. If you have no speaker, separate the automated result from the audible check that I will do.

## References

- [Microduck: specifications and official datasheet](https://store.pollen-robotics.com/products/microduck)
- [Microduck code and architecture](https://github.com/pollen-robotics/microduck)
- [Manufacturer commands: audio, theremin, and tracking](https://github.com/pollen-robotics/microduck/blob/main/docs/robot/cheatsheet.md)
- [Pollen: gait simulation and training in MuJoCo](https://github.com/pollen-robotics/microduck_rl)
- [NVIDIA and Hugging Face: Microduck in Isaac Lab + Newton](https://huggingface.co/blog/nvidia/microduck-isaac-lab-sim-to-real)
- [Nav2: mapping and localisation](https://docs.nav2.org/rolling/configuration_and_development/first_time_robot_setup_guide/sensors/mapping_localization/)
- [llama.cpp: local inference](https://github.com/ggml-org/llama.cpp)
- [Home Assistant: local voice](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/) and [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/)
