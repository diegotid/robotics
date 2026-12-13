// swift-tools-version: 6.2
//
// HeadFace: shapes, animation and geometry of the eyes and the mouth. No UI code.
//
// Compatibility rules (see docs/software/dev-environment.local.md, "Rules for any task that
// touches the app"):
//   - Tools version 6.2 at most and Swift 6 language mode.
//   - iOS 15 and macOS 12 deployment targets, no SDK 26 or 27 APIs, not even behind #available.
//   - Foundation and HeadCore only: no SwiftUI, no UIKit. The app target draws the points.
import PackageDescription

let package = Package(
    name: "HeadFace",
    platforms: [
        .iOS(.v15),
        .macOS(.v12),
    ],
    products: [
        .library(name: "HeadFace", targets: ["HeadFace"]),
    ],
    dependencies: [
        .package(path: "../HeadCore"),
    ],
    targets: [
        .target(
            name: "HeadFace",
            dependencies: [.product(name: "HeadCore", package: "HeadCore")]
        ),
        .testTarget(
            name: "HeadFaceTests",
            dependencies: ["HeadFace", .product(name: "HeadCore", package: "HeadCore")]
        ),
    ],
    swiftLanguageModes: [.v6]
)
