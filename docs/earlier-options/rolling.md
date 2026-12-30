# Wheeled Duck

> **Historical — 24 Dec 2026.** Earlier concept; not the current Quillo build. See [the current project direction](../../README.md).

## TL;DR

Earlier wheeled companion concept separated accessible sound play from chassis choice and proposed staged expansion to speech and movement; Turtle Duo is the later selected design.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Small, programmable home robot for playing with music, sounds, and phrases in Spanish. The first test does not need a robot: it is enough that a person can trigger a sound on the Mac without speaking, reading a menu, or getting a complex gesture right.

**Status:** starting proposal. No hardware has been chosen, bought, or validated. This project does not depend on the Microduck and does not try to imitate its gait.

## What we want to test

- A comfortable, repeatable action triggers an immediate sound. Repeating it makes the duck sound again, without waiting for a conversation to finish.
- Sound, music, and short phrases are the game. Generated voice, memory, and movement can enrich it, but they are not requirements to start.
- Volume and stop are always within reach. Silence or lack of response does not mean rejection: only explicit signals count. We do not record audio, video, or personal data by default.
- The activation mode can change without rewriting the game: a key for development, a button or a distance sensor later, depending on what proves most comfortable in a real test.

## First milestone: one sound on the Mac

Use Python 3.11+, `uv`, and `pytest`. The console is enough: **Space** plays a sound, **Esc** stops it, and **Q** quits. On macOS, use `afplay` as the first audio adapter and a short test WAV generated locally. Input must not require Enter. Do not use microphone, camera, LLM, account, ROS 2, or network during execution; installing the initial tools or dependencies may require a connection.

| Behaviour | Acceptance criterion |
| --- | --- |
| Activation | One key press plays the sound once. Holding the key down must not accumulate playbacks; document how keyboard repeat is limited. |
| New press during a sound | Restarts the sound, without overlapping or queuing old audio. |
| Stop and quit | Esc cuts the sound and discards what is pending. Q and Ctrl+C stop playback and restore the terminal. Another press after Esc works again. |
| Latency | Target: under 300 ms until the sound is heard on the Mac. Log separately the time until playback is requested: it is not the same as measuring when it is heard. |
| Validation | Automated tests with simulated audio and a manual audible check on macOS. Do not treat as verified what only the simulated tests cover. |

First play session: offer two sounds at different moments and observe whether repeating feels appealing, without asking the person to choose between on-screen options. The important result is whether the activation is comfortable and the sound invites play, not how many features have been added.

## Architecture: the game does not depend on the chassis

```text
Input (key → button or distance) → game session → audio output
                                 └→ local voice and preferences (optional)

Motion control → limited speed, stop, and watchdog on the robot
```

- **Core:** handles activation, stop, and output. It does not know whether it is talking to the Mac, a speaker, or a robot. Physical adapters are added later.
- **Host computer:** a Mac for the prototype. If it is worth having it always available, a home mini-PC on the local network for voice, memory, and navigation. Explicit, editable preferences; do not store full conversations by default.
- **On board:** wheel control and a stop independent of the host. If valid commands do not arrive in time, stop and do not resume automatically. The voice agent does not command motor power or override the stop. Keep the basic sounds usable without the cloud.

## Proposed hardware, models not yet chosen

| Block | What to look for |
| --- | --- |
| Base | Two drive wheels and a passive support, low centre of gravity, and protected wheels. Encoders if we later want to control trajectories. |
| Control | Microcontroller with a compatible motor driver. Before ordering: check voltage, stall current, control logic, and connectors in the datasheets. |
| Power | Compatible battery and charger, an accessible physical switch, and adequate protection. Fix the battery and cables so they do not shift or rub the wheels. |
| Input and audio | Speaker and accessible activation. Try a button or a distance sensor first for a theremin-style game; there is no need to buy both. |
| Protection and look | ABS enclosure screwed to the chassis, soft bumper, and a light, removable cover. EVA foam works for testing the silhouette. If a custom shape is of interest, order a PETG print; do not buy a printer for the prototype. |

Before buying, prepare `bom.md` with references, quantities, datasheets, compatibilities, total price delivered in Spain, and alternatives. Do not buy or treat as validated anything that still depends on the play test or on a physical measurement.

## Roadmap

1. **Phase 0 · Game on the Mac.** One sound and one stop. After the test, decide whether to add a recorded phrase, change the activation, or adjust the sound.
2. **Phase 1 · Tabletop duck.** Move the game to a real button or sensor and test speaker, volume, and shell without motors. Add local Spanish voice and preferences only if they add to the game. The immediate sound response does not wait for the voice or language model.
3. **Phase 2 · First movement.** Assemble the base and verify the physical cut-off, the speed limit, and the stop on loss of communication. Test first with the wheels lifted, then at low speed, with supervision and in a clear area, without stairs. Start with manual control; keep the game available with the robot stopped.
4. **Phase 3 · A route at home.** Go to an agreed point and stop if lost or blocked. Start with odometry and simple references; evaluate ROS 2/Nav2 when a real route justifies it. The camera, searching for people, and home automation stay out of the prototype.
5. **Later · AI if it solves something specific.** Do not train locomotion for a wheeled chassis. Consider a small model only if a measurable problem remains, such as recognising an accessible signal that a simple sensor does not capture reliably. No identifiable data in Git.

## Suggested initial structure

```text
README.md
pyproject.toml
src/wheeled_duck/
  __main__.py
  game.py
  audio.py
tests/
```

Do not create packages for sensors, navigation, or voice yet. Document the real start command and the test command when the code exists. Keep credentials, recordings, photos, and personal configurations out of the repository.

## First assignment for Codex

> Read this README and implement only phase 0 in this repository. Use Python 3.11+, uv, and pytest. Create a local CLI for macOS: Space plays or restarts a short WAV, Esc stops it without leaving audio pending, and Q quits. Generate the WAV without downloads and separate the game core from the audio adapter. Make Ctrl+C also clean up the player and the terminal. Add tests with simulated audio for activation, repetition, stop, resume after stop, and quit. Document how to start it, test it, and check the result by ear. Run the available tests and distinguish what was verified from what needs a manual test. Do not add hardware, ROS 2, AI, camera, microphone, or network services. Do not buy anything, do not touch other repositories, and do not commit or push. When finished, give me the exact command to try it myself on the Mac.
