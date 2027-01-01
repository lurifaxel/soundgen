// The listener's own sliders on top of what plays, without stopping it. See `always_on/tune.py`.
import Foundation

let earsDifferHz = 175.0 // from here the two ears can need opposite settings
private let eachTurns = [0, 1, 0, 1]

/// What the listener can press.
public enum Press: Equatable {
    case fineTune, back, eachSpeaker, confirm, wider
    case slid(Double)
}

/// The slider as it should now be shown.
public struct Slider: Equatable {
    public let title: String
    public let at: Double
    public let id: Int // a new one is a new slider
    public let canWiden: Bool
}

private struct Before {
    let hz: Double
    let setting: Pair?
    let followed: Bool // the camera was aiming it
    let saved: Pair? // what was kept for later runs
}

public final class Tuning {
    private let app: AlwaysOn
    private let store: Store?
    private var hz = 0.0 // the hum being set
    private var slides: Slides?
    private var side: Int?
    private var turns: [Int] = []
    private var before: Before?
    private var shown = 0

    public init(_ live: Live, store: Store?) {
        (app, self.store) = (live.app, store)
        if let store {
            app.recall = { store.get($0) }
            live.known = { store.speakers(at: $0) }
        }
    }

    /// False if the press does not fit what is on screen.
    @discardableResult
    public func press(_ press: Press) -> Bool {
        let tone = current()
        switch press {
        case .fineTune: open()
        case .back: back()
        default:
            if slides == nil {
                guard press == .eachSpeaker, let tone, tone.own != nil, tone.hum.hz >= earsDifferHz else { return false }
                turns = eachTurns
                nextSpeaker(tone)
            } else if let tone {
                return slide(press, tone)
            } else {
                slides = nil
            }
        }
        return true
    }

    private func slide(_ press: Press, _ tone: Tone) -> Bool {
        switch press {
        case .slid(let at):
            slides!.position = min(1, max(0, at))
            apply(tone)
        case .confirm:
            slides!.confirm()
            apply(tone)
            if slides!.over { finish(tone) }
        case .wider where !slides!.wide:
            slides!.widen()
        default:
            return false
        }
        return true
    }

    public var slider: Slider? {
        guard let slides, let tone = current() else { return nil }
        let speaker = side.map { ["Left", "Right"][$0] + " speaker. " } ?? ""
        let what = slides.onTiming ? "the timing. The middle is what was playing." : "the strength."
        return Slider(title: speaker + String(format: "%.0f Hz, ", tone.hum.hz) + what, at: slides.position,
                      id: slides.shown + shown, canWiden: !slides.wide)
    }

    public var canFineTune: Bool { app.tones.contains { !$0.command.isZero } }
    public var canGoBack: Bool { before != nil }
    public var canSetEachSpeaker: Bool {
        guard slides == nil, let tone = current(), tone.own != nil else { return false }
        return tone.hum.hz >= earsDifferHz
    }

    /// The hum being set, or else the loudest one playing.
    private func current() -> Tone? {
        if let same = app.tones.first(where: { abs($0.playedHz - hz) <= sameHz && !$0.command.isZero }) { return same }
        if slides != nil { return nil }
        var best: Tone?
        for tone in app.tones where !tone.command.isZero && (best == nil || tone.hum.z.abs > best!.hum.z.abs) {
            best = tone
        }
        return best
    }

    /// The most times what cancels at the Mac that the speakers may play.
    private func largest(_ tone: Tone) -> Double {
        app.largest * app.path(tone.hum.hz).abs / max(tone.hum.z.abs, 1e-12)
    }

    private func open() {
        guard let tone = current() else { return }
        (hz, side, turns) = (tone.hum.hz, nil, [])
        before = now(hz, tone)
        slider(tone, tone.times.0)
    }

    private func slider(_ tone: Tone, _ start: Cx) {
        if let slides { shown += slides.shown }
        shown += 1
        slides = Slides(largest: largest(tone), first: start.isZero ? Cx(1) : start)
    }

    private func nextSpeaker(_ tone: Tone) {
        side = turns.removeFirst()
        (hz, before) = (tone.hum.hz, before ?? now(tone.hum.hz, tone))
        let own = tone.own ?? tone.times
        slider(tone, side == 0 ? own.0 : own.1)
    }

    private func apply(_ tone: Tone) {
        guard let slides else { return }
        let setting = slides.over ? slides.best : slides.candidate()
        var both = tone.own ?? tone.times
        if side != 1 { both.0 = setting }
        if side != 0 { both.1 = setting }
        tone.own = both
        app.ears.drop(tone.hum.hz) // set by ear: following would write over it
    }

    private func finish(_ tone: Tone) {
        if !turns.isEmpty {
            nextSpeaker(tone)
            return
        }
        slides = nil
        put(tone.hum.hz, tone.own)
    }

    private func back() {
        guard let was = before, let tone = app.tones.first(where: { abs($0.hum.hz - was.hz) <= sameHz }) else {
            return
        }
        (before, slides) = (now(was.hz, tone), nil)
        let guess = app.guess(tone.hum.hz) ?? Cx(1)
        tone.own = was.setting ?? (guess, guess)
        if was.followed {
            app.ears.take(up: was.hz) // the camera aims it again
            put(was.hz, was.saved) // and a setting made by ear since is not kept
        } else {
            app.ears.drop(was.hz)
            put(was.hz, was.setting)
        }
    }

    /// What "Back to before" would return to, as things are now.
    private func now(_ hz: Double, _ tone: Tone) -> Before {
        Before(hz: hz, setting: tone.own, followed: app.ears.follows(hz), saved: store?.get(hz))
    }

    private func put(_ hz: Double, _ setting: Pair?) {
        store?.put(hz, setting, split: app.split(hz), size: app.path(hz).abs)
    }
}
