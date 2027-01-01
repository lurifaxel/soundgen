// The app checked without anyone at it.
//     Quiet --self-test        no sound: the logic on a made-up Mac, and what the sandbox lets the app read
//     Quiet --unattended 60    sound: the app itself for 60 s, printing what it says
import CAudio
import Foundation
import QuietCore

/// Returns the exit code.
func selfTest() -> Int32 {
    var said: [String] = []
    let rig = MadeUpRig(hums: [(120, 0.012)], seconds: 60)
    let live = Live(rig: rig, reach: ProfileReach(model: "MacBookPro18,3")) { said.append($0) }
    live.delaySec = rig.delaySec
    for _ in 0..<40 { live.step() }
    let face = FaceMesh.bundled()?.runs ?? false
    let passed = said.contains("playing against: 120 Hz") && face
    print("face model: \(face ? "runs" : "does NOT run, so the head would be followed by the face box alone")")
    var model = [CChar](repeating: 0, count: 64)
    aud_mac_model(&model, Int32(model.count))
    print("sandboxed: \(ProcessInfo.processInfo.environment["APP_SANDBOX_CONTAINER_ID"] != nil)")
    print("model: \(String(cString: model)), volume: \(aud_mac_volume()), speakers: \(aud_mac_output_is_speakers())")
    print(passed ? "PASS: the made-up hum is played against, and the face model runs" : "FAIL: \(said.joined(separator: " | "))")
    return passed ? 0 : 1
}

func unattended(_ seconds: Double) -> Int32 {
    var last = Status()
    let log = Log(echo: true)
    let engine = Engine(log: log) { last = $0 }
    engine.start()
    Thread.sleep(forTimeInterval: seconds)
    engine.stop()
    print("log: \(log.url.path)")
    print("\(last.problem ? "FAIL" : "DONE"): \(last.title). \(last.text)")
    return last.problem ? 1 : 0
}
