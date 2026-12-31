// Which steady tones are there, and how much do ears make of them? See `listen/tones.py`, `listen/hum_check.py`.
import Foundation

/// How much ears make of a pitch, as a factor on power (the A curve).
func aWeight(_ hz: Double) -> Double {
    let f2 = hz * hz
    let root = ((f2 + 107.7 * 107.7) * (f2 + 737.9 * 737.9)).squareRoot()
    let gain = 12194.0 * 12194.0 * f2 * f2 / ((f2 + 20.6 * 20.6) * root * (f2 + 12194.0 * 12194.0))
    let up = gain * pow(10, 2.0 / 20)
    return up * up
}

/// The pitches of the tones that stand out from their surroundings, strongest first (`find_tones`).
func findTones(_ samples: [Double], _ rate: Int, lowHz: Double, highHz: Double) -> [Double] {
    let mean = samples.reduce(0, +) / Double(samples.count)
    let window = hanning(samples.count)
    let size = 4 * samples.count
    let scale = 2 / window.reduce(0, +)
    let spectrum = rfft(zip(samples, window).map { ($0 - mean) * $1 }, size)
    let db = spectrum.map { 20 * log10(max($0.abs * scale, 1e-12)) }
    let binHz = Double(rate) / Double(size)
    let surroundings = Int(30 / binHz)
    let first = max(1, Int(lowHz / binHz)), last = min(db.count - 2, Int(highHz / binHz))
    var found: [(hz: Double, db: Double)] = []
    guard first < last else { return [] }
    for index in (first..<last).sorted(by: { db[$0] > db[$1] }) {
        if found.count >= 5 { break }
        if !found.isEmpty && db[index] < found[0].db - 30 { break }
        let peak = db[index] >= db[index - 1] && db[index] >= db[index + 1]
        if !peak || found.contains(where: { abs(Double(index) * binHz - $0.hz) < 8 }) { continue }
        let around = Array(db[max(0, index - surroundings)..<min(db.count, index + surroundings)])
        if db[index] - median(around) < 20 { continue }
        let (a, b, c) = (db[index - 1], db[index], db[index + 1])
        let curve = a - 2 * b + c
        let shift = curve != 0 ? 0.5 * (a - c) / curve : 0 // fit a parabola to the peak
        found.append(((Double(index) + shift) * binHz, b))
    }
    return found.map(\.hz)
}

private let bandHz = 100.0

/// A tone's level over what the noise in its critical band would mask; below 0 it is hardly heard.
func standsOutDb(_ samples: [Double], _ pitch: Double, _ rate: Int) -> Double {
    let window = hanning(samples.count)
    let windowPower = window.reduce(0) { $0 + $1 * $1 }
    let spectrum = rfft(zip(samples, window).map(*), samples.count)
    var tone = 0.0
    var beside: [Double] = []
    for (k, bin) in spectrum.enumerated() {
        let off = abs(Double(k) * Double(rate) / Double(samples.count) - pitch)
        if off > bandHz / 2 { continue }
        let power = bin.abs * bin.abs * 2 / windowPower / Double(samples.count)
        if off <= 1 { tone += power }
        if off > 2 { beside.append(power) }
    }
    let noise = median(beside) / log(2) * bandHz * Double(samples.count) / Double(rate)
    return 10 * log10(tone / max(noise, 1e-30)) + 2
}
