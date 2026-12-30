# HeadTransport

> **Current — 24 Dec 2026.** Existing head transport component; not a drive-control or safety contract. See [the current project direction](../../../README.md).

## TL;DR

The phones announce themselves on the network and accept a single connection from the control app. Communication and disconnection behavior are tested for audiovisual interaction, not motor control.

Network side of the head app: WebSocket server, Bonjour advertisement and the glue between the network and the [`HeadCore`](../HeadCore) session state machine. Protocol: [`head-protocol.md`](../../../docs/software/head-protocol.md).

## Contents

- `SessionDriver`: executes the effects of `SessionStateMachine` (send `hello`, answer pings with phone timestamps, apply `clock.set`, heartbeat, safe state, close codes). It has no timer, thread or socket: the owner calls `tick()` at least every 100 ms, and the phone clock is injected. This is where almost all the logic is tested.
- `SessionOutput` and `SessionHost`: the two protocols the app implements. `SessionHost` is where the face, camera and audio code will plug in (pieces 3 to 6); the transport never imports UIKit or AVFoundation.
- `HeadServer`: `NWListener` with the WebSocket protocol, Bonjour `_robohead._tcp` (TXT `role`, `proto`, `app`), the one-connection rule (a second bridge completes the handshake and is closed with `4001`) and a 50 ms timer that drives `tick()`.

## Use

```swift
let server = HeadServer(
    configuration: .init(role: .eyes, appVersion: "0.1.0"),
    host: myHost  // implements SessionHost
)
try server.start(onReady: { port in /* log it */ })
```

Replies to commands go through the driver, which the host receives in `sessionOpened(driver:)` on every connection (keep it weakly and use it only on the transport queue): `driver.send(.ack(Ack(ok: true)), re: envelope.seq)`. The app's implementation is `HeadSessionHost` in [`HeadApp`](../HeadApp).

## Test

**Status review — 30 December 2026:** [HeadApp's dated records](../HeadApp/README.md#verified-and-not-verified) and the [two-phone bench milestone](../../../docs/log/2026-12-14-two-phone-face.md) subsequently document app builds, Bonjour/handshake and selected iOS behavior. The original implementation notes below retain their narrower as-written scope; they do not mean those later checks never happened. Deployment authentication and mounted integration are still unqualified.

```
cd apps/head/HeadTransport
swift test
```

Same rules as `HeadCore`: tools 6.2, Swift 6 mode, iOS 15 and macOS 12, no SDK 26 or 27 APIs, no dependencies besides `HeadCore`.

Verified automatically: `SessionDriverTests` (fake socket and manual clock) and `HeadServerTests` (a real `NWConnection` client over the loopback interface, with Bonjour switched off). Nothing was compiled where this code was written; the first `swift test` on the MacBook Pro and on the iMac is the real check.

Not verified: Bonjour discovery from another machine (needs the app on a phone or a second Mac), and behaviour on iOS 15 itself.

## Known limitations

- The server cannot enforce the path `/head` (D14 in the [conformance notes](../conformance/README.md)).
- A close frame carries the code but not the reason text.
- Historical sequencing note: this package was written before H0; the [subsequent toolchain/phone evidence](../../../docs/software/toolchain-spike.md) records that gate passing. New device provisioning or mounted integration still needs its own authorization; this old sequencing note does not reopen H0.

## `perform`

`HeadServer.perform(_:)` runs a closure on the server's own queue, in order with the rest of the transport work, even before `start()`. The app uses it so the camera logic (which is not thread-safe) shares the queue of the session driver.
