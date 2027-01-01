// Quiet where the phone lies, beside your head, after one measurement there. Start at `measureBeside`.
// What is found is kept as a setting that always-on plays from then on. See `live_ears_beside.py`, whose idea this is.
//
// The phone has a clock of its own. So each speaker's way to the phone is taken as a ratio: what the speaker adds
// there, over what the hum there is to the hum at the Mac in the same seconds. That is the way expressed in the
// Mac's terms, and the two clocks' difference cancels.
import Foundation

/// The phone's microphone, on its own sample numbers.
public protocol PhoneEar {
    /// The `seconds` of sound that ended `ago` seconds before now, or nil where they have not arrived whole.
    func window(ago: Double, seconds: Double) -> (sound: [Double], first: Int, rate: Int)?
}

public struct Beside {
    public let hz: Double
    public let quieterDb: Double // at the phone, with the anti-tone on against off
    public let kept: Bool
}

private let strength = 0.7 // of the anti-tone that silences the phone's spot: the ears are not quite there
private let passDb = 3.0, arriveSec = 0.4
private let checkRounds = 3, besideLoudness = 0.02

struct Heard {
    var mac: [Cx], phone: [Cx]
}

struct Turns {
    let play: ([Playing]) -> Void
    let rig: Rig
    let phone: PhoneEar
    let hz: [Double]
    var settle = 0.6, length = 1.2

    /// Play `tones` and read every hum at both microphones once they have settled. Sound that the phone lost is
    /// waited for twice more.
    func read(_ tones: [Playing]) -> Heard? {
        for _ in 0..<3 {
            if let heard = once(tones) { return heard }
        }
        return nil
    }

    private func once(_ tones: [Playing]) -> Heard? {
        play(tones)
        rig.sleep(settle + length + arriveSec)
        let (mac, start) = rig.audio.recent(length + arriveSec)
        let part = mac.prefix(Int(length * Double(sampleRate)))
        guard let there = phone.window(ago: arriveSec, seconds: length) else { return nil }
        return Heard(mac: hz.map { reading(part, start, sampleRate, $0).0 },
                     phone: hz.map { reading(there.sound[...], there.first, there.rate, $0).0 })
    }
}

/// Each speaker alone, between silences: its way to the Mac microphone and, in the same terms, to the phone.
/// `noise` is how loud the hum is at the phone against at the Mac.
func ways(_ turns: Turns, rounds: Int = 3) -> [(mac: (Cx, Cx), phone: (Cx, Cx), noise: Double)]? {
    var sums = turns.hz.map { _ in (mac: (Cx.zero, Cx.zero), phone: (Cx.zero, Cx.zero), noise: 0.0) }
    guard var before = turns.read([]) else { return nil }
    for _ in 0..<rounds {
        for speaker in 0..<2 {
            let loud = Cx(min(besideLoudness, maxAntiAmplitude))
            let tones = turns.hz.map {
                Playing(hz: $0, left: speaker == 0 ? loud : .zero, right: speaker == 1 ? loud : .zero)
            }
            guard let during = turns.read(tones), let after = turns.read([]) else { return nil }
            for i in turns.hz.indices {
                let added = during.mac[i] - (before.mac[i] + after.mac[i]) / 2
                let ratio = (before.phone[i] / before.mac[i] + after.phone[i] / after.mac[i]) / 2
                let there = (during.phone[i] / ratio - (during.mac[i] - added)) / loud
                if speaker == 0 { sums[i].noise += ratio.abs / Double(rounds) }
                let here = added / loud
                if speaker == 0 {
                    sums[i].mac.0 = sums[i].mac.0 + here / Double(rounds)
                    sums[i].phone.0 = sums[i].phone.0 + there / Double(rounds)
                } else {
                    sums[i].mac.1 = sums[i].mac.1 + here / Double(rounds)
                    sums[i].phone.1 = sums[i].phone.1 + there / Double(rounds)
                }
            }
            before = after
        }
    }
    return sums
}

/// How much quieter the phone hears each hum with its anti-tone on than off, in turns.
private func quieter(_ turns: Turns, _ times: [Pair], _ sums: [Pair]) -> [Double]? {
    var off = turns.hz.map { _ in [Double]() }, on = turns.hz.map { _ in [Double]() }
    for _ in 0..<checkRounds {
        guard let silent = turns.read([]) else { return nil }
        let tones = turns.hz.indices.map { i -> Playing in
            let cancel = -silent.mac[i] / (sums[i].0 + sums[i].1)
            func capped(_ one: Cx) -> Cx { one / max(1, one.abs / maxAntiAmplitude) }
            return Playing(hz: turns.hz[i], left: capped(times[i].0 * cancel), right: capped(times[i].1 * cancel))
        }
        guard let playing = turns.read(tones) else { return nil }
        for i in turns.hz.indices {
            off[i].append(silent.phone[i].abs)
            on[i].append(playing.phone[i].abs)
        }
    }
    return turns.hz.indices.map { 20 * log10(max(median(off[$0]), 1e-12) / max(median(on[$0]), 1e-12)) }
}

/// Measure every hum of `hz` beside the head and keep what makes it quieter there. Nil where the phone went silent.
func measureBeside(_ play: @escaping ([Playing]) -> Void, _ rig: Rig, _ phone: PhoneEar, _ hz: [Double],
                   _ store: Store) -> [Beside]? {
    let turns = Turns(play: play, rig: rig, phone: phone, hz: hz)
    defer { play([]) }
    guard let found = ways(turns) else { return nil }
    let times: [Pair] = found.map { one in
        let both = one.mac.0 + one.mac.1
        let size = one.phone.0.abs * one.phone.0.abs + one.phone.1.abs * one.phone.1.abs
        let scale = strength / max(size, 1e-18)
        return (scale * (one.phone.0.conj * both), scale * (one.phone.1.conj * both))
    }
    guard let gains = quieter(turns, times, found.map(\.mac)) else { return nil }
    return hz.indices.map { i in
        let (both, kept) = (found[i].mac.0 + found[i].mac.1, gains[i] >= passDb)
        store.put(hz[i], kept ? times[i] : nil, split: (found[i].mac.0 / both, found[i].mac.1 / both), size: both.abs)
        return Beside(hz: hz[i], quieterDb: gains[i], kept: kept)
    }
}
