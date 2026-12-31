// Where is a hum now, when other sound may cover it? See `always_on/follow.py`. Start at `Hum.hear`.
import Foundation

let readingWindowSec = 0.5
private let besideHz = [6.0, 8, 10, 12]
private let drift = 0.3, surprise = 5.0, goneAfter = 3, movedSec = 6.0
private let pitchGain = 0.6, pitchStep = 0.01
private let lostShare = 0.6, foundShare = 0.4

/// The phasor at `hz` of each stretch of `size` samples, `hop` apart, and the power of what else is around it.
func readings(_ sound: ArraySlice<Double>, _ first: Int, _ rate: Int, _ hz: Double, _ size: Int,
              _ hop: Int) -> (phasors: [Cx], others: [Double]) {
    guard size > 1, hop > 0, sound.count >= size else { return ([], []) }
    let window = hanning(size)
    let gain = 2.0 / window.reduce(0, +)
    let at = [hz] + besideHz.flatMap { [hz - $0, hz + $0] }
    var phasors: [Cx] = [], others: [Double] = []
    let starts = Array(stride(from: 0, through: sound.count - size, by: hop))
    var found = [[Cx]](repeating: [Cx](repeating: .zero, count: at.count), count: starts.count)
    sound.withUnsafeBufferPointer { s in
        for (k, pitch) in at.enumerated() {
            let step = -2 * Double.pi * pitch / Double(rate)
            let basis = (0..<size).map { window[$0] * Cx.polar(1, step * Double($0)) }
            for (f, start) in starts.enumerated() {
                var re = 0.0, im = 0.0
                for n in 0..<size {
                    re += basis[n].re * s[start + n]
                    im += basis[n].im * s[start + n]
                }
                found[f][k] = gain * (Cx.polar(1, step * Double(first + start)) * Cx(re, im))
            }
        }
    }
    for row in found {
        phasors.append(row[0])
        others.append(median(row.dropFirst().map { $0.abs * $0.abs }))
    }
    return (phasors, others)
}

/// The phasor at `hz` in a short stretch of sound, and the power of what else is around it.
func reading(_ sound: ArraySlice<Double>, _ first: Int, _ rate: Int, _ hz: Double) -> (Cx, Double) {
    let found = readings(sound, first, rate, hz, sound.count, sound.count)
    return found.phasors.isEmpty ? (.zero, 0) : (found.phasors[0], found.others[0])
}

func reading(_ sound: [Double], _ first: Int, _ rate: Int, _ hz: Double) -> (Cx, Double) {
    reading(sound[...], first, rate, hz)
}

/// One phasor at a pitch, `Re(z * exp(2j*pi*hz*t))`, kept from reading to reading.
public struct Hum {
    public var hz: Double
    public var z: Cx
    var variance: Double
    var surprised = 0, quiet = 0
    public var lost = false

    init(_ hz: Double, _ z: Cx, _ variance: Double) { (self.hz, self.z, self.variance) = (hz, z, variance) }

    /// Take in the latest sound at the microphone, the Mac's own taken off.
    mutating func hear(_ noise: [Double], _ first: Int, _ rate: Int, _ most: Double = 1) {
        let size = Int(readingWindowSec * Double(rate))
        for start in stride(from: noise.count % size, to: noise.count, by: size) {
            predict(readingWindowSec)
            let before = hz
            let (heard, others) = reading(noise[start..<start + size], first + start, rate, hz)
            correct(heard, others, most)
            let middle = (Double(first + start) + Double(size) / 2) / Double(rate)
            z *= Cx.polar(1, 2 * Double.pi * (before - hz) * middle) // the same wave, told at the new pitch
        }
        let share = variance.squareRoot() / max(z.abs, 1e-12)
        lost = share > (lost ? foundShare : lostShare)
    }

    /// Follow a gradual timing change without aging the estimate on rejected test readings.
    mutating func followPhase(_ heard: Cx, _ others: Double, _ seconds: Double, _ middle: Double, _ most: Double) {
        if z.isZero || heard.isZero || Swift.abs((heard / z).arg) > 2 * Double.pi * pitchStep * seconds { return }
        predict(seconds)
        let before = hz, level = z.abs
        correct(heard, others, most)
        if z.abs != 0 { z *= level / z.abs }
        z *= Cx.polar(1, 2 * Double.pi * (before - hz) * middle)
    }

    private mutating func predict(_ seconds: Double) {
        variance += drift * z.abs * drift * z.abs * seconds
    }

    private mutating func correct(_ heard: Cx, _ others: Double, _ most: Double) {
        let error = heard - z
        let total = variance + others
        if error.abs * error.abs > surprise * surprise * total {
            surprised += 1
            quiet = heard.abs < 0.5 * z.abs ? quiet + 1 : 0
            if quiet >= goneAfter || Double(surprised) * readingWindowSec >= movedSec {
                (z, variance, surprised, quiet) = (heard, others, 0, 0)
            }
            return
        }
        (surprised, quiet) = (0, 0)
        let gain = min(most, total > 0 ? variance / total : 1)
        if z.abs > 0 && heard.abs > 0 { // a slow turn of the readings is a pitch a little off
            let by = pitchGain * gain * (heard / z).arg / (2 * Double.pi * readingWindowSec)
            hz += min(max(by, -pitchStep), pitchStep)
        }
        z += gain * error
        variance *= 1 - gain
    }
}
