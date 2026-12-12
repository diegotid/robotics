// swift-tools-version: 6.2
//
// HeadCore: protocol, clock and session logic of the iPhone head app.
//
// Compatibility rules (see docs/software/dev-environment.local.md, "Rules for any task that
// touches the app"):
//   - Tools version 6.2 at most and Swift 6 language mode: no Swift 6.3 or 6.4 features.
//   - iOS 15 and macOS 12 deployment targets, no SDK 26 or 27 APIs, not even behind #available.
//   - Foundation only: no AVFoundation, no UIKit. The app target stays thin and owns those.
import PackageDescription

let package = Package(
    name: "HeadCore",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
    ],
    products: [
        .library(name: "HeadCore", targets: ["HeadCore"]),
    ],
    targets: [
        .target(name: "HeadCore"),
        .testTarget(name: "HeadCoreTests", dependencies: ["HeadCore"]),
    ],
    swiftLanguageModes: [.v6]
)
