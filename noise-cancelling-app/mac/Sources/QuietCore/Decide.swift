// What should the Mac play right now? See `always_on/decide.py`. Start at `AlwaysOn.step`.
import Foundation

let lookEverySec = 1.0, sameHz = 1.0, dipDb = 12.0, mostTones = 3, dropSec = 30.0
public let awaySec = 10.0
let settingsDeg = [0.0, 90, -90, 180]
let cautious = 0.5, trusted = 1.0
let risePerSec = 0.4, fallPerSec = 1.0, strongerPerSec = 0.15
let playingGain = 0.5, settleGapSec = 1.0, stepMost = 0.15, holdSec = 1.5

public struct Context {
    public var face = true, worse = false, quieter = false, off = false
    public var awayM = 0.0 // how far the head has moved since the settings were made
    public var head: [Double]? // where the camera sees it: sideways, towards the screen, up (m). Nil where unseen
    public init(face: Bool = true, worse: Bool = false, quieter: Bool = false, off: Bool = false, awayM: Double = 0,
                head: [Double]? = nil) {
        (self.face, self.worse, self.quieter, self.off, self.awayM) = (face, worse, quieter, off, awayM)
        self.head = head
    }
}

public typealias Pair = (Cx, Cx) // per speaker, left first

public final class Tone {
    public var hum: Hum
    public var share = 0.0 // how far it is faded in, 0 to 1
    public var command = Cx.zero
    public var playedHz = 0.0
    var silentSec = 0.0, strength = 0.0
    var before: (hz: Double, command: Cx) = (0, .zero)
    var frozen = false
    var waitSec = 0.0
    var checked = false, main = false
    public var own: Pair?
    var times: Pair = (.zero, .zero)
    public var pair: Pair = (.zero, .zero)
    var moves: [(at: Double, command: Cx)] = []
    var heldSec = 0.0, dip = 1.0
    var checking = false
    init(_ hum: Hum) { self.hum = hum }
}

/// How much of its anti-tone a high tone keeps with the head `awayM` from where it was set. See
/// `solve/ear_positions.py`: the two figures are head movement times pitch, in cm x kHz.
private let guardedAboveHz = 500.0, fullCmKhz = 4.0, offCmKhz = 10.0

func highToneShare(_ hz: Double, _ awayM: Double) -> Double {
    if hz <= guardedAboveHz { return 1 }
    return min(max((offCmKhz - awayM * 100 * hz / 1000) / (offCmKhz - fullCmKhz), 0), 1)
}

func near(_ hz: Double, _ pitches: [Double]) -> Bool { pitches.contains { abs(hz - $0) <= sameHz } }

public final class AlwaysOn {
    var path: (Double) -> Cx = { _ in .zero }
    var split: (Double) -> Pair = { _ in (Cx(0.5), Cx(0.5)) }
    var recall: (Double) -> Pair? = { _ in nil }
    let largest: Double
    let reach: Reach
    var strength = cautious
    let rate: Int
    public var tones: [Tone] = []
    public var refused: [Double] = [], confirmed: [Double] = [], movedOn: [Double] = []
    public var tuning = false
    public var trying: Double?
    public var silentBecause = ""
    var noise: [Double] = []
    public private(set) var listened: [Double] = []
    /// Hums outside the reach heard at the latest look: what the listener could ask to try.
    private(set) var others: [Double] = []
    var asked: [Double] = [] // those asked for
    private var awayM = 0.0
    var ears = Following() // tones aimed at the ears as the head moves (`Follow.swift`)
    var samples = 0
    private var sinceLook = 0.0, awayFor = 0.0
    var switchSec = 0.0 // when the latest commands reach the microphone, set by who plays them

    init(largest: Double, reach: Reach, rate: Int) { (self.largest, self.reach, self.rate) = (largest, reach, rate) }

    /// `heard` is the last second at the microphone.
    func step(_ heard: [Double], _ context: Context) {
        let seconds = Double(heard.count) / Double(rate)
        let first = samples
        samples += heard.count
        let ours = own(first, heard.count)
        noise = zip(heard, ours).map(-)
        listen(noise)
        awayM = context.awayM
        ears.see(context.head, seconds)
        awayFor = context.face ? 0 : awayFor + seconds
        answer(context)
        let away = awayFor >= awaySec ? "nobody at the desk" : ""
        silentBecause = context.off ? "switched off" : away
        lead()
        for tone in tones {
            tone.heldSec = max(0, tone.heldSec - seconds)
            if !(tone.frozen || tone.checking || tone.heldSec > 0) {
                tone.hum.hear(noise, first, rate, tone.command.isZero ? 1 : playingGain)
            }
            set(tone, seconds)
        }
        tones.removeAll { $0.silentSec >= dropSec }
        sinceLook += seconds
        if sinceLook >= lookEverySec {
            sinceLook = 0
            look()
        }
    }

    private func listen(_ more: [Double]) {
        listened += more
        if listened.count > takeSec * rate { listened.removeFirst(listened.count - takeSec * rate) }
    }

    private func answer(_ context: Context) {
        let mine = tones.filter { $0.share > 0 && $0.own != nil }
        if context.worse && !mine.isEmpty {
            for tone in mine { // "not quieter" of the listener's own setting: back to the guess
                tone.own = nil
                ears.drop(tone.hum.hz)
                let (old, hz) = (recall, tone.hum.hz)
                recall = { abs($0 - hz) <= sameHz ? nil : old($0) }
            }
        } else if context.worse {
            let unsure = tones.filter { $0.share > 0 && !near($0.hum.hz, confirmed) }
            if let trying {
                notQuieter(trying)
            } else if !unsure.isEmpty {
                tuning = true
            } else {
                refused += tones.filter { $0.share > 0 }.map(\.hum.hz)
            }
        }
        if context.quieter {
            let playing = tones.filter { $0.share > 0 }.map(\.hum.hz)
            if let trying { confirmed.append(trying) } else { confirmed += playing }
        }
        if tuning { pick() }
    }

    private func notQuieter(_ hz: Double) {
        if setting(hz) == settingsDeg.count - 1 {
            refused.append(hz)
            return
        }
        movedOn.append(hz)
        for tone in tones where abs(tone.hum.hz - hz) <= sameHz {
            (tone.share, tone.strength) = (0, 0) // the next setting fades in
        }
    }

    /// The hum being tried stays until it has its answer; then the loudest one without.
    private func pick() {
        let left = tones.filter {
            !path($0.hum.hz).isZero && guess($0.hum.hz) != nil && !near($0.hum.hz, confirmed)
                && !near($0.hum.hz, refused)
        }
        let same = trying.flatMap { was in left.first { abs($0.hum.hz - was) <= sameHz } }
        let chosen = same ?? loudest(left)
        trying = chosen?.hum.hz
        tuning = chosen != nil
    }

    private func loudest(_ of: [Tone]) -> Tone? {
        var best: (tone: Tone, weight: Double)?
        for tone in of {
            let weight = tone.hum.z.abs * tone.hum.z.abs * aWeight(tone.hum.hz)
            if best == nil || weight > best!.weight { best = (tone, weight) }
        }
        return best?.tone
    }

    func setting(_ hz: Double) -> Int {
        min(movedOn.filter { abs(hz - $0) <= sameHz }.count, settingsDeg.count - 1)
    }

    /// Carry on after a gap: the hums are kept and fade in anew, but for those `playingOn` through it.
    func skip(to sample: Int, playingOn: Bool = false) {
        let gap = sample - samples
        let keep = playingOn && gap >= 0 && gap <= rate / 2
        if keep { listen([Double](repeating: 0, count: gap)) } else { listened = [] }
        (samples, sinceLook) = (sample, 0)
        for tone in tones {
            if playingOn && !tone.command.isZero {
                (tone.before, tone.moves) = ((tone.playedHz, tone.command), [])
                continue
            }
            silence(tone)
        }
    }

    /// Take in sound only to find new hums later.
    func overhear(_ more: [Double]) {
        samples += more.count
        listen(more)
    }

    func silence(_ tone: Tone) {
        (tone.share, tone.strength, tone.command, tone.before, tone.frozen) = (0, 0, .zero, (0, .zero), false)
        tone.hum.variance = tone.hum.z.abs * tone.hum.z.abs // its timing may have moved
        (tone.hum.surprised, tone.hum.quiet) = (0, 0)
        (tone.moves, tone.pair, tone.heldSec) = ([], (.zero, .zero), 0)
        (tone.waitSec, tone.dip, tone.checking) = (settleGapSec, 1, false)
    }

    /// What the microphone hears of the Mac's own anti-tones.
    private func own(_ first: Int, _ count: Int) -> [Double] {
        var sum = [Double](repeating: 0, count: count)
        for tone in tones {
            let until = [switchSec] + tone.moves.map(\.at)
            var played = [tone.before]
            played += tone.moves.map { (tone.playedHz, $0.command) }
            played.append((tone.playedHz, tone.command))
            for (i, one) in played.enumerated() where !one.command.isZero {
                let start = i == 0 ? -Double.infinity : until[i - 1]
                let end = i < until.count ? until[i] : Double.infinity
                let wave = path(one.hz) * one.command
                for n in 0..<count {
                    let t = Double(first + n) / Double(rate)
                    if t >= start && t < end { sum[n] += (wave * Cx.polar(1, 2 * Double.pi * one.hz * t)).re }
                }
            }
        }
        return sum
    }

    /// Between steps: move towards the listener's own settings, a little. True if anything changed.
    func nudge(_ heardAt: Double) -> Bool {
        var changed = false
        for tone in tones {
            guard let own = tone.own, !tone.command.isZero, !close(tone.times, own) else { continue }
            tone.moves.append((heardAt, tone.command))
            tone.times = towards(tone.times, own)
            command(tone)
            (tone.heldSec, tone.frozen, changed) = (holdSec, false, true)
        }
        return changed
    }

    func command(_ tone: Tone) {
        let cancel = -tone.hum.z / path(tone.hum.hz)
        func capped(_ times: Cx) -> Cx {
            let one = tone.share * tone.dip * highToneShare(tone.hum.hz, ears.away(tone.hum.hz) ?? awayM) * times * cancel
            return one / max(1, one.abs / largest)
        }
        tone.pair = (capped(tone.times.0), capped(tone.times.1))
        let part = split(tone.hum.hz)
        tone.command = part.0 * tone.pair.0 + part.1 * tone.pair.1
    }

    private func look() {
        if listened.count < takeSec * rate {
            lookQuickly()
            return
        }
        let known = tones.map(\.hum.hz)
        let first = samples - listened.count
        let found = newHums(listened, first, rate, known, (reach.lowestHz, reach.highestHz))
        let taken = known + found.map(\.hz)
        let wider = newHums(listened, first, rate, taken, (tryLowestHz, tryHighestHz))
        others = wider.map(\.hz)
        for hum in found + wider.filter({ recall($0.hz) != nil || near($0.hz, asked) }) {
            if tones.count < mostTones && tones.allSatisfy({ abs(hum.hz - $0.hum.hz) > sameHz }) {
                tones.append(Tone(hum))
            }
        }
    }

    private func lookQuickly() {
        if !tones.isEmpty || listened.count < savedSec * rate { return }
        let seconds = listened.count >= quickSec * rate ? quickSec : savedSec
        let part = Array(listened.suffix(seconds * rate))
        let saved = { self.recall($0) != nil }
        if let hum = cleanHum(part, samples - part.count, rate, saved, reach), seconds == quickSec || saved(hum.hz) {
            tones.append(Tone(hum))
        }
    }

    /// The loudest hum as heard is played in full from the start.
    private func lead() {
        if tones.contains(where: { $0.main || near($0.hum.hz, confirmed) }) { return }
        loudest(tones.filter { !path($0.hum.hz).isZero && !near($0.hum.hz, refused) })?.main = true
    }

    private func set(_ tone: Tone, _ seconds: Double) {
        let hz = tone.hum.hz
        (tone.before, tone.moves) = ((tone.playedHz, tone.command), [])
        let knob = guess(hz)
        let sure = !path(hz).isZero && !inADip(path, hz)
        tone.waitSec = max(0, tone.waitSec - seconds)
        let yes = near(hz, confirmed), tried = trying.map { abs(hz - $0) <= sameHz } ?? false
        let waiting = tuning && !(yes || tried) // its turn to be tried has not come
        let wanted = silentBecause.isEmpty && !tone.hum.lost && knob != nil && sure && tone.waitSec == 0
            && !waiting && !near(hz, refused)
        let rise = tone.checked ? 1 : risePerSec * seconds
        tone.share = min(max(tone.share + (wanted ? rise : -fallPerSec * seconds), 0), 1)
        tone.checked = false
        tone.silentSec = wanted || waiting || !silentBecause.isEmpty ? 0 : tone.silentSec + seconds
        (tone.playedHz, tone.command, tone.pair) = (hz, .zero, (.zero, .zero))
        if let there = ears.pair(hz) { tone.own = there }
        if tone.own == nil && sure { tone.own = recall(hz) }
        if tone.share > 0, let knob, !path(hz).isZero {
            aim(tone, knob, yes || tried || tone.main ? trusted : strength, seconds)
        }
    }

    /// What to play before the listener's own setting: outside the profile's reach, only where kept or asked for.
    func guess(_ hz: Double) -> Cx? {
        if let knob = reach.knob(hz) { return knob }
        guard hz >= tryLowestHz && hz <= tryHighestHz else { return nil }
        if let own = recall(hz) { return (own.0 + own.1) / 2 }
        // Above the profile its guess can be over five times what cancels at the Mac, which only makes the hum grow
        // there until the runaway stop fires: start from cancelling at the Mac, and let the ear lead.
        guard near(hz, asked) else { return nil }
        return hz < reach.lowestHz ? reach.knob(reach.lowestHz) : Cx(1)
    }

    /// Play the tone at `hz` at once: a probe has just shown the speakers to be right.
    func startNow(_ hz: Double, unheardSec: Double) {
        for tone in tones where abs(tone.hum.hz - hz) <= sameHz {
            (tone.checked, tone.waitSec) = (true, 0)
            set(tone, 0)
            tone.heldSec = unheardSec
        }
    }

    private func aim(_ tone: Tone, _ knob: Cx, _ aim: Double, _ seconds: Double) {
        let turned = knob * Cx.polar(1, settingsDeg[setting(tone.hum.hz)] * Double.pi / 180)
        tone.strength = tone.strength != 0 ? min(aim, tone.strength + strongerPerSec * seconds) : aim
        if let own = tone.own { // a tone not yet heard starts at the listener's setting
            tone.times = tone.before.command.isZero ? own : towards(tone.times, own)
        } else {
            let both = tone.strength * turned
            tone.times = (both, both)
        }
        command(tone)
    }
}

private func close(_ a: Pair, _ b: Pair) -> Bool { max((a.0 - b.0).abs, (a.1 - b.1).abs) < 1e-9 }

private func towards(_ now: Pair, _ wanted: Pair) -> Pair {
    func one(_ a: Cx, _ b: Cx) -> Cx {
        let most = stepMost * max(a.abs, b.abs)
        return (b - a).abs <= most ? b : a + (b - a) / (b - a).abs * most
    }
    return (one(now.0, wanted.0), one(now.1, wanted.1))
}

/// Whether the microphone sits where the speakers hardly reach at `hz`.
func inADip(_ path: (Double) -> Cx, _ hz: Double) -> Bool {
    let around = [-3, -2, -1, 1, 2, 3].map { path(hz * pow(2, Double($0) / 6)).abs }
    return path(hz).abs < median(around) * pow(10, -dipDb / 20)
}
