// `AlwaysOn` on the Mac's speakers and microphone. See `always_on/live.py`. Start at `Live.step`.
import Foundation

let listenRate = 4000
private let stepDown = sampleRate / listenRate
// Flat past the highest pitch played (`tryHighestHz`), so that a hum there is heard as loud as it is.
private let lowPass: [Double] = {
    let taps = (-120...120).map { n -> Double in
        let x = 2 * 1500 / Double(sampleRate) * Double(n)
        let sinc = x == 0 ? 1 : sin(Double.pi * x) / (Double.pi * x)
        return sinc * (0.54 - 0.46 * cos(2 * Double.pi * Double(n + 120) / 240))
    }
    let sum = taps.reduce(0, +)
    return taps.map { $0 / sum }
}()
private let retrySec = 20.0, retryMostSec = 160.0, spareSec = 0.5, settleSpareSec = 0.1, tellSec = 5.0
private let closestDb = -10.0
private let ask = "Quieter? y plays it at full strength. If not, n tries one hum at a time"
private let askAtFull = "Quieter? Nothing to press. If not, n tries one hum at a time"
public let maxAntiAmplitude = 0.06 // per speaker and tone (`ear_session.py`)
public let toneSlots = mostTones

public final class Live {
    public let rig: Rig
    public let app: AlwaysOn
    var say: (String) -> Void
    var tested: [Tested] = []
    public var history: [[String: Any]] = []
    private var failed: [(hz: Double, times: Int, again: Double)] = []
    public private(set) var stopped = ""
    private var told = 0.0
    public var between: () -> Void = {}
    public var testing: ([Double]) -> Void = { _ in } // a speaker test is about to hold up `step` for a while
    private var trial: (hz: Int, setting: Int)?
    public var known: (Double) -> (split: Pair, size: Double)? = { _ in nil }
    public var delaySec = 0.0 // speakers to microphone, as the sound system says
    var refining: [ObjectIdentifier: Refining] = [:]
    var guardian = Guard()
    private var said = ""
    var changedSec = 0.0
    private var commanded: [Cx] = []
    var doubt = Doubt()
    var spot: Spot?
    var spotDue = spotFirstSec, spotEvery = spotFirstSec
    var spotFailed = 0
    public private(set) var at = 0 // microphone samples taken in
    private var raw: [Double] = []
    private var rawStart = 0, next = 0

    public init(rig: Rig, reach: Reach, say: @escaping (String) -> Void = { print($0) }) {
        (self.rig, self.say) = (rig, say)
        app = AlwaysOn(largest: maxAntiAmplitude, reach: reach, rate: listenRate)
        app.path = { [unowned self] in path($0) }
        app.split = { [unowned self] in tested(at: $0)?.split ?? (Cx(0.5), Cx(0.5)) }
        rig.watch()
        restart(rig.audio.heardSamples)
    }

    /// Wait a second, hear it, and play the next one.
    public func step(_ context: Context = Context()) {
        for _ in 0..<10 {
            rig.sleep(0.1)
            between()
            if app.nudge(Double(rig.audio.heardSamples) / Double(sampleRate) + delaySec) {
                play()
                refining.removeAll()
            }
        }
        let why = rig.spoiled()
        if !why.isEmpty {
            carryOn(why)
            return
        }
        let (heard, start) = newSound()
        refine(heard, start)
        let shares = app.tones.map(\.share)
        let tuned = app.tuning
        let playing = app.tones.filter { !$0.command.isZero && !$0.hum.lost }
        app.step(slowed(heard), context)
        doubtPath(playing.filter(\.hum.lost).map(\.hum.hz))
        for old in remnants(app.tones, { tested(at: $0)?.level ?? 0 }) {
            app.tones.removeAll { $0 === old }
            log("let go", ["hz": old.hum.hz])
        }
        spotCheck(heard, start)
        beginRefining(shares, heard, start, louder: context.quieter || context.worse)
        if context.quieter && !tuned { sayStronger() }
        sayTrial(context)
        note(context)
        let grown = guardian.grown(app.tones, app.noise, app.samples - app.noise.count, listenRate)
        if !grown.isEmpty {
            listenAlone(grown)
            return
        }
        play()
        timed()
        tell()
        testNew()
    }

    private func timed() { // note when what was just commanded reaches the microphone
        app.switchSec = Double(rig.audio.heardSamples) / Double(sampleRate) + delaySec
        let now = app.tones.map(\.command)
        if now != commanded { (changedSec, commanded) = (app.switchSec, now) }
    }

    var seconds: Double { Double(at) / Double(sampleRate) }

    private func tell() {
        if seconds < told + tellSec || app.listened.count < listenRate { return }
        told = seconds
        let (line, entry) = hearing(app, Double(app.listened.count) / Double(listenRate)) { tone in
            whySilent(app, tone, tested(at: tone.hum.hz), failure(tone.hum.hz).again - seconds)
        }
        log("hearing", entry)
        if app.tones.allSatisfy({ $0.command.isZero }) { say(line) }
    }

    public func hush() { playEach([]) }

    /// The pitches a measurement beside the head would be of: those taken on, then others it could add.
    public var humsToMeasure: [Double] {
        let taken = app.tones.filter { !$0.hum.lost }.map(\.hum.hz)
        return Array((taken + offers).prefix(mostTones))
    }

    /// Hums heard that are played only if asked for (`tryHum`).
    public var offers: [Double] {
        app.others.filter { hz in !near(hz, app.asked) && app.tones.allSatisfy { abs($0.hum.hz - hz) > sameHz } }
    }

    /// Play against the hum at `hz` too: the listener is the judge.
    public func tryHum(_ hz: Double) { app.asked.append(hz) }

    /// Stop, measure every hum where the phone lies, and carry on with what was found. Nil if the phone went silent.
    public func measureBeside(_ phone: PhoneEar, _ store: Store) -> [Beside]? {
        let hz = humsToMeasure
        if hz.isEmpty { return [] }
        hush()
        rig.sleep(1)
        rig.watch()
        let found = QuietCore.measureBeside(playEach, rig, phone, hz, store)
        restart(rig.audio.heardSamples)
        for tone in app.tones { tone.own = nil } // recalled anew
        for one in found ?? [] where one.kept {
            tested.removeAll { abs($0.hz - one.hz) <= sameHz } // checked against what is now kept
            app.confirmed.append(one.hz)
        }
        log("beside", ["found": (found ?? []).map {
            ["hz": $0.hz, "quieter_db": $0.quieterDb, "kept": $0.kept] as [String: Any]
        }])
        return rig.spoiled().isEmpty ? found : nil
    }

    func expectedDb(_ tone: Tone) -> Double {
        if tone.command.isZero { return 0 }
        return 20 * log10(max(abs(1 - tone.share * tone.strength), pow(10, closestDb / 20)))
    }

    private func restart(_ sample: Int, playingOn: Bool = false) {
        let first = Int((Double(sample + lowPass.count / 2) / Double(stepDown)).rounded(.up))
        at = sample
        (raw, rawStart, next) = ([], sample, first)
        app.skip(to: first, playingOn: playingOn)
        refining.removeAll()
    }

    private func newSound() -> ([Double], Int) {
        let missed = rig.audio.heardSamples - at
        let rate = Double(sampleRate)
        let wanted = min(Double(missed) / rate + spareSec, keptSec, (Double(rig.audio.heardSamples) + 0.5) / rate)
        var (heard, start) = rig.audio.recent(wanted)
        if start <= at {
            heard.removeFirst(min(at - start, heard.count))
            start = at
        } else {
            if !app.listened.isEmpty { log("gap", ["samples": start - at]) }
            restart(start)
        }
        at = start + heard.count
        return (heard, start)
    }

    private func overhear() { // during a speaker test: other hums are still listened to
        let (heard, _) = newSound()
        app.overhear(slowed(heard))
    }

    /// The sound at `listenRate`, sample `k` being the microphone's sample `stepDown * k`.
    private func slowed(_ heard: [Double]) -> [Double] {
        raw += heard
        let half = lowPass.count / 2
        let begin = next * stepDown - half - rawStart
        let spare = raw.count - begin - lowPass.count
        let count = spare < 0 ? 0 : spare / stepDown + 1
        if count == 0 { return [] }
        var slow = [Double](repeating: 0, count: count)
        raw.withUnsafeBufferPointer { r in
            lowPass.withUnsafeBufferPointer { taps in
                for k in 0..<count {
                    var sum = 0.0
                    for t in 0..<taps.count { sum += r[begin + k * stepDown + t] * taps[taps.count - 1 - t] }
                    slow[k] = sum
                }
            }
        }
        next += count
        let drop = max(0, next * stepDown - half - rawStart)
        raw.removeFirst(min(drop, raw.count))
        rawStart += drop
        return slow
    }

    private func play() {
        playEach(Array(playingNow().prefix(mostTones)))
    }

    private func playingNow() -> [Playing] {
        app.tones.filter { !$0.command.isZero }.map { Playing(hz: $0.playedHz, left: $0.pair.0, right: $0.pair.1) }
    }

    func tested(at hz: Double) -> Tested? { tested.first { abs($0.hz - hz) <= sameHz } }

    /// Both speakers to the microphone at `hz`, or 0 where that is not known well enough to play.
    private func path(_ hz: Double) -> Cx {
        guard let one = tested(at: hz), one.bad.isEmpty else { return .zero }
        return one.path * Cx.polar(1, -2 * Double.pi * (hz - one.hz) * delaySec)
    }

    private var settle: Double { max(settleSec, delaySec + settleSpareSec) }

    private func testNew() {
        let now = seconds
        var new = app.tones.filter {
            tested(at: $0.hum.hz) == nil && !$0.hum.lost && $0.waitSec == 0 && now >= failure($0.hum.hz).again
        }
        new = new.filter { !doubt.away($0.hum.hz, $0.hum.z.abs) }
        new = new.filter { !probed($0.hum.hz, $0.hum.z.abs) }
        if new.isEmpty { return }
        let hums = new.map { (hz: $0.hum.hz, level: $0.hum.z.abs) }
        let names = hums.map { String(format: "%.0f Hz", $0.hz) }.joined(separator: ", ")
        testing(hums.map(\.hz))
        say("a hum at \(names): trying each speaker on it, softly, 10 to 25 seconds. "
            + "You will hear the hum swell and dip.")
        let found = measureFollowing(hums.map(\.hz), playingNow())
        let why = rig.spoiled()
        if !why.isEmpty {
            carryOn(why)
            return
        }
        overhear()
        restart(rig.audio.heardSamples, playingOn: true)
        for (hum, speakers) in zip(hums, found) { takeTest(hum.hz, hum.level, speakers) }
    }

    /// Keep established tones aligned between full speaker-test turns.
    private func measureFollowing(_ hums: [Double], _ playing: [Playing]) -> [Speakers] {
        let tones = app.tones.filter { !$0.command.isZero }
        var last = rig.audio.heardSamples
        var first = true
        func turn(_ given: [Playing]) {
            var commands = given
            func replace() {
                for (i, tone) in tones.enumerated() where i < commands.count {
                    commands[i] = Playing(hz: tone.playedHz, left: tone.pair.0, right: tone.pair.1)
                }
            }
            if commands.count == playing.count { // restore the latest commands without another update
                replace()
            } else if !first {
                if !tones.isEmpty {
                    let window = rig.audio.recent(testWindowSec)
                    let passed = Double(rig.audio.heardSamples - last) / Double(sampleRate)
                    followPlaying(tones, window.sound, window.start, passed)
                }
                replace()
            }
            first = false
            overhear()
            last = rig.audio.heardSamples
            playEach(commands)
        }
        return measure(turn, rig, hums, playing, maxAntiAmplitude, settle: settle)
    }

    private func followPlaying(_ tones: [Tone], _ heard: [Double], _ start: Int, _ passed: Double) {
        for tone in tones where !(tone.frozen || tone.heldSec > 0 || tone.hum.lost) {
            let before = tone.hum
            let (observed, others) = reading(heard, start, sampleRate, tone.hum.hz)
            let source = observed - app.path(tone.playedHz) * tone.command
            let middle = (Double(start) + Double(heard.count) / 2) / Double(sampleRate)
            tone.hum.followPhase(source, others, passed, middle, playingGain)
            if app.path(tone.hum.hz).isZero {
                tone.hum = before
                continue
            }
            tone.playedHz = tone.hum.hz
            app.command(tone)
        }
    }

    /// A saved pitch takes one turn: only the timing has changed since. False where the full test is needed.
    private func probed(_ hz: Double, _ level: Double) -> Bool {
        let anew = doubt.take(hz)
        guard let (split, size) = anew ?? known(hz) else { return false }
        testing([hz])
        say(String(format: "a hum at %.0f Hz, set before: checking the speakers on it, a few seconds.", hz))
        let found = check(playEach, rig, hz, playingNow(), maxAntiAmplitude, settle, level, size)
        let why = rig.spoiled()
        if !why.isEmpty {
            carryOn(why)
            return true
        }
        overhear()
        restart(rig.audio.heardSamples, playingOn: true)
        // After a change, a reading less than clear is not enough: the whole test then.
        if found.doubt > (anew != nil ? clearDoubt : probeDoubt)
            || !(probeSize.0 < found.heard && found.heard < probeSize.1) {
            log("probe refused", ["hz": hz, "path": found.read, "doubt": found.doubt, "heard": found.heard])
            return false
        }
        let path = found.doubt <= clearDoubt ? found.read : size * found.read / found.read.abs
        let (left, right) = (split.0 * path, split.1 * path)
        let bad = whyNot(left, right, level, app.reach.knob(hz), maxAntiAmplitude)
        keep(Tested(hz: hz, path: path, bad: bad, split: split, level: level))
        say(String(format: "%.0f Hz: ", hz) + (bad.isEmpty ? "playing what was set before, at full strength."
                                                : "left alone, \(bad). Moving the Mac may help."))
        log("tested", ["bad": bad, "hz": hz, "level": level, "path": path, "left": left, "right": right,
                       "spread": found.doubt, "rounds": 0, "heard": found.heard,
                       "loudness": min(found.loud, maxAntiAmplitude), "probed": true])
        if bad.isEmpty && anew == nil { startNow(hz) }
        return true
    }

    private func startNow(_ hz: Double) { // not followed while the microphone still hears the test
        app.startNow(hz, unheardSec: 1 + delaySec)
        play()
        timed()
    }

    private func takeTest(_ hz: Double, _ level: Double, _ speakers: Speakers) {
        let (left, right) = (speakers.left, speakers.right)
        var entry: [String: Any] = ["hz": hz, "level": level, "left": left, "right": right,
                                    "spread": speakers.spread, "rounds": speakers.rounds,
                                    "loudness": speakers.loudness]
        if !speakers.sure {
            let times = failure(hz).times + 1
            let wait = min(retrySec * pow(2, Double(times - 1)), retryMostSec)
            failed.removeAll { abs($0.hz - hz) <= sameHz }
            failed.append((hz, times, seconds + wait))
            say(String(format: "%.0f Hz: the hum wavered too much to measure the speakers: trying again in %.0f s",
                       hz, wait))
            log("test unsure", entry)
            return
        }
        let path = left + right
        let bad = whyNot(left, right, level, app.reach.knob(hz), maxAntiAmplitude)
        keep(Tested(hz: hz, path: path, bad: bad, spread: speakers.spread,
                             split: (left / path, right / path), level: level))
        let atOnce = speakers.spread <= holdDoubt  // measured well enough to play at once, too
        let news = !bad.isEmpty ? "left alone, \(bad). Moving the Mac may help."
            : atOnce ? "quieting it at full strength. \(askAtFull)" : "quieting it softly. \(ask)"
        say(String(format: "%.0f Hz: ", hz) + news)
        entry["bad"] = bad
        entry["path"] = path
        log("tested", entry)
        if bad.isEmpty && atOnce { startNow(hz) }
    }

    func failure(_ hz: Double) -> (times: Int, again: Double) {
        failed.first { abs($0.hz - hz) <= sameHz }.map { ($0.times, $0.again) } ?? (0, 0)
    }

    /// Play `tones`, gliding from what played before.
    private func playEach(_ tones: [Playing]) { rig.audio.play(tones, glide: glideSec) }

    private func doubtPath(_ lost: [Double]) {
        for hz in doubt.judge(seconds, lost, { hasStopped($0) }) { checkAnew(hz) }
        for hz in doubt.back(seconds) {
            if let i = app.refused.firstIndex(of: hz) { app.refused.remove(at: i) }
            checkAnew(hz)
        }
    }

    private func hasStopped(_ hz: Double) -> Bool {
        let one = tested(at: hz)
        let (heard, start) = rig.audio.recent(testWindowSec)
        guard let one else { return false }
        return reading(heard, start, sampleRate, hz).0.abs < goneShare * one.level
    }

    /// Forget the path at `hz` and fall silent there: `testNew` checks the speakers again before it plays.
    func checkAnew(_ hz: Double) {
        guard let one = tested(at: hz), one.bad.isEmpty else { return }
        tested.removeAll { $0 === one }
        doubt.forget(one.hz, one.split, one.path.abs, one.level)
        for tone in app.tones where abs(tone.hum.hz - hz) <= sameHz { app.silence(tone) }
        say(String(format: "%.0f Hz no longer sounds as it did: checking the speakers again.", hz))
        log("check anew", ["hz": hz])
    }

    private func listenAlone(_ grown: [Double]) {
        hush()
        rig.sleep(2.5 + delaySec) // the silence has to reach the microphone before it is listened to
        let (heard, start) = rig.audio.recent(2)
        var still: [Double] = []
        for hz in grown where guardian.heardAlone(hz, reading(heard, start, sampleRate, hz).0.abs) { still.append(hz) }
        restart(rig.audio.heardSamples)
        log("listened alone", ["grown": grown, "still_loud": still])
        for hz in grown where !still.contains(hz) {
            if guardian.strikes(hz) < strikesForGood {
                checkAnew(hz)
                say(String(format: "%.0f Hz seemed to grow: silent for a moment. It fades back in by itself.", hz))
            } else {
                app.refused.append(hz)
                let wait = doubt.bench(hz, seconds, guardian.strikes(hz) - strikesForGood)
                say(String(format: "%.0f Hz: left alone for %.0f minutes, it kept growing while being cancelled.",
                           hz, wait / 60))
            }
        }
        if guardian.giveUp {
            stopped = "the noise kept seeming to grow while cancelling and stopped when silenced, so "
                + "something changed since the speaker test: volume, lid or something on the desk"
            say("off: \(stopped). Start again.")
        }
    }

    /// After a stall or a change of volume: silent, listen, and fade back in.
    private func carryOn(_ why: String) {
        hush()
        say("silent for a moment: \(why). It fades back in by itself.")
        log("spoiled", ["why": why, "stream_stalls": rig.audio.slips])
        guardian.forget()
        spotDue = seconds + spotMostSec / 2 // let it settle first
        if spot != nil { // its readings from before the stall say nothing of after it
            endSpot(seconds)
            spotFailed = 0
        }
        let turned = tested.map(turn)
        if turned.contains(true) { spotDue = seconds + spotFirstSec / 3 } // soon: see that the turned path holds
        rig.watch()
        restart(rig.audio.heardSamples)
    }

    /// A path just measured, or kept from before: it holds for the sound's timing as it is now.
    private func keep(_ one: Tested) {
        (one.late, one.unmeasured) = (rig.audio.lateSec, rig.audio.unmeasured)
        tested.append(one)
    }

    /// After a stall: turn the path by as much as the speakers fell behind, where the sound system told.
    private func turn(_ one: Tested) -> Bool {
        one.anchor = nil
        let late = rig.audio.lateSec - one.late
        let told = rig.audio.unmeasured == one.unmeasured && late != 0
        if told { one.path = one.path * Cx.polar(1, -2 * Double.pi * one.hz * late) }
        (one.late, one.unmeasured) = (rig.audio.lateSec, rig.audio.unmeasured)
        return told
    }

    /// The sound now takes another time from speakers to microphone: every path is off in timing.
    public func rebuffered(_ delay: Double) {
        delaySec = delay
        rig.watch()
        restart(rig.audio.heardSamples)
        log("rebuffered", ["delay_sec": delay])
        for one in tested { checkAnew(one.hz) }
    }

    private func sayStronger() {
        let playing = app.tones.filter { !$0.command.isZero }
        if !playing.isEmpty && playing.allSatisfy({ $0.own != nil }) {
            say("y: already at full strength, as set before")
            return
        }
        if playing.isEmpty {
            say("y: nothing is playing just now, so nothing changes")
            return
        }
        let names = playing.map { String(format: "%.0f Hz", $0.hum.hz) }.joined(separator: ", ")
        say("y: \(names) goes to full strength over about 4 seconds. "
            + "If it is not quieter, press n for another setting.")
    }

    private func sayTrial(_ context: Context) {
        let now = app.trying.map { (hz: Int($0.rounded(.toNearestOrEven)), setting: app.setting($0)) }
        if let now, let hz = app.trying, trial == nil || trial! != now {
            let turned = settingsDeg[now.setting]
            say("trying \(now.hz) Hz alone at full strength, setting \(now.setting + 1) of \(settingsDeg.count) "
                + String(format: "(timing %+.0f degrees). Give it 10 s, o compares with off. ", turned)
                + "y: that tone got quieter, keep it. n: next setting.")
            log("trying", ["hz": hz, "setting": now.setting, "degrees": turned])
        } else if now == nil && trial != nil && (context.quieter || context.worse) {
            let kept = app.confirmed.map { String(format: "%.0f Hz", $0) }.joined(separator: ", ")
            say("every hum has had its turn. Kept: \(kept.isEmpty ? "none" : kept).")
        }
        trial = now
    }

    private func note(_ context: Context) {
        let tones: [[String: Any]] = app.tones.map { t in
            ["hz": t.hum.hz, "level": t.hum.z.abs, "command": t.command, "lost": t.hum.lost,
             "strength": t.strength, "expected_db": expectedDb(t), "held": t.frozen,
             "mic_hz": raw.isEmpty ? 0 : reading(raw, rawStart, sampleRate, t.hum.hz).0.abs]
        }
        log("second", ["tones": tones, "silent": app.silentBecause, "confirmed": app.confirmed,
                       "moved_on": app.movedOn, "trying": app.trying as Any? ?? NSNull(), "worse": context.worse])
        var now = app.tones.filter { !$0.command.isZero }.map { String(format: "%.0f Hz", $0.playedHz) }
            .joined(separator: ", ")
        if now.isEmpty { now = app.silentBecause.isEmpty ? "nothing" : "nothing, \(app.silentBecause)" }
        if now != said {
            said = now
            say("playing against: \(now)")
        }
    }

    func log(_ kind: String, _ values: [String: Any]) {
        var entry = values
        entry["t"] = seconds
        entry["kind"] = kind
        history.append(entry)
        if history.count > 40_000 { history.removeFirst(20_000) } // the app runs for days
    }
}
