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
}
struct Scenario: Decodable {
    let name: String
    let hums: [Tone]
    var deadHz: Double?
    let parts: [Part]
}

func plain(_ value: Any) -> Any {
    switch value {
    case let z as Cx: return [z.re, z.im]
    case let list as [Any]: return list.map(plain)
    case let map as [String: Any]: return map.mapValues(plain)
    case let number as Double: return number.isFinite ? number : NSNull() as Any
    default: return value
    }
}

func run(_ scenario: Scenario) -> [String: Any] {
    var said: [String] = []
    let rig = MadeUpRig(hums: scenario.hums.map { ($0.hz, $0.level) }, deadHz: scenario.deadHz)
    let live = Live(rig: rig, reach: ProfileReach(model: "MacBookPro18,3")) { said.append($0) }
    live.delaySec = rig.delaySec
    for part in scenario.parts {
        if let hums = part.hums { rig.hums = hums.map { ($0.hz, $0.level) } }
        if let others = part.others { rig.others = others.map { ($0.hz, $0.level) } }
        if let moved = part.moved { rig.moved = (moved[0], Int(moved[1])) }
        if let trouble = part.trouble { rig.trouble = trouble }
        for second in 0..<part.seconds {
            let first = second == 0
            live.step(Context(worse: first && part.worse == true, quieter: first && part.quieter == true,
                              off: part.off == true))
            if !live.stopped.isEmpty { break }
        }
    }
    return ["name": scenario.name, "said": said, "history": plain(live.history), "stopped": live.stopped]
}

let file = URL(fileURLWithPath: CommandLine.arguments[1])
let scenarios = try JSONDecoder().decode([Scenario].self, from: Data(contentsOf: file))
let results = scenarios.map(run)
let data = try JSONSerialization.data(withJSONObject: results, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
