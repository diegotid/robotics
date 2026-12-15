// swift-tools-version: 6.2
//
// HeadAudio: the logic of the microphone, the voice (TTS) and the local sounds of the eyes phone
// that does not touch the system: the 20 ms framer, the microphone and utterance state machines,
// the playback buffer with underrun accounting, the interruption policy, the catalog of local
// sounds (synthesized, no audio files) and the latency probes.
//
// Compatibility rules (see docs/software/dev-environment.local.md, "Rules for any task that
// touches the app"):
//   - Tools version 6.2 at most and Swift 6 language mode.
//   - iOS 15 and macOS 12 deployment targets, no SDK 26 or 27 APIs, not even behind #available.
//   - Foundation and HeadCore only: no AVFoundation, no UIKit. The app target owns the audio
//     session and the engine and hands this package plain values (samples, times, flags). This
//     package never writes audio, text or identifiers anywhere.
import PackageDescription

let package = Package(
    name: "HeadAudio",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
    ],
    products: [
        .library(name: "HeadAudio", targets: ["HeadAudio"]),
    ],
    dependencies: [
        .package(path: "../HeadCore"),
    ],
    targets: [
        .target(
            name: "HeadAudio",
            dependencies: [.product(name: "HeadCore", package: "HeadCore")]
        ),
        .testTarget(
            name: "HeadAudioTests",
            dependencies: ["HeadAudio", .product(name: "HeadCore", package: "HeadCore")]
        ),
    ],
    swiftLanguageModes: [.v6]
)
