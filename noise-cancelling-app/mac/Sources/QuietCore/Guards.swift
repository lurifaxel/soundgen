// The runaway stop (`always_on/growth.py`), and when what was measured no longer holds (`recover.py`).
import Foundation

private let runawayRatio = 1.5, runawayUpdates = 3 // first_run/checks.py
private let toneStrikes = 2, allStrikes = 4
let strikesForGood = toneStrikes
private let benchSec = 300.0, benchLonger = 3.0 // before a hum given up on is tried again

struct Guard {
    private struct One {
        var hz: Double
        var loudest = 0.0
        var played = false
        var louder = 0, strikes = 0
    }
    private var hums: [One] = []

    private mutating func index(_ hz: Double) -> Int {
        if let found = hums.firstIndex(where: { abs($0.hz - hz) <= sameHz }) {
            hums[found].hz = hz
            return found
        }
        hums.append(One(hz: hz))
        return hums.count - 1
    }

    /// The pitches that have seemed to grow long enough; `noise` is the last second, our sound taken off.
    mutating func grown(_ tones: [Tone], _ noise: [Double], _ start: Int, _ rate: Int) -> [Double] {
        var found: [Double] = []
        for tone in tones {
            let i = index(tone.hum.hz)
            if tone.command.isZero && tone.before.command.isZero {
                hums[i].loudest = max(hums[i].loudest, tone.hum.z.abs)
            }
            if tone.command.isZero || tone.frozen || noise.isEmpty {
                hums[i].louder = 0
                continue
            }
            if !hums[i].played {
                hums[i].played = true
                hums[i].loudest = max(hums[i].loudest, tone.hum.z.abs)
            }
            let (heard, others) = reading(noise, start, rate, tone.hum.hz)
            let louder = heard.abs - 3 * others.squareRoot() > runawayRatio * hums[i].loudest
            hums[i].louder = louder ? hums[i].louder + 1 : 0
            if hums[i].louder >= runawayUpdates { found.append(tone.hum.hz) }
        }
        return found
    }

    /// With everything silent `hz` is at `level`: whether it is still loud, and so was the room's own sound.
    mutating func heardAlone(_ hz: Double, _ level: Double) -> Bool {
        let i = index(hz)
        hums[i].louder = 0
        if level > runawayRatio * hums[i].loudest {
            hums[i].loudest = level
            return true
        }
        hums[i].strikes += 1
        return false
    }

    var wary: Bool { hums.contains { $0.louder > 0 } }
    mutating func strikes(_ hz: Double) -> Int {
        let i = index(hz)
        return hums[i].strikes
    }
    var giveUp: Bool { hums.reduce(0) { $0 + $1.strikes } >= allStrikes }
    mutating func forget() {
        for i in hums.indices { (hums[i].loudest, hums[i].played, hums[i].louder) = (0, false, 0) }
    }
}

private let lostTimes = 2, againSec = 60.0, heardAloneSec = 2.5
let goneShare = 0.6
private let sameSourceHz = 6.0

struct Doubt {
    var benched: [(hz: Double, at: Double)] = [] // hums given up on, and when to try each again

    /// Sit `hz` out, and say for how many seconds.
    mutating func bench(_ hz: Double, _ now: Double, _ timesBefore: Int) -> Double {
        let wait = benchSec * pow(benchLonger, Double(timesBefore))
        benched.append((hz, now + wait))
        return wait
    }

    /// The pitches whose wait is over, once each.
    mutating func back(_ now: Double) -> [Double] {
        let due = benched.filter { now >= $0.at }.map(\.hz)
        benched.removeAll { now >= $0.at }
        return due
    }

    private var unjudged: [(hz: Double, at: Double)] = []
    private var lostAt: [(hz: Double, at: Double)] = []
    private var again: [(hz: Double, split: Pair, size: Double)] = []
    private var waiting: [(hz: Double, level: Double)] = []

    /// The pitches to check anew, given those just `lost`.
    mutating func judge(_ now: Double, _ lost: [Double], _ stopped: (Double) -> Bool) -> [Double] {
        let due = unjudged.filter { now - $0.at >= heardAloneSec }
        unjudged = unjudged.filter { now - $0.at < heardAloneSec } + lost.map { ($0, now) }
        lostAt = lostAt.filter { now - $0.at < againSec }
        lostAt += due.filter { !stopped($0.hz) }
        return due.map(\.hz).filter { hz in lostAt.filter { abs(hz - $0.hz) <= sameHz }.count >= lostTimes }
    }

    mutating func forget(_ hz: Double, _ split: Pair, _ size: Double, _ level: Double) {
        lostAt = lostAt.filter { abs($0.hz - hz) > sameHz }
        _ = take(hz)
        again.append((hz, split, size))
        waiting.removeAll { $0.hz == hz }
        waiting.append((hz, level))
    }

    /// For the check anew, once.
    mutating func take(_ hz: Double) -> (split: Pair, size: Double)? {
        guard let i = again.firstIndex(where: { abs($0.hz - hz) <= sameHz }) else { return nil }
        let one = again.remove(at: i)
        return (one.split, one.size)
    }

    func away(_ hz: Double, _ level: Double) -> Bool {
        waiting.contains { abs(hz - $0.hz) <= sameHz && level < goneShare * $0.level }
    }
}

/// What a hum that moved to another pitch leaves behind.
func remnants(_ tones: [Tone], _ testedLevel: (Double) -> Double) -> [Tone] {
    func gone(_ tone: Tone) -> Bool { tone.hum.z.abs < goneShare * testedLevel(tone.hum.hz) }
    return tones.filter { old in
        gone(old) && tones.contains { new in
            let apart = abs(new.hum.hz - old.hum.hz)
            return apart > 0 && apart <= sameSourceHz && testedLevel(new.hum.hz) > 0 && !gone(new)
                && new.hum.z.abs > old.hum.z.abs
        }
    }
}
