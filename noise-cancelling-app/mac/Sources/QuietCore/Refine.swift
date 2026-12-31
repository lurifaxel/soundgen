// Is the path still right while it plays? See `always_on/refine.py` and `spot_check.py`.
import Foundation

let glideSec = 0.1, holdDoubt = 0.15
private let pathStep = 0.15, refineSec = 8.0
private let tail = Int(0.6 * Double(sampleRate))
private let sizeLeast = 0.6, sizeMost = 1.6, turnedMost = Double.pi / 3, followedLeast = 0.5

struct Refining {
    let heard, command: Cx
    let hz, until: Double
    var weight = 0.0
    var mean = Cx.zero
}

private func readEnd(_ heard: [Double], _ start: Int, _ hz: Double) -> (Cx, Double) {
    let from = max(0, heard.count - tail)
    return reading(heard[from...], start + from, sampleRate, hz)
}

extension Live {
    /// A tone about to fade in, or to grow after a yes: hold the hum and watch what the speakers add.
    func beginRefining(_ shares: [Double], _ heard: [Double], _ start: Int, louder: Bool) {
        for (tone, was) in zip(app.tones, shares) {
            let fadingIn = was == 0 && tone.share > 0
            if !(fadingIn || (louder && tone.share > 0)) { continue }
            if let one = tested(at: tone.hum.hz), one.anchor != nil, one.spread <= holdDoubt { continue }
            tone.frozen = true
            let hz = tone.hum.hz
            let now = fadingIn ? tone.hum.z : readEnd(heard, start, hz).0
            refining[ObjectIdentifier(tone)] = Refining(heard: now, command: tone.before.command, hz: hz,
                                                        until: Double(at) / Double(sampleRate) + refineSec)
        }
    }

    func refine(_ heard: [Double], _ start: Int) {
        for tone in app.tones {
            let key = ObjectIdentifier(tone)
            guard var held = refining[key] else { continue }
            let one = tested(at: held.hz)
            let steady = Double(start + heard.count - tail) >= (changedSec + glideSec) * Double(sampleRate)
            let step = tone.command - held.command
            if let one, steady, heard.count >= tail, (step * one.path).abs > hardly * held.heard.abs {
                correct(one, &held, tone, (readEnd(heard, start, held.hz).0 - held.heard) / step)
                refining[key] = held
            }
            if tone.share == 0 || Double(at) / Double(sampleRate) >= held.until {
                tone.frozen = false
                if let one, held.weight != 0, one.anchor == nil { one.anchor = one.path }
                refining[key] = nil
            }
        }
    }

    private func correct(_ one: Tested, _ held: inout Refining, _ tone: Tone, _ added: Cx) {
        let turned = added / (one.anchor ?? one.path)
        if !(sizeLeast < turned.abs && turned.abs < sizeMost)
            || (one.anchor != nil && abs(turned.arg) > turnedMost) { return }
        let change = (tone.command - held.command).abs
        let weight = change * change
        held.weight += weight
        held.mean += (added - held.mean) * (weight / held.weight)
        let follow = max(followedLeast, 1 - 4 * one.spread)
        var wanted = one.anchor.map { $0 + follow * (held.mean - $0) } ?? held.mean
        let most = pathStep * one.path.abs
        if one.anchor != nil && (wanted - one.path).abs > most {
            wanted = one.path + (wanted - one.path) / (wanted - one.path).abs * most
        }
        one.path = wanted
        tone.hum.z = held.heard - one.path * held.command // the hum without what we played then
        log("path", ["hz": held.hz, "path": one.path])
    }
}

private let dipShare = 0.8, settleAgainSec = 25.0, offMost = 0.6, clearTimes = 8.0, longestDelaySec = 0.5
let spotFirstSec = 15.0, spotMostSec = 60.0

struct Spot {
    let tone: Tone
    let command, before: Cx
    var during = Cx.zero, change = Cx.zero
    var others = 0.0
    var heardAt: Double?
}

extension Live {
    /// Now and then one anti-tone is turned down a little: the microphone must change by what the path says.
    func spotCheck(_ heard: [Double], _ start: Int) {
        let now = Double(at) / Double(sampleRate)
        if delaySec > longestDelaySec || heard.count < tail { return }
        if app.tones.contains(where: \.hum.lost) { spotDue = max(spotDue, now + settleAgainSec) }
        guard var spot else {
            beginSpot(now, heard, start)
            return
        }
        let tone = spot.tone
        if !app.tones.contains(where: { $0 === tone }) || tone.share == 0 || tone.hum.lost || guardian.wary {
            endSpot(now)
            return
        }
        if spot.heardAt == nil { // the command now holds the change, played at the end of this step
            self.spot?.heardAt = now + delaySec + glideSec
            return
        }
        if Double(start + heard.count - tail) / Double(sampleRate) < spot.heardAt! { return }
        let (read, others) = readEnd(heard, start, tone.hum.hz)
        spot.others = max(spot.others, others)
        if tone.dip < 1 {
            (spot.during, spot.change, spot.heardAt) = (read, tone.command - spot.command, nil)
            tone.dip = 1
            self.spot = spot
            return
        }
        judge(now, spot, read)
    }

    private func beginSpot(_ now: Double, _ heard: [Double], _ start: Int) {
        if now < spotDue || !refining.isEmpty || guardian.wary { return }
        let steady = Double(start + heard.count - tail) >= (changedSec + glideSec) * Double(sampleRate)
        var chosen: Tone?
        for t in app.tones where !t.command.isZero && t.share == 1 && !(t.frozen || t.checking || t.hum.lost)
            && tested(at: t.hum.hz) != nil && steady {
            if chosen == nil || t.command.abs > chosen!.command.abs { chosen = t }
        }
        guard let tone = chosen else { return }
        let (read, others) = readEnd(heard, start, tone.hum.hz)
        spot = Spot(tone: tone, command: tone.command, before: read, others: others)
        (tone.dip, tone.checking) = (dipShare, true)
    }

    private func judge(_ now: Double, _ spot: Spot, _ after: Cx) {
        let expected = app.path(spot.tone.hum.hz) * spot.change
        let seen = spot.during - (spot.before + after) / 2
        // A reading that does not come back afterwards is the loop swinging on a wrong path.
        let unsteady = expected.isZero ? 0 : (after - spot.before).abs / 2 / expected.abs
        let wrong = expected.isZero ? 0 : max((seen / expected - Cx(1)).abs, unsteady)
        let clear = expected.abs > clearTimes * spot.others.squareRoot()
        log("spot check", ["hz": spot.tone.hum.hz, "off": wrong, "clear": clear])
        endSpot(now)
        if wrong <= offMost || !clear {
            (spotFailed, spotEvery) = (0, min(2 * spotEvery, spotMostSec))
            spotDue = now + spotEvery
            return
        }
        spotFailed += 1
        (spotDue, spotEvery) = (now, spotFirstSec) // again at once
        if spotFailed >= 2 {
            (spotFailed, spotDue) = (0, now + spotFirstSec)
            checkAnew(spot.tone.hum.hz)
        }
    }

    private func endSpot(_ now: Double) {
        if let tone = spot?.tone { (tone.dip, tone.checking) = (1, false) }
        (spot, spotDue) = (nil, now + spotEvery)
    }
}
