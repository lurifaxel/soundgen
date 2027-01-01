// A made-up Mac for `Live`, in made-up time, so the app is checked without a sound. See `always_on/made_up_mac.py`.
// The core runs as on a Mac; only waiting is replaced by rendering the sound.
import CAudio
import Foundation

private let block = 1200
let madeUpWays: [(gain: Double, late: Int)] = [(0.8, 7200), (0.7, 7260)] // each speaker to the microphone

public final class MadeUpRig: Rig {
    public var hums: [(hz: Double, level: Double)]
    public var others: [(hz: Double, level: Double)] = [] // other sound in the room
    public var moved = (gain: 1.0, late: 0) // louder and later than tested: the Mac has been moved
    public var trouble = ""
    private let deadHz: Double?
    private var played: [Double] // left and right, interleaved
    private var seen = 0
    private var stalledSec = 0.0
    private var noise: Noise

    public init(hums: [(hz: Double, level: Double)], deadHz: Double? = nil, seed: UInt64 = 1, seconds: Int = 900) {
        (self.hums, self.deadHz, noise) = (hums, deadHz, Noise(seed))
        played = [Double](repeating: 0, count: 2 * seconds * sampleRate)
        super.init(Audio(slots: toneSlots))
    }

    func played(_ speaker: Int, at sample: Int) -> Double { sample < 0 ? 0 : played[2 * sample + speaker] }

    public var delaySec: Double { Double(madeUpWays[0].late) / Double(sampleRate) }

    /// The sound system falls behind, as the real Mac's does: the speakers are later, and both stamps say it.
    public func stall(_ seconds: Double) {
        stalledSec += seconds
        moved.late += Int((seconds * Double(sampleRate)).rounded(.toNearestOrEven))
    }

    public override func watch() { (trouble, seen) = ("", audio.slips) }
    public override func spoiled() -> String { !trouble.isEmpty ? trouble : audio.slips > seen ? stalledWhy : "" }

    public override func sleep(_ seconds: Double) {
        for _ in 0..<Int((seconds * Double(sampleRate) / Double(block)).rounded(.toNearestOrEven)) { step() }
    }

    private func step() {
        let start = audio.heardSamples
        var sound = [Double](repeating: 0, count: block)
        for i in 0..<block { sound[i] = 1e-5 * noise.next() }
        for tone in others + hums {
            for i in 0..<block {
                sound[i] += tone.level * cos(2 * Double.pi * tone.hz * Double(start + i) / Double(sampleRate))
            }
        }
        var ways = madeUpWays.enumerated().map { (speaker: $0.offset, gain: $0.element.gain, late: $0.element.late) }
        if let deadHz { // a second way to the microphone that cancels the first at one pitch
            let half = Int((Double(sampleRate) / (2 * deadHz)).rounded(.toNearestOrEven))
            ways += ways.map { ($0.speaker, 0.97 * $0.gain, $0.late + half) }
        }
        for way in ways {
            let gain = moved.gain * way.gain, late = way.late + moved.late
            for i in 0..<block where start + i - late >= 0 {
                sound[i] += gain * played[2 * (start + i - late) + way.speaker]
            }
        }
        let at = 100 + Double(start) / Double(sampleRate) + stalledSec
        sound.withUnsafeBufferPointer { heard in
            played.withUnsafeMutableBufferPointer { out in
                aud_process(audio.core, heard.baseAddress, out.baseAddress! + 2 * start, Int32(block), at, at + 0.2,
                            false)
            }
        }
    }
}

/// A phone beside the head of a made-up Mac: its own ways from the speakers, its own noise and its own clock.
public final class MadeUpPhone: PhoneEar {
    private let rig: MadeUpRig
    private let ways: [(gain: Double, late: Int)] = [(0.5, 7380), (0.9, 7530)]
    private let rate = 8000, clockOff = 1.00004, began = 12_345 // samples already counted when the Mac started
    public let hums: [(hz: Double, level: Double, turned: Double)]

    /// Where the phone is from the middle of the head as it usually is: sideways, towards the screen, up (m). Set it
    /// to move the phone about, as `Follow.swift` needs; nil is the one spot beside the head.
    public var at: [Double]?

    public init(_ rig: MadeUpRig, hums: [(hz: Double, level: Double, turned: Double)]) {
        (self.rig, self.hums) = (rig, hums)
    }

    public func window(ago: Double, seconds: Double) -> (sound: [Double], first: Int, rate: Int)? {
        let now = Double(rig.audio.heardSamples) / Double(sampleRate)
        let perSec = Double(rate) * clockOff
        let first = Int((now - ago - seconds) * perSec) + began, count = Int(seconds * Double(rate))
        // How much longer the way is to where the phone is now, from each speaker and from the noise, in seconds.
        let further = [[-0.15, 0.55, -0.2], [0.15, 0.55, -0.2], [1.5, 0.8, 0.0]].map { from -> Double in
            guard let spot = at else { return 0 }
            func far(_ to: [Double]) -> Double { zip(from, to).reduce(0) { $0 + pow($1.0 - $1.1, 2) }.squareRoot() }
            return (far(spot) - far([0, 0, 0])) / 343
        }
        let sound = (first..<first + count).map { n -> Double in
            let at = Double(n - began) / perSec
            let sample = Int(at * Double(sampleRate))
            var heard = hums.reduce(0) { $0 + $1.level * cos(2 * Double.pi * $1.hz * (at - further[2]) + $1.turned) }
            for (speaker, way) in ways.enumerated() {
                let longer = Int((further[speaker] * Double(sampleRate)).rounded())
                heard += way.gain * rig.played(speaker, at: sample - way.late - longer)
            }
            return heard
        }
        return (sound, first, rate)
    }
}

/// Gaussian noise that `parity.py` can repeat exactly.
private struct Noise {
    private var state: UInt64
    init(_ seed: UInt64) { state = seed }

    private mutating func uniform() -> Double {
        state = state &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
        return (Double(state >> 11) + 0.5) / 9_007_199_254_740_992
    }

    mutating func next() -> Double {
        let size = (-2 * log(uniform())).squareRoot()
        return size * cos(2 * Double.pi * uniform())
    }
}
