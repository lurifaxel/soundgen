// What the app is doing and, when it plays nothing, why, in words for its window. Start at `explain`.
import Foundation

private let silentBelowDb = -90.0, clearDb = 20.0

extension Live {
    /// A title and a sentence or two for the screen, while nothing is being played.
    public func explain() -> (title: String, text: String) {
        if app.silentBecause == "nobody at the desk" {
            return ("Paused", "Nobody is at the desk. I start again when you are back.")
        }
        let tones = app.tones
        if let tone = tones.first { return ("Not playing yet", why(tone)) }
        let sound = app.listened
        let heardSec = Double(sound.count) / Double(app.rate)
        if heardSec >= 2 && 20 * log10(max(std(sound), 1e-9)) < silentBelowDb {
            return ("I hear nothing", "The microphone delivers silence. Check the sound input in System Settings.")
        }
        if heardSec < Double(takeSec) {
            let left = Int((Double(takeSec) - heardSec).rounded(.up))
            return ("Listening", "I'm silent while I listen to your room, about \(left) more seconds.")
        }
        let clear = loudestPeaks(sound, app.rate).first { standsOutDb(sound, $0.0, app.rate) >= clearDb }
        return ("Nothing to quiet", nothingTaken(clear?.0))
    }

    private func why(_ tone: Tone) -> String {
        let hum = String(format: "the hum at %.0f Hz", tone.hum.hz)
        let again = failure(tone.hum.hz).again - seconds
        if tone.hum.lost { return "I lost track of \(hum), so I'm silent while I listen again." }
        if doubt.benched.contains(where: { abs($0.hz - tone.hum.hz) <= sameHz }) {
            return "The hum at \(String(format: "%.0f", tone.hum.hz)) Hz kept growing while I played against it, so I leave it alone for some minutes."
        }
        if near(tone.hum.hz, app.refused) { return "You said \(hum) got no quieter, so I leave it alone." }
        if let bad = tested(at: tone.hum.hz)?.bad {
            return bad.isEmpty ? "I'm about to play against \(hum)."
                : "I leave \(hum) alone: \(bad). Moving the Mac may help."
        }
        if again > 0 {
            return String(format: "The sound wavered while I tried the speakers on %.0f Hz. I try again in %.0f seconds.",
                          tone.hum.hz, again)
        }
        return "I heard \(hum) and will try the speakers on it next."
    }

    private func nothingTaken(_ loudest: Double?) -> String {
        let reach = app.reach
        let range = String(format: "%.0f to %.0f Hz", reach.lowestHz, reach.highestHz)
        if !app.higher.isEmpty {
            return String(format: "I hear a hum at %.0f Hz. On my own I only quiet %@. Measuring with your phone ",
                          app.higher[0], range) + "lets me try this one."
        }
        if let loudest, loudest < reach.lowestHz || loudest > measuredHz {
            return String(format: "The loudest tone I hear is at %.0f Hz, outside what I can quiet (%@).",
                          loudest, range)
        }
        return "I don't hear a steady low hum, so I stay silent. Voices, music and rushing air are not for me."
    }
}
