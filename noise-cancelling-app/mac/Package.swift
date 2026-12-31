// swift-tools-version:5.9
// The sound core (C) and the hum logic (Swift), which need no Mac, and on a Mac the app around them. See README.md.
import PackageDescription

var package = Package(
    name: "Quiet",
    platforms: [.macOS(.v13)],
    products: [.library(name: "QuietCore", targets: ["QuietCore"])],
    targets: [
        .target(name: "CAudio", linkerSettings: [
            .linkedFramework("CoreAudio", .when(platforms: [.macOS])),
            .linkedFramework("CoreFoundation", .when(platforms: [.macOS])),
            .linkedLibrary("m", .when(platforms: [.linux])),
            .linkedLibrary("pthread", .when(platforms: [.linux])),
        ]),
        .target(name: "QuietCore", dependencies: ["CAudio"]),
        .executableTarget(name: "quiet-replay", dependencies: ["QuietCore", "CAudio"]),
    ]
)

#if os(macOS)
package.targets.append(.executableTarget(name: "Quiet", dependencies: ["QuietCore", "CAudio"]))
#endif
