// swift-tools-version:5.9
// The Mac app's parts that need no Mac: the sound core (C) and the hum logic (Swift). See README.md.
import PackageDescription

let package = Package(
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
        .target(name: "QuietCore", dependencies: ["CAudio"], resources: [.copy("mac_profiles.json")]),
        .executableTarget(name: "quiet-replay", dependencies: ["QuietCore", "CAudio"]),
    ]
)
