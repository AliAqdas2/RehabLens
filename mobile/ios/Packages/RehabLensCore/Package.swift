// swift-tools-version:5.9
import PackageDescription

// Pure Swift logic shared by the app, the counterpart of Android's :core.
// No UIKit or SwiftUI here, so it builds and tests on a Mac with `swift test`.
let package = Package(
    name: "RehabLensCore",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "RehabLensCore", targets: ["RehabLensCore"]),
    ],
    targets: [
        .target(name: "RehabLensCore"),
        .testTarget(name: "RehabLensCoreTests", dependencies: ["RehabLensCore"]),
    ]
)
