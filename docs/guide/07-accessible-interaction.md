# 7. Accessible interaction: one input, a clear response

[Guide index](README.md) · [Previous: perception and navigation](06-perception-and-navigation.md) · [Next: safety and recovery](08-safety-and-recovery.md)

A single button can support rich interaction if its meaning is clear in the current context. It can also be confusing if the same press selects an invisible option, advances twice or waits silently for an AI response. I want Quillo's interaction to make cause and effect understandable without requiring speech or precise gestures.

## Explain the state before interpreting the press

A **state machine** describes a system as named states and allowed transitions. For a parked activity, the proposed sequence is idle → activity → waiting for a choice → feedback → idle. Help or degraded states can interrupt that sequence. Motion is separate and preempts games.

In a synthetic example, Quillo visibly offers a sound choice, accepts a press, gives an immediate acknowledgment and plays the selection. The acknowledgment tells the player “your input arrived”; it does not have to wait for model inference. If the requested capability is unavailable, the response should make that clear rather than leave an indefinite silence.

Choice scanning can offer alternatives sequentially, with generous adjustable timing and repeat opportunities. A caregiver can pause or cancel, adjust volume and timing, and approve the activity while parked. No forced time limit, competitive pressure or camera requirement is necessary for the initial cause-and-effect games. Whether the actual experience is accessible still needs observation and acceptance; intended simplicity is not user validation.

Physical switches can briefly bounce between contact states during one press. **Debounce** turns that electrical chatter into one deliberate event. Event identifiers and session context then prevent a network duplicate from becoming a second selection. A held button must not produce uncontrolled repetitions. These are related problems at different layers: contact filtering alone does not deduplicate replayed messages.

## Expression is a local capability

![Seven expressions on the historical two-screen face](../../renders/blender/robot_expressions.png)

*Historical Blender expression study: happy, sad, surprise, sleepy, wink, listening and angry. The old body and moving-head mount are superseded; only the two-screen expression idea carries forward. This is not a current mechanical render or a complete app capability list.*

The phone software already renders eyes and mouth, including neutral behavior, and the eyes role supports gaze and blink commands. “Gaze” moves drawn pupils; it does not turn a servo or rotate the base. The mouth role follows a timed mouth track. The eyes phone is the initial audio master; the lower phone is muted.

Audio and mouth animation must refer to the same utterance and a usable time basis. A reported software playback start is not automatically the instant sound reaches the room. The earlier H1 work has tools and partial bench evidence, but physical acoustic timing and mounted acceptance remain pending. A neutral mouth is the appropriate fallback when synchronization is unreliable.

## Local-first does not mean standalone

The app has preloaded local cues and can render without a cloud model. That does not establish a physical green-button game without the edge computer. In the baseline path, the green event needs the Pi/edge/bridge connection to reach the phones. A standalone parked game or explicit alternate bridge would need implementation and qualification; reconnection must not replay old selections.

While moving, the green input requests a direct local stop, regardless of the game connection. It never substitutes for the independent physical OFF or the separate manual ARM control.

## Make privacy and physical comfort part of interaction

Microphone sessions require explicit scoped choice, clear local cues and bounded duration. There is no always-listening mode. The existing `mic_open` field describes a streaming session, not physical microphone isolation: iOS voice processing may keep the input hardware active during playback while no frames are transmitted. That difference must remain visible in validation and claims.

Images, audio and transcripts are not retained by default. Camera use and model use are optional capabilities, with permission and unavailable states. Sound level, button force, reach, screen visibility, phone temperature and robot restraint matter alongside software timing. Parked play requires traction isolation and suitable physical arrangements; an intended player is never the obstacle or stress-test subject.

**Explore further:** [interaction architecture](../software/turtle-duo-distributed-architecture.md#7-accessible-audiovisual-behavior-and-charging), [HeadApp](../../apps/head/HeadApp/README.md), [HeadFace](../../apps/head/HeadFace/README.md), [H1 evidence and pending measurements](../software/head-h1-results.md).
