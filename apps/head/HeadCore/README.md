# HeadCore

> **Current — 24 Dec 2026.** Existing protocol component, not a Turtle Duo motion-safety controller. See [the current project direction](../../../README.md).

## TL;DR

This Swift component encodes and decodes messages, synchronizes clocks and manages phone connections. It governs the audiovisual interaction, not the safety of robot movement.

Swift package with the logic of the iPhone head app that does not touch the system: protocol codec, binary frame header, clock offset estimation and the session state machine. The specification is [`head-protocol.md`](../../../docs/software/head-protocol.md).

| Rule | Value |
| --- | --- |
| Swift tools version | 6.2, Swift 6 language mode (the Xcode 26 level; nothing from Swift 6.3 or 6.4) |
| Platforms | iOS 15 and macOS 12. No API newer than that, not even behind `#available` |
| Imports | Foundation only. No AVFoundation, no UIKit: the app target owns those |
| Tests | XCTest, run on the Mac with `swift test` |

## Run the tests

```sh
cd apps/head/HeadCore
swift test
```

Use the explicitly authorized current toolchain for the iOS 15-compatible package; do not infer the current machine or default Xcode from this README. The [historical toolchain spike](../../../docs/software/toolchain-spike.md) records the app-build route selected then. This review has not rerun package tests.

**Original pre-spike command example (historical, retained; not a current toolchain selection):**

```sh
DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer swift test
```

The tests read the shared corpus in [`../conformance`](../conformance); do not move the package without updating `ConformanceTests.swift`.

## Contents

| File | Purpose |
| --- | --- |
| `ProtocolError.swift` | Error and close codes, `ProtocolError` |
| `Enums.swift`, `Bodies.swift`, `Message.swift` | One `Codable` body per message type, `Message` enum, range validation |
| `Envelope.swift` | Envelope, `HeadCodec` (text frames), `SequenceCounter` |
| `BinaryFrame.swift` | 17-byte little-endian header and payload checks |
| `ClockSync.swift` | NTP-style offset and round trip, lowest-round-trip estimator |
| `LogRing.swift` | In-memory ring of 1000 log lines: `log.request` answers (`dump`) and live `log` lines (`takeLive`). Thread safe, no disk |
| `CommandTiming.swift` | What to do with `at` / `start_at`: run now, run at a phone-clock time, drop (> 1 s past) or reject (> 10 s ahead) |
| `SessionStateMachine.swift` | `hello`, `hello.ack`, clock sync, normal operation and safe state, as pure events and effects |

## How the app layer uses the state machine

The machine reads no clock and does no I/O. The app feeds it events (`connected`, `received`, `tick`, `disconnected`) with its own monotonic milliseconds and carries out the returned effects (send `hello`, start the heartbeat timer, close the microphone, and so on). Call `tick` at least every 100 ms while connected.
