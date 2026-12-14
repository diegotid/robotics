// swift-tools-version: 6.2
//
// HeadPerception: the logic of face detection on the eyes phone that does not touch the system:
// what a `video.config` asks for, the camera state machine, the filter that turns raw detector
// output into protocol faces, the rule for when `faces` is sent, and the capture rate meter.
//
// Compatibility rules (see docs/software/dev-environment.local.md, "Rules for any task that
// touches the app"):
//   - Tools version 6.2 at most and Swift 6 language mode.
//   - iOS 15 and macOS 12 deployment targets, no SDK 26 or 27 APIs, not even behind #available.
//   - Foundation and HeadCore only: no AVFoundation, no Vision, no UIKit. The app target owns
//     the camera and hands this package plain values (boxes, ids, angles, times). No image data
//     ever enters this package.
import PackageDescription

let package = Package(
    name: "HeadPerception",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
    ],
    products: [
        .library(name: "HeadPerception", targets: ["HeadPerception"]),
    ],
    dependencies: [
        .package(path: "../HeadCore"),
    ],
    targets: [
        .target(
            name: "HeadPerception",
            dependencies: [.product(name: "HeadCore", package: "HeadCore")]
        ),
        .testTarget(
            name: "HeadPerceptionTests",
            dependencies: ["HeadPerception", .product(name: "HeadCore", package: "HeadCore")]
        ),
    ],
    swiftLanguageModes: [.v6]
)
