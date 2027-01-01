// Run the scenarios of `parity_scenarios.json` on the made-up Mac and print what the app did, as JSON.
//     swift run quiet-replay parity_scenarios.json
import Foundation
import QuietCore

struct Tone: Decodable { let hz, level: Double }
struct Part: Decodable {
    let seconds: Int
    var quieter, worse, off: Bool?
    var hums, others: [Tone]?
    var moved: [Double]?
    var stall, away: Double?
    var ask: Double?
    var trouble: String?
    var presses: [String]? // one each second
    var restart: Bool?
}
struct Scenario: Decodable {
    let name: String
    let hums: [Tone]
    var deadHz: Double?
    var kept: String? // settings kept before the start, as the store writes them
    let parts: [Part]
}

func press(_ word: String) -> Press {
    if word.hasPrefix("v ") { return .slid(Double(word.dropFirst(2))!) }
    return ["f": .fineTune, "b": .back, "1": .eachSpeaker, "y": .confirm, "w": .wider][word]!
}

func change(_ rig: MadeUpRig, _ part: Part) {
    if let hums = part.hums { rig.hums = hums.map { ($0.hz, $0.level) } }
    if let others = part.others { rig.others = others.map { ($0.hz, $0.level) } }
    if let moved = part.moved { rig.moved = (moved[0], Int(moved[1])) }
    if let trouble = part.trouble { rig.trouble = trouble }
    if let stall = part.stall { rig.stall(stall) }
}

func run(_ scenario: Scenario) -> [String: Any] {
    var said: [String] = []
    var history: [[String: Any]] = []
    let saved = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".json")
    defer { try? FileManager.default.removeItem(at: saved) }
    if let kept = scenario.kept { try? Data(kept.utf8).write(to: saved) }
    func start(_ hums: [Tone]) -> (MadeUpRig, Live, Tuning) {
        let rig = MadeUpRig(hums: hums.map { ($0.hz, $0.level) }, deadHz: scenario.deadHz)
        let live = Live(rig: rig, reach: ProfileReach(model: "MacBookPro18,3")) { said.append($0) }
        live.delaySec = rig.delaySec
        return (rig, live, Tuning(live, store: Store(url: saved, place: "desk", model: "MacBookPro18,3")))
    }
    var (rig, live, tuning) = start(scenario.hums)
    for part in scenario.parts {
        if part.restart == true {
            history += live.history
            (rig, live, tuning) = start(scenario.hums)
        }
        change(rig, part)
        for second in 0..<part.seconds {
            if let presses = part.presses, second < presses.count { tuning.press(press(presses[second])) }
            let first = second == 0
            if first, let hz = part.ask { live.tryHum(hz) }
            live.step(Context(worse: first && part.worse == true, quieter: first && part.quieter == true,
                              off: part.off == true, awayM: part.away ?? 0))
            if !live.stopped.isEmpty { break }
        }
    }
    history += live.history
    return ["name": scenario.name, "said": said, "history": plain(history), "stopped": live.stopped]
}

/// Measure beside a made-up head, then let always-on play what was kept, and see how quiet the phone's spot got.
func besideCheck() -> Int32 {
    let hums = [(hz: 110.0, level: 0.01), (hz: 210.0, level: 0.008)] // the second only the phone can add
    let rig = MadeUpRig(hums: hums, seconds: 600)
    let phone = MadeUpPhone(rig, hums: [(110, 0.007, 2.1), (210, 0.012, -0.7)])
    let saved = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".json")
    defer { try? FileManager.default.removeItem(at: saved) }
    let store = Store(url: saved, place: "desk", model: "MacBookPro18,3")
    let live = Live(rig: rig, reach: ProfileReach(model: "MacBookPro18,3")) { print("    \($0)") }
    live.delaySec = rig.delaySec
    _ = Tuning(live, store: store)
    func level(_ hz: Double) -> Double {
        let heard = phone.window(ago: 0, seconds: 1)!
        var real = 0.0, imaginary = 0.0
        for (i, value) in heard.sound.enumerated() {
            let angle = 2 * Double.pi * hz * Double(heard.first + i) / (Double(heard.rate) * 1.00004)
            (real, imaginary) = (real + value * cos(angle), imaginary - value * sin(angle))
        }
        return 2 * (real * real + imaginary * imaginary).squareRoot() / Double(heard.sound.count)
    }
    for _ in 0..<30 { live.step() }
    let found = live.measureBeside(phone, store) ?? []
    for one in found { print(String(format: "%.0f Hz: %.1f dB at the phone, kept %@", one.hz, one.quieterDb,
                                    one.kept ? "yes" : "no")) }
    for _ in 0..<40 { live.step() }
    var passed = found.count == hums.count && found.allSatisfy(\.kept)
    for (hz, off) in [(110.0, 0.007), (210.0, 0.012)] {
        let gain = 20 * log10(off / level(hz))
        print(String(format: "%.0f Hz: always-on then holds it %.1f dB quieter at the phone", hz, gain))
        passed = passed && gain > 6
    }
    print(passed ? "PASS" : "FAIL")
    return passed ? 0 : 1
}

/// What the window says while nothing plays: in a quiet room, while listening, and with a hum out of reach.
func explainCheck() -> Int32 {
    var passed = true
    for (hum, after, expected) in [(0.0, 5, "while I listen"), (0.0, 40, "don't hear a steady hum"),
                                   (210.0, 40, "press Try"), (700.0, 40, "press Try")] {
        let rig = MadeUpRig(hums: hum > 0 ? [(hum, 0.01)] : [], seconds: 120)
        let live = Live(rig: rig, reach: ProfileReach(model: "MacBookPro18,3")) { _ in }
        live.delaySec = rig.delaySec
        rig.others = [(30, 0.001)] // a room that is not dead silent
        for _ in 0..<after { live.step() }
        let (title, text) = live.explain()
        print("\(hum) Hz after \(after) s: \(title). \(text)")
        passed = passed && text.contains(expected)
    }
    print(passed ? "PASS" : "FAIL")
    return passed ? 0 : 1
}

if CommandLine.arguments[1] == "--explain" { exit(explainCheck()) }
if CommandLine.arguments[1] == "--beside" { exit(besideCheck()) }
let file = URL(fileURLWithPath: CommandLine.arguments[1])
let scenarios = try JSONDecoder().decode([Scenario].self, from: Data(contentsOf: file))
let results = scenarios.map(run)
let data = try JSONSerialization.data(withJSONObject: results, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
