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
    var trouble: String?
    var presses: [String]? // one each second
    var restart: Bool?
}
struct Scenario: Decodable {
    let name: String
    let hums: [Tone]
    var deadHz: Double?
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
}

func run(_ scenario: Scenario) -> [String: Any] {
    var said: [String] = []
    var history: [[String: Any]] = []
    let saved = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".json")
    defer { try? FileManager.default.removeItem(at: saved) }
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
            live.step(Context(worse: first && part.worse == true, quieter: first && part.quieter == true,
                              off: part.off == true))
            if !live.stopped.isEmpty { break }
        }
    }
    history += live.history
    return ["name": scenario.name, "said": said, "history": plain(history), "stopped": live.stopped]
}

let file = URL(fileURLWithPath: CommandLine.arguments[1])
let scenarios = try JSONDecoder().decode([Scenario].self, from: Data(contentsOf: file))
let results = scenarios.map(run)
let data = try JSONSerialization.data(withJSONObject: results, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
