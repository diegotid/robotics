// swift-tools-version: 6.2
//
// HeadTransport: WebSocket server, Bonjour advertisement and the glue between the network and
// the HeadCore session state machine.
//
// Compatibility rules (see docs/software/dev-environment.local.md, "Rules for any task that
// touches the app"):
//   - Tools version 6.2 at most and Swift 6 language mode.
//   - iOS 15 and macOS 12 deployment targets, no SDK 26 or 27 APIs, not even behind #available.
//   - Network.framework and Foundation only: no AVFoundation, no UIKit.
//   - No third-party dependencies.
import PackageDescription

let package = Package(
    name: "HeadTransport",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
    ],
    products: [
        .library(name: "HeadTransport", targets: ["HeadTransport"]),
    ],
    dependencies: [
        .package(path: "../HeadCore"),
    ],
    targets: [
        .target(
            name: "HeadTransport",
            dependencies: [.product(name: "HeadCore", package: "HeadCore")]
        ),
        .testTarget(
            name: "HeadTransportTests",
            dependencies: ["HeadTransport", .product(name: "HeadCore", package: "HeadCore")]
        ),
    ],
    swiftLanguageModes: [.v6]
)
