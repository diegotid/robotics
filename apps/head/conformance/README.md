# Head protocol conformance corpus

Synthetic JSON messages shared by the two implementations of [`head-protocol.md`](../../../docs/software/head-protocol.md):

- the Swift package [`HeadCore`](../HeadCore) (`swift test`), and
- the Python package [`head_bridge`](../../head-bridge) (`pytest`).

Both run every file here, so the app and the bridge cannot drift apart. The Python tests also check that [`head-protocol.schema.json`](../../../docs/software/head-protocol.schema.json) accepts exactly the valid files and rejects every invalid file that is JSON.

## Layout

| Folder | Content | Expected result |
| --- | --- | --- |
| `valid/` | One or more examples of each of the 26 message types, plus edge cases (`seq` at its maximum, unknown fields) | Decodes without error and survives an encode and decode round trip |
| `invalid/` | Defective messages, one defect per file | Rejected with the error code in the first four characters of the file name |

Example: `invalid/1004-gaze-yaw-out-of-range.json` must be rejected with error `1004`. Add a case by dropping a file in the right folder; no test code changes.

The files contain only synthetic data. No device identifiers, addresses or credentials.

## How the error codes are assigned

The specification lists the codes but does not say where the "envelope" ends and the "field" begins. Both implementations use this order, and the file names above encode it:

1. Text is not valid JSON, or not a JSON object: `1002`.
2. `v` missing or not an integer: `1002`. `v` an integer other than 1: `1001` (checked before every other field, because another major version may change them).
3. `type`, `seq`, `t` or `body` missing or of the wrong type, `seq` outside 1 to 4294967295, `t` negative, `re` present but outside 1 to 4294967295, `body` not an object: `1002`.
4. `type` is not one of the 26 known types: `1003`.
5. Anything wrong inside `body`, including a missing `re` on `ack`, `clock.pong` and `log.dump`: `1004`.
6. Text frame larger than 64 KiB: `1005` (not covered by files; tested in code).

## Interpretation decisions

These points are not settled by the specification. They are implemented as listed. The author accepted D1 to D11 on 12 December 2026; review them first when testing with the real phones (H1). If one changes, change both implementations and this list.

| # | Question | Decision implemented |
| --- | --- | --- |
| D1 | Error code for envelope defects versus body defects | The order above |
| D2 | A known type received from the wrong side (for example the app receives `hello`) | Answer `error 1003` with `re`, keep the connection, never answer an `error` with an `error` |
| D3 | Error code for a malformed binary header (short, unknown `kind`) | `1004`. The 256 KiB limit counts the whole frame, header included |
| D4 | Which messages end the safe state ("the next valid command") | Commands that change face, audio or video: `expression.set`, `gaze.set`, `blink`, `mouth.track`, `mic.open`, `sound.play`, `tts.begin`, `video.config`. Not `clock.*`, `hello.ack`, `mic.close`, `tts.end`, `tts.cancel`, `log.request`, otherwise the keepalive ping would end the safe state one second after it began |
| D5 | Heartbeat during the safe state | It keeps running, otherwise the bridge would close the link with `4002`. It starts at the first `clock.set` |
| D6 | Link timeout before `hello.ack` | The default 3000 ms applies from the moment the bridge connects |
| D7 | Which clock samples feed `clock.set` | The sample with the lowest round trip among the last 8. `error_ms` is half the round trip of that sample. The bridge keeps its own `t0` in microseconds; the `t0` in the ping is the same value truncated to milliseconds and serves only to match the pong. The offset is rounded down. Samples with inconsistent timestamps are discarded |
| D8 | When the bridge sends `clock.set` | After the first burst of 5 pings, then after every 10 s ping. Keepalive pings feed the estimator but do not trigger a `clock.set` |
| D9 | Explicit `null` in an optional field | The schema rejects it. The Swift decoder is lenient and treats it as absent. The bridge, which validates with the schema, is strict |
| D10 | Maximum string length | Counted in Unicode code points, as JSON Schema does |
| D11 | Timeouts the specification does not give (bridge waits for `hello`, for the pongs) | 5 s and 2 s, configurable in `BridgeConfig` |

### Added with `HeadTransport` (proposed, not yet accepted)

| # | Question | Decision implemented |
| --- | --- | --- |
| D12 | Does a binary frame, or a text frame that fails to decode, keep the link alive? | Yes (`SessionEvent.activity`). A long TTS utterance is only binary frames and must not trigger the link timeout. Only an actual silence ends the link |
| D13 | Binary kinds accepted from the bridge | Only `0x02` (TTS PCM). `0x01` and `0x03` travel app to bridge; from the bridge they get `error 1003`, as in D2 |
| D14 | Path `/head` and close reason | Network.framework does not expose the request path to a server, so the app accepts any path (the bridge always uses `/head`). It cannot send a close reason either, only the code |

### Added with the log ring buffer (proposed, not yet accepted)

| # | Question | Decision implemented |
| --- | --- | --- |
| D15 | What does `dropped` in `log.dump` count? | Lines the ring overwrote since the app started (it is cumulative, not per request). Lines left out by `max_lines` or `min_level` are not counted |
| D16 | When does the app send `log` on its own? | For `warn` and `error` lines, at most 10 per heartbeat period, plus one `warn` line saying how many were skipped. Everything stays in the ring for `log.request`. The protocol does not say when to send `log`, so this is the app's choice |

### Added with the camera and face detection (proposed, not yet accepted)

| # | Question | Decision implemented |
| --- | --- | --- |
| D17 | When has a face list "changed"? | When the set of `track_id` differs, a box edge moves more than 0.01 (normalized) or yaw or roll moves more than 5 degrees, always compared with the last list **sent**, not the last frame seen. Otherwise a list is repeated every 500 ms. The protocol does not define the tolerances |
| D18 | Sign of `yaw_deg` and `roll_deg` | Apple does not document it and the protocol did not say. Now defined in the protocol: yaw positive to the person's left, roll positive toward the person's right shoulder. Measured on the iPhone 7: the ISP gives roll positive toward the left shoulder (inverted with `AngleConvention.frontISP`) and yaw only as a magnitude (positive to both sides), so its direction is unknown. Seen on the iPhone 7: `yaw` comes in steps of 45 degrees (0, 45, 90) and `roll` in coarse steps too (-30 seen) |
| D19 | Empty list when the camera stops | If faces were last reported, one empty list is sent before the camera stops (safe state, `faces: false`, link loss), so the bridge never keeps a face that is gone |
| D20 | `confidence` | `null`: the ISP face detector gives no score |
| D21 | When is `faces.isp` declared? | After the first successful activation on this iOS version (stored in `UserDefaults`), because the metadata types depend on the camera input, which needs the permission. Until then only `camera.front` is declared and `video.config faces` is answered by trying |
| D22 | How is a refusal of `video.config` sent? | As `ack` with `ok: false` and the code (3002, 3001, 3005), not as a separate `error`. The `ack` of the first activation waits for the permission prompt, so the bridge uses a 30 s timeout. A failure while running is an unsolicited `error` 3001 and `fps` drops to 0 |

## Not covered by this corpus

- Sequences and timeouts: tested in `SessionStateMachineTests.swift` and in the bridge tests with the phone simulator.
- Binary frames: tested in `BinaryFrameTests.swift` and `test_binary.py`.
- Rules that need a clock (`at` more than 1 s in the past is dropped, more than 10 s ahead is rejected with `1004`): tested in the bridge and the simulator.
