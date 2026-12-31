// Find the quietest setting of one anti-tone with a slider: its timing, then its strength.
// See `solve/by_ear_slide.py`, of which this is the part the fine-tune sliders use.
import Foundation

private let allTheWay = Double.infinity // of a strength slide: from next to nothing to the limit
private let fineStrength = 4.0 // times, to either side, of the first strength slide
private let rangeDb = 50.0, fineMiddle = 0.35, redoTimes = 2.0, endShare = 0.03

private enum What { case timing, strength }

struct Slides {
    private let largest: Double
    private var knob: Cx
    private var slides: [(what: What, reach: Double)] = [(.timing, .pi), (.strength, fineStrength)] // `tune.py`
    private(set) var done = 0
    private var timedAt: Double
    private var redone = false
    private(set) var shown = 1 // counts each slider put up, so that the screen knows a new one
    var position = 0.0 // of the slider, 0 to 1

    /// Start at `first`; no setting is turned further than `largest`.
    init(largest: Double, first: Cx) {
        self.largest = largest
        knob = first / max(1, first.abs / largest)
        timedAt = knob.abs
        position = startPosition
    }

    var over: Bool { done >= slides.count }
    var best: Cx { knob }
    var onTiming: Bool { slides[min(done, slides.count - 1)].what == .timing }

    var wide: Bool {
        let one = slides[min(done, slides.count - 1)]
        return one.reach >= (one.what == .timing ? .pi : allTheWay)
    }

    private func levels() -> (Double, Double) {
        let reach = slides[done].reach
        if reach == allTheWay { return (largest * pow(10, -rangeDb / 20), largest) }
        return (knob.abs / reach, min(knob.abs * reach, largest))
    }

    private var startPosition: Double {
        if over || slides[done].what == .timing || knob.isZero { return 0.5 }
        let (low, high) = levels()
        return min(1, max(0, log(knob.abs / low) / log(high / low)))
    }

    private func held(_ one: Cx) -> Cx { one / max(1, one.abs / largest) }

    /// The setting where the slider now stands.
    func candidate() -> Cx {
        if over { return knob }
        let (what, reach) = slides[done]
        if what == .timing {
            var off = 2 * position - 1
            if reach >= .pi { off = fineMiddle * off + (1 - fineMiddle) * off * off * off }
            return held(knob * Cx.polar(1, off * reach))
        }
        let (low, high) = levels()
        return held(knob / knob.abs * low * pow(high / low, position))
    }

    /// Stay where the slider stands. Left at an end, the same slide is put up again around there.
    mutating func confirm() {
        let (what, reach) = slides[done]
        let atEnd = !(endShare < position && position < 1 - endShare)
        let chosen = candidate()
        let moved = (chosen - knob).abs > 1e-3 * knob.abs && chosen.abs < largest * (1 - 1e-3)
        let further = atEnd && (what == .timing || (reach < allTheWay && moved))
        knob = chosen
        if !further { done += 1 }
        shown += 1
        if what == .timing {
            timedAt = chosen.abs
        } else if over && !redone && !(1 / redoTimes <= chosen.abs / timedAt && chosen.abs / timedAt <= redoTimes) {
            redone = true // at a level far off, the timing's quiet spot was too faint to hear
            slides += [(.timing, .pi), (.strength, allTheWay)]
        }
        position = startPosition
    }

    /// Search all the way for the slide now up.
    mutating func widen() {
        slides[done].reach = slides[done].what == .timing ? .pi : allTheWay
        position = startPosition
        shown += 1
    }
}
