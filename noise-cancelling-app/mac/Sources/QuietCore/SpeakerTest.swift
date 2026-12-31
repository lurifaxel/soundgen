// How does the microphone hear each speaker, at the pitch of a hum? See `always_on/speaker_test.py`.
import Foundation

let settleSec = 0.25, testWindowSec = 0.4
private let roundsLeast = 2, roundsMost = 6
private let firstLoudness = 0.015, sureSpread = 0.2, enough = 0.4
private let speakersApartDb = 13.0, hardlyShare = 0.15
let hardly = hardlyShare
let probeDoubt = 0.5, probeSize = (0.5, 2.0), probeShare = 0.15, clearDoubt = 0.05, softDoubt = 0.3

final class Tested {
    let hz: Double
    var path: Cx
    let bad: String
    var anchor: Cx?
    let spread: Double
    let split: Pair
    let level: Double
    var late = 0.0 // the sound system's `lateSec` and `unmeasured` stalls that `path` allows for
    var unmeasured = 0
    init(hz: Double, path: Cx, bad: String, spread: Double = 0, split: Pair, level: Double) {
        (self.hz, self.path, self.bad, self.anchor) = (hz, path, bad, path)
        (self.spread, self.split, self.level) = (spread, split, level)
    }
}

struct Speakers {
    var left = Cx.zero, right = Cx.zero
    var spread = Double.infinity, loudness = 0.0
    var rounds = 0
    var sure: Bool { spread < enough }
}

private struct Tried {
    let hz: Double
    var loudness = firstLoudness
    var done = false
    var added: [(speaker: Int, what: Cx, loud: Double)] = []
}

typealias Play = ([Playing]) -> Void

/// Each of `hums` tried; `playing` goes on.
func measure(_ play: Play, _ rig: Rig, _ hums: [Double], _ playing: [Playing], _ largest: Double,
             settle: Double) -> [Speakers] {
    var tried = hums.map { Tried(hz: $0) }

    func turn(_ speaker: Int?) -> [Cx] {
        play(playing + tried.map { hum in
            var on = (Cx.zero, Cx.zero)
            if let speaker, !hum.done {
                if speaker == 0 { on.0 = Cx(min(hum.loudness, largest)) } else { on.1 = Cx(min(hum.loudness, largest)) }
            }
            return Playing(hz: hum.hz, left: on.0, right: on.1)
        })
        rig.sleep(settle + testWindowSec)
        let (heard, start) = rig.audio.recent(testWindowSec)
        return tried.map { reading(heard, start, sampleRate, $0.hz).0 }
    }

    var found = hums.map { _ in Speakers() }
    var before = turn(nil)
    var offs = [before]
    for rounds in 1...roundsMost {
        for speaker in 0..<2 {
            let during = turn(speaker), after = turn(nil)
            for i in tried.indices where !tried[i].done {
                let what = during[i] - (before[i] + after[i]) / 2
                tried[i].added.append((speaker, what, tried[i].loudness))
            }
            before = after
            offs.append(after)
        }
        if rounds == 1 {
            judgeQuickly(&tried, &found, offs)
        } else if rounds >= roundsLeast {
            for i in tried.indices where !tried[i].done {
                found[i] = average(tried[i], rounds)
                tried[i].done = found[i].spread < sureSpread
                if !tried[i].done { tried[i].loudness = min(2 * tried[i].loudness, largest) }
            }
        }
        if tried.allSatisfy(\.done) { break }
    }
    play(playing)
    return found
}

private func judgeQuickly(_ tried: inout [Tried], _ found: inout [Speakers], _ offs: [[Cx]]) {
    for i in tried.indices {
        let wobble = (offs[1][i] - (offs[0][i] + offs[2][i]) / 2).abs
        let left = tried[i].added[0], right = tried[i].added[1]
        let spread = 3.0.squareRoot() * wobble / max((left.what + right.what).abs, 1e-12)
        if spread < sureSpread / 2 {
            found[i] = Speakers(left: left.what / left.loud, right: right.what / left.loud, spread: spread,
                                loudness: left.loud, rounds: 1)
            tried[i].done = true
        }
    }
}

private func average(_ hum: Tried, _ rounds: Int) -> Speakers {
    var paths: [Cx] = []
    var spreadSum = 0.0
    for speaker in 0..<2 {
        let said = hum.added.filter { $0.speaker == speaker }
        let squares = said.reduce(0) { $0 + $1.loud * $1.loud }
        let path = said.reduce(Cx.zero) { $0 + $1.what * $1.loud } / squares
        let off = said.reduce(0.0) { sum, one in
            let miss = (one.what - path * one.loud).abs
            return sum + miss * miss
        }
        spreadSum += off / Double(said.count - 1) / squares
        paths.append(path)
    }
    let spread = spreadSum.squareRoot() / max((paths[0] + paths[1]).abs, 1e-12)
    return Speakers(left: paths[0], right: paths[1], spread: spread, loudness: hum.loudness, rounds: rounds)
}

/// Both speakers at once, one turn, for a pitch whose speakers are known but for their timing.
private func probe(_ play: Play, _ rig: Rig, _ hz: Double, _ playing: [Playing], _ settle: Double,
                   _ loud: Double) -> (Cx, Double) {
    func read(_ seconds: Double) -> (Cx, Cx) {
        let (heard, start) = rig.audio.recent(seconds)
        let half = heard.count / 2
        return (reading(heard[0..<half], start, sampleRate, hz).0,
                reading(heard[half..<2 * half], start + half, sampleRate, hz).0)
    }
    let quiet = read(2 * testWindowSec)
    let before = (quiet.0 + quiet.1) / 2
    play(playing + [Playing(hz: hz, left: Cx(loud), right: Cx(loud))])
    rig.sleep(settle + 2 * testWindowSec)
    let (first, second) = read(2 * testWindowSec)
    play(playing)
    let added = (first + second) / 2 - before
    return (added / loud, (second - first).abs / max(added.abs, 1e-12))
}

/// A probe of speakers known to be heard `size` loud, against a hum at `level`: soft, then plainly if need be.
func check(_ play: Play, _ rig: Rig, _ hz: Double, _ playing: [Playing], _ largest: Double, _ settle: Double,
           _ level: Double, _ size: Double) -> (read: Cx, doubt: Double, heard: Double, loud: Double) {
    let soft = min(firstLoudness, probeShare * level / max(size, 1e-12))
    var result = (read: Cx.zero, doubt: 0.0, heard: 0.0, loud: 0.0)
    for loud in [soft, firstLoudness] {
        let (read, doubt) = probe(play, rig, hz, playing, settle, min(loud, largest))
        result = (read, doubt, read.abs / max(size, 1e-12), loud)
        if doubt <= (loud == soft ? softDoubt : probeDoubt) && probeSize.0 < result.heard && result.heard < probeSize.1 {
            break
        }
    }
    return result
}

func whyNot(_ left: Cx, _ right: Cx, _ level: Double, _ knob: Cx?, _ largest: Double) -> String {
    let both = (left + right).abs
    if both * largest < hardlyShare * level { return "the Mac hears its speakers badly there" }
    if 20 * abs(log10(max(left.abs, 1e-12) / max(right.abs, 1e-12))) > speakersApartDb {
        return "one speaker is hardly heard"
    }
    if let knob, cautious * knob.abs * level / max(both, 1e-12) > largest {
        return "the hum is louder than the speakers may answer"
    }
    return ""
}
