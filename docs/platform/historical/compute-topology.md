# Compute topology: where each function runs and what flows between nodes

> **Historical — 24 Dec 2026.** Original topology (including its diagram). Superseded hardware and deployment assumptions are not Turtle Duo requirements. Runtime ROS 2 remains the direction; inference off the robot does not require cloud access. The old bounded-resume rules are superseded: after a motion fault, require manual rearm and a fresh authorized goal. See the [current distributed architecture](../../software/turtle-duo-distributed-architecture.md).

## TL;DR

Archived diagram shows how the original robot divided functions among its microcontroller, onboard computer, phones, host and optional internet services. Its deployment and automatic-restart assumptions are superseded.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Map of the compute locations of the robot (onboard microcontroller and SBC, the two iPhones, the host on the home Wi-Fi, the iMac and the optional internet services), the data that flows between them, the protocol of each link and the split of functions. It consolidates what is already decided in [`custom-base.md`](custom-base.md), [`phases.md`](phases.md), [`iphone-head-sensors.md`](../../design/historical/iphone-head-sensors.md), [`head-protocol.md`](../../software/head-protocol.md) and [`onboard-policy.md`](../../software/onboard-policy.md); if they differ, those documents prevail.

**Status:** design; nothing built or measured. **Date:** 12 December 2026. **Layout shown:** variant T (light robot) in phase 4: head mounted, head linked over Wi-Fi, `head_bridge` on the host. Changes for other phases and variants are in [Variants and phases](#variants-and-phases). Items marked **[A]** are assumptions not yet stated in the other documents.

![Compute locations and data flows](compute-topology.svg)

## Nodes and split of functions

| Node | Where | Functions | Inference | Must work without Wi-Fi |
| --- | --- | --- | --- | --- |
| **ESP32-S3** | Body | Wheel PID, odometry, speed and acceleration limits, watchdog (~500 ms), bumper, edge sensors, e-stop, Talk and Stop buttons, the tilt servo [A] (and a pan servo, if added later) | None | Yes: stop, watchdog and edge stops |
| **Onboard SBC** (Pi Zero 2 W or Pi 4) | Body | ROS 2 Jazzy, lidar, camera and IMU drivers, bridge to the ESP32, lidar proximity stop, `velocity_gate`, phone charge hysteresis (40–80 %) | Phase 7 only: `learned_policy` in ONNX Runtime | Yes: proximity stop and gate |
| **iPhone 7** (`eyes`, upper, master) | Head | WebSocket server, eye rendering (both eyes), face detection, microphone with echo cancellation, TTS playout, preloaded game sounds, thermal ladder, local safe state | Face detection on the camera ISP (Vision framework optional) | Yes: gaze loop, local sounds, safe state |
| **iPhone 6s** (`mouth`, lower, rotated 180°) | Head | WebSocket server, mouth rendering (expression shape and opening from `mouth.track`); microphone, speaker and camera off | None | Shows the safe-state mouth (neutral line) |
| **Host** (MacBook Pro now, mini-PC later) | Home Wi-Fi | `head_bridge` and master clock, agent and game session, SQLite memory, STT, LLM, TTS, Nav2, SLAM Toolbox, EKF, AprilTag, docking server, media server (phase 4, off), simulation (phase 1) | STT (whisper.cpp), LLM (llama.cpp or Ollama, 3–4B quantised as a hypothesis), TTS (Piper or another Spanish voice) | Not applicable: it is the far side of the link |
| **iMac** | Home Wi-Fi, dev only | Builds, signs and debugs the head app (Xcode 26.3); supervision and Single App Mode (Apple Configurator) | None | Not present at runtime |
| **Home router** | Home | Dedicated 5 GHz SSID on a fixed non-DFS channel (149 or 44, see [`wifi-network.md`](../wifi-network.md)), Bonjour/mDNS without client isolation | None | — |
| **Internet** | Outside | Apple Developer portal (signing), web search (off by default), model and package downloads (setup), cloud GPU for training (phase 7) | Training only (Isaac Sim/Lab), never at runtime | Nothing at runtime depends on it |

**Rule of the split.** Each loop runs as close as possible to its sensor and actuator, and the slower the loop, the further from the robot it can live:

| Loop | Target | Runs on | Why there |
| --- | --- | --- | --- |
| Stop, watchdog, edges | Immediate | ESP32 | Independent of software and network |
| Proximity stop | Immediate | SBC | Must not depend on the WLAN |
| L1 · sound reflex | < 300 ms | iPhone 7 (preloaded sounds) | Wi-Fi tail latency can exceed the budget |
| L2 · gaze follows a face | < 150 ms p95 [A] | iPhone 7 | No video crosses the network |
| Navigation | ~20 Hz, tolerates tens of ms | Host (T) or SBC (M, E) | Variant T is chosen if the link measures well in phase 2 |
| L3 · conversation | ~1.1–3.6 s | Host | Dominated by the model, not the network |
| Training | Hours | Cloud GPU or RTX PC | Needs an NVIDIA RTX; the Mac does not qualify |

## Flows

Numbers match the diagram.

| # | From → to | Content | Protocol and transport | Rate or size | When |
| --- | --- | --- | --- | --- | --- |
| ① | Host (`head_bridge`) → iPhone 7 | `expression.set`, `gaze.set`, `blink`, `mic.open`/`mic.close`, `sound.play`, `tts.begin`/`tts.end`/`tts.cancel`, `video.config`, `clock.ping`/`clock.set`, `safe_state`, `log.request` | WebSocket text frames (JSON), `ws://…/head`, Wi-Fi | Events; ≤ 64 KiB per frame | Always |
| ② | Host → iPhone 7 | Robot voice (spoken output): TTS audio | WebSocket binary frames, kind `0x02`, PCM s16le mono at 22.05 or 24 kHz | ~350–390 kb/s while speaking | Per utterance |
| ③ | iPhone 7 → host | Heard voice: microphone audio after echo cancellation | WebSocket binary frames, kind `0x01`, PCM s16le 16 kHz mono, 20 ms frames | ~256 kb/s; ≤ 15 s per session | Only between `mic.open` and `mic.closed` (Talk button) |
| ④ | iPhone 7 → host | `faces` (normalised boxes, track ID, yaw, roll, capture time), `heartbeat` (battery, thermal, fps, mic state), `tts.playout`, `mic.closed`, `clock.pong`, `ack`/`error`, `log`/`log.dump` | WebSocket text frames (JSON) | Faces ≤ 15 Hz; heartbeat 1 Hz | Always |
| ⑤ | iPhone 7 → host | Debug image | JPEG in binary frames, kind `0x03` (1–2 fps), or H.264 over WebRTC published with WHIP to MediaMTX | JPEG: small; WebRTC: 0.8–1.5 Mb/s [E] | Off by default; only after `video.config` |
| ⑥ | Host ↔ iPhone 6s | Mouth commands down (`expression.set`, `mouth.track`); `hello`, heartbeat, `clock.pong` up | Same WebSocket protocol, Wi-Fi | Events; heartbeat 1 Hz | Always (phase H2 on) |
| ⑦ | Host → SBC | Nav2 `/cmd_vel` (a proposal for the gate), docking goals, head actions (tilt, charge on/off) [A] | ROS 2 over Wi-Fi; middleware to choose: `rmw_zenoh` or DDS discovery server | ~20 Hz for `/cmd_vel` | From phase 3 |
| ⑧ | SBC → host | `/scan` (~10 Hz), camera images for AprilTag, odometry, IMU, `tf`, button events, battery | ROS 2 over Wi-Fi | Lidar small; images up to a few Mb/s | From phase 3 (buttons from phase 4) |
| ⑨ | SBC ↔ ESP32 | Validated wheel speeds down; odometry, bumper, edge, e-stop and button events up | USB serial, wired (micro-ROS, `linorobot2_hardware`-style firmware) | ~20–50 Hz [A] | From phase 2 |
| ⑩ | Sensors → SBC | Lidar scan, camera frames, IMU orientation | UART (lidar), USB UVC (camera), I²C [A] (IMU) | ~10 Hz lidar | From phase 3 |
| ⑪ | ESP32 ↔ body hardware | Motor PWM out, encoder ticks in; bumper, edge ToF and buttons in; tilt servo PWM out [A] (and pan, if added later) (servo supply behind a physical stop) | H-bridge PWM, GPIO, I²C | Real time | From phase 2 |
| ⑫ | *(unused)* | The LED mouth was discarded on 12 December 2026; the mouth is drawn on the iPhone 6s and driven over ⑥. The number is kept so the other references stay valid | — | — | — |
| ⑬ | SBC → head power | Charge on/off per phone (hysteresis 40–80 %) | GPIO to a MOSFET or load switch; Lightning carries 5 V only while the head is on Wi-Fi | Rare | From phase 4 |
| ⑭ | Host → internet | Web search query | HTTPS; only the query text, no audio, names or context | On request | Off by default |
| ⑮ | iMac ↔ iPhones; iMac ↔ Apple Developer portal | App install, debugging, supervision; signing certificate and profiles | USB Lightning (dev bench); HTTPS | — | Dev time; profile renewal yearly |
| ⑯ | Cloud GPU → SBC | Trained policy as an ONNX file | Offline copy (download to a dev machine, then to the SBC) [A] | Once per model | Phase 7 only |
| — | Model and package sources → host and SBC | STT, LLM and TTS weights; ROS 2 and system packages | HTTPS | Large, once | Setup only; not drawn |

## End-to-end paths

**Talking to the robot (phase 4).** Talk button → ESP32 (⑪) → SBC → host as a ROS 2 event (⑨, ⑧) → `head_bridge` sends `mic.open` (①) and `expression.set listening` → iPhone 7 streams heard audio (③) → STT → text → agent and LLM → first sentence → TTS → robot voice (②) → iPhone 7 plays it and reports `tts.playout` (④) → `head_bridge` sends the iPhone 6s a `mouth.track` timed from that start time (⑥). In track H (bench), a key on the Mac replaces the Talk button.

**Immediate response to a stimulus.** When the stimulus is local to the head, the iPhone 7 plays a preloaded sound by itself. When it comes from the body (a button), the path is ESP32 → SBC → host → `sound.play` (①); in variant T over Wi-Fi this is ~20–120 ms typical with an uncertain tail, which is why phase 5 moves the head link to USB.

**Looking at a person.** The iPhone 7 detects the face on the ISP and moves its own pupil (loop L2, no network). It also sends `faces` (④); `head_bridge` converts them into a gaze target with a timed `gaze.set`; the iPhone 7 computes both pupils from it (①). If the person leaves the frame, the head pans and tilts toward the target within its range (servos on the ESP32, limits validated by the controller), and the agent may propose a base turn beyond ±45°, which Nav2 or the gate validates (⑦); the app never asks for motion.

**Going somewhere.** Agent `go_to(place)` → Nav2 on the host plans with `/scan`, odometry and the map (⑧) → `/cmd_vel` (⑦) → `velocity_gate` on the SBC limits it or drops it if stale → ESP32 (⑨) → wheels (⑪). Any link loss ends in a stop. Motion resumes only under the bounded-resume rule of [`command-freshness.md`](command-freshness.md) (same goal, short gap, fresh commands, Nav2 not aborted); otherwise a new goal is needed.

## Variants and phases

| Situation | What changes in the diagram |
| --- | --- |
| **Now: phase 0, phase 1, track H (bench)** | No robot: only the host, the iMac and the iPhone 7 (later the 6s) on the bench. Flows ①–⑥ and ⑮ only. Simulation on the host replaces ⑦–⑪ |
| **Phase 2** | ESP32 and motors exist; manual control from the Mac over USB serial, no SBC yet [A] |
| **Phase 5, variant T** | `head_bridge` moves to the SBC and the phones connect over USB through `usbmuxd` (same protocol). Heard voice and robot voice then travel between the SBC and the host as ROS 2 topics or actions (`/audio/mic`, `say`) over Wi-Fi; the sound reflex no longer crosses Wi-Fi |
| **Variant M (Pi 5) or E (Jetson)** | Nav2, SLAM Toolbox, EKF, AprilTag and the docking server move from the host to the SBC. ⑦ shrinks to goals (`go_to`), ⑧ to status and map summaries. Voice, LLM and memory stay on the host |
| **Phase 7** | `learned_policy` on the SBC publishes `/cmd_vel_policy` to the gate; the model arrives through ⑯ |
| **Host moves to a mini-PC** | Same role and flows; only the machine changes |

## What fails when a link fails

| Lost | The robot keeps | The robot loses |
| --- | --- | --- |
| Wi-Fi or host | Physical cut-off, watchdog, bumper and edge stops (ESP32); lidar proximity stop (SBC); gaze and preloaded sounds (iPhone 7); eyes go to safe state after 3 s with the microphone closed | Navigation (variant T), conversation, memory, second-eye sync; it stays stopped |
| SBC | ESP32 stops on watchdog | Everything above the ESP32 |
| iPhone 7 | Body and navigation | Hearing, speaking, face tracking (plan B: XVF3800 array and external speaker, only if the H1 echo test fails) |
| Internet | Everything | Web search (already off by default) |

## Open points

1. Who drives the tilt servo (and the pan servo, if added later): SBC or ESP32, and over which bus (PWM from the ESP32 is an assumption). The LED mouth no longer exists.
2. ROS 2 middleware over Wi-Fi from the Mac: `rmw_zenoh`, a DDS discovery server or a bridged VM (tested before buying block B).
3. Whether the head actions in ⑦ go as ROS 2 topics, services or actions; define them with the narrow agent API so the agent never touches the gate.
4. Measured bandwidth and latency of every flow, in phase 2 for the robot link and in H1 for the head link.

## Applicability to industrial Physical AI

- **Placement by loop, not by component.** Deciding where compute runs per loop (stop, reflex, gaze, navigation, conversation, training) gives a defensible edge versus cloud split instead of a generic "edge for latency" argument.
- **Metadata instead of media.** Sending face metadata instead of video improves privacy, bandwidth and latency at once; video stays an explicit, off-by-default debug mode.
- **Cloud as an option, not a dependency.** Internet services are only used at dev time, setup or training; the runtime is local. This is the same sovereignty question customers ask about robot fleets.
