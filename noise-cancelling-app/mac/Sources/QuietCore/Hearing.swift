// What is the app hearing, and why is it not cancelling it? See `always_on/hearing.py`.
import Foundation

private let shown = 3, lookHz = (40.0, 400.0), hearingApartHz = 4.0, hearingFaintestDb = 30.0, silentDbfs = -90.0

func hearing(_ app: AlwaysOn, _ listenedSec: Double, _ whyFollowed: (Tone) -> String) -> (String, [String: Any]) {
    let sound = app.listened
    let level = 20 * log10(max(sound.isEmpty ? 0 : std(sound), 1e-9))
    let peaks = loudestPeaks(sound, app.rate).map { hz, db in
        (hz: hz, dbfs: db, why: why(app, hz, listenedSec, whyFollowed))
    }
    var line: String
    if !app.silentBecause.isEmpty {
        line = "waiting: \(app.silentBecause)" + (app.silentBecause == "switched off" ? " (press o)" : "")
    } else if !sound.isEmpty && level < silentDbfs {
        line = "the microphone hears nothing: check the Mac's sound input and that Terminal may use the microphone"
    } else {
        line = String(format: "listening, microphone at %.0f dB. ", level)
            + peaks.map { String(format: "%.0f Hz %.0f dB: ", $0.hz, $0.dbfs) + $0.why }.joined(separator: "; ")
        while line.hasSuffix(".") || line.hasSuffix(" ") { line.removeLast() }
        if peaks.isEmpty { line += ", no tone yet" }
    }
    let log: [String: Any] = ["listened_sec": listenedSec, "level_dbfs": level,
                              "peaks": peaks.map { ["hz": $0.hz, "dbfs": $0.dbfs, "why": $0.why] as [String: Any] },
                              "line": line]
    return (line, log)
}

private func why(_ app: AlwaysOn, _ hz: Double, _ listenedSec: Double, _ whyFollowed: (Tone) -> String) -> String {
    if let tone = app.tones.first(where: { abs($0.hum.hz - hz) <= sameHz }) { return whyFollowed(tone) }
    let reach = app.reach
    if hz < tryLowestHz || hz > tryHighestHz {
        return String(format: "outside %.0f to %.0f Hz, which is all it cancels", tryLowestHz, tryHighestHz)
    }
    if hz < reach.lowestHz || hz > reach.highestHz {
        return String(format: "outside %.0f to %.0f Hz: played only where set before, or asked for", reach.lowestHz,
                      reach.highestHz)
    }
    if listenedSec < Double(takeSec) {
        return String(format: "heard for %.0f of the %d s it needs", listenedSec, takeSec)
    }
    return "not one level and pitch for long enough, or too faint"
}

func loudestPeaks(_ all: [Double], _ rate: Int) -> [(Double, Double)] {
    let sound = Array(all.suffix(4 * rate))
    if sound.count < rate { return [] }
    let window = hanning(sound.count)
    let size = 4 * sound.count
    let scale = 2 / window.reduce(0, +)
    let level = rfft(zip(sound, window).map(*), size).map { $0.abs * scale }
    let low = Int(lookHz.0 * Double(size) / Double(rate)), high = Int(lookHz.1 * Double(size) / Double(rate))
    var found: [(Double, Double)] = []
    for k in (low..<high).sorted(by: { level[$0] > level[$1] }) {
        let hz = Double(k * rate) / Double(size)
        let db = 20 * log10(max(level[k], 1e-9))
        if !found.isEmpty && db < found[0].1 - hearingFaintestDb { break }
        if level[k] >= max(level[k - 1], level[k + 1]) && found.allSatisfy({ abs(hz - $0.0) > hearingApartHz }) {
            found.append((hz, db))
            if found.count == shown { break }
        }
    }
    return found
}

func whySilent(_ app: AlwaysOn, _ tone: Tone, _ tested: Tested?, _ wait: Double) -> String {
    if !tone.command.isZero { return "cancelling it" }
    if app.tuning && tone.hum.hz != app.trying { return "waiting its turn" }
    if tone.hum.lost { return "taken, but its timing is lost: listening" }
    if near(tone.hum.hz, app.refused) { return "left alone, as it got worse" }
    if let tested { return tested.bad.isEmpty ? "about to fade in" : "left alone, \(tested.bad)" }
    return wait > 0 ? String(format: "speakers unsure, trying again in %.0f s", wait) : "about to try the speakers"
}
