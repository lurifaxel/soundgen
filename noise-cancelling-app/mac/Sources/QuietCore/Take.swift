// Which hums has the room had for long enough to take on? See `always_on/take.py`. Start at `newHums`.
import Foundation

let takeSec = 16, quickSec = 4, savedSec = 2
private let quickAboveDb = 15.0, quickAgree = 0.1, takeSameHz = 1.0
private let parts = 8, partsNeeded = 6, agreeShare = 0.35, standsOutLeast = 6.0
private let spectrumSec = 4, betweenPct = 30.0, peakDb = 10.0, aroundHz = 20.0, apartHz = 4.0
private let cleanFromHz = 40.0, cleanUpToHz = 1000.0, faintestDb = 30.0, mostPeaks = 5, foretoldLeast = 0.7

typealias ReadPart = (ArraySlice<Double>, Int, Int, Double) -> Cx

/// The hums in `noise`, `takeSec` of the room with the Mac's own sound taken off, but for those `known`, at the
/// pitches of `band`.
func newHums(_ noise: [Double], _ first: Int, _ rate: Int, _ known: [Double], _ band: (low: Double, high: Double))
    -> [Hum] {
    var hums: [Hum] = []
    func new(_ hz: Double) -> Bool { (known + hums.map(\.hz)).allSatisfy { abs(hz - $0) > takeSameHz } }
    for hz in findTones(noise, rate, lowHz: band.low, highHz: band.high) where new(hz) {
        if let hum = held(noise[...], first, rate, hz, whole), standsOutDb(noise, hz, rate) >= standsOutLeast {
            hums.append(hum)
        }
    }
    for hz in peaksBetween(noise, rate, band) where new(hz) {
        if let hum = held(noise[...], first, rate, hz, whereQuiet),
           hum.hz >= band.low, hum.hz <= band.high, new(hum.hz) {
            hums.append(hum)
        }
    }
    return hums.filter { foretold(noise, first, rate, $0.hz) >= foretoldLeast }
}

/// How much of what is heard at `hz` in one second was already there two seconds before.
private func foretold(_ noise: [Double], _ first: Int, _ rate: Int, _ hz: Double) -> Double {
    let heard = stride(from: 0, through: noise.count - rate, by: rate).map {
        reading(noise[$0..<$0 + rate], first + $0, rate, hz).0
    }
    guard heard.count > 2 else { return .nan }
    let same = median((2..<heard.count).map { (heard[$0] * heard[$0 - 2].conj).re })
    return same / max(median(heard.map { $0.abs * $0.abs }), 1e-24)
}

/// The one tone in `noise` if it and its harmonics are clearly all there is, and it is dead steady. Outside the
/// reach only a `saved` pitch counts.
func cleanHum(_ noise: [Double], _ first: Int, _ rate: Int, _ saved: (Double) -> Bool, _ reach: Reach) -> Hum? {
    let window = hanning(noise.count)
    let level = rfft(zip(noise, window).map(*), 4 * noise.count).map(\.abs)
    let binHz = Double(rate) / (4 * Double(noise.count))
    let low = Int(reach.lowestHz / binHz), high = Int(reach.highestHz / binHz), top = Int(cleanUpToHz / binHz)
    func loudest(_ start: Int, _ end: Int) -> Int { (start..<end).reduce(start) { level[$1] > level[$0] ? $1 : $0 } }
    func inRange(_ hum: Hum?, _ lowest: Double, _ highest: Double) -> Hum? {
        hum.flatMap { $0.hz >= lowest && $0.hz <= highest ? $0 : nil }
    }
    var peak = low
    let wide = (Int(tryLowestHz / binHz), Int(tryHighestHz / binHz))
    for (start, end) in [wide, (low, high)] { // a louder hum out of reach does not hide a saved one within it
        peak = loudest(start, end)
        if saved(Double(peak) * binHz) {
            return inRange(held(noise[...], first, rate, Double(peak) * binHz, whole), tryLowestHz, tryHighestHz)
        }
    }
    let from = Int(cleanFromHz / binHz)
    var others = Array(level[from..<top])
    let apart = Int(apartHz / binHz)
    let harmonics = Int(cleanUpToHz / (Double(peak) * binHz))
    for times in stride(from: 1, through: harmonics, by: 1) { // its own harmonics are part of the hum
        let at = times * peak - from
        let begin = min(max(at - apart, 0), others.count), end = min(max(at + apart, begin), others.count)
        for i in begin..<end { others[i] = 0 }
    }
    if level[peak] < (others.max() ?? 0) * pow(10, quickAboveDb / 20) { return nil }
    return inRange(held(noise[...], first, rate, Double(peak) * binHz, whole, quickAgree), reach.lowestHz, reach.highestHz)
}

/// The pitches that stand out even in the quieter moments, strongest first.
private func peaksBetween(_ noise: [Double], _ rate: Int, _ band: (low: Double, high: Double)) -> [Double] {
    let size = spectrumSec * rate
    guard noise.count >= size else { return [] }
    let window = hanning(size)
    let spectra = stride(from: 0, through: noise.count - size, by: rate).map { start in
        rfft(zip(noise[start..<start + size], window).map(*), 4 * size).map { $0.abs * $0.abs }
    }
    let binHz = Double(rate) / (4 * Double(size))
    let lowest = Int(band.low / binHz), around = Int(aroundHz / binHz)
    let highest = Int(band.high / binHz)
    let top = highest + around + 2
    let level = (0..<top).map { k in 10 * log10(percentile(spectra.map { $0[k] }, betweenPct) + 1e-30) }
    let strongest = level[lowest...highest].max() ?? 0
    var peaks: [Double] = []
    for k in (lowest...highest).sorted(by: { level[$0] > level[$1] }) {
        if level[k] < max(level[k - 1], level[k + 1]) { continue }
        let faint = level[k] < strongest - faintestDb
        if faint || level[k] - median(Array(level[(k - around)..<(k + around)])) < peakDb || peaks.count == mostPeaks {
            break
        }
        if peaks.allSatisfy({ abs(Double(k) * binHz - $0) > apartHz }) { peaks.append(Double(k) * binHz) }
    }
    return peaks
}

private func whole(_ part: ArraySlice<Double>, _ first: Int, _ rate: Int, _ hz: Double) -> Cx {
    reading(part, first, rate, hz).0
}

/// The mean of half-second readings, each weighed by how little else sounded.
private func whereQuiet(_ part: ArraySlice<Double>, _ first: Int, _ rate: Int, _ hz: Double) -> Cx {
    let size = Int(readingWindowSec * Double(rate))
    let (heard, others) = readings(part, first, rate, hz, size, size / 2)
    let weights = others.map { 1 / ($0 + 1e-12) }
    return zip(weights, heard).reduce(Cx.zero) { $0 + $1.0 * $1.1 } / weights.reduce(0, +)
}

/// The tone at `hz` if it was there, at one level and timing, through all of `noise`.
private func held(_ noise: ArraySlice<Double>, _ first: Int, _ rate: Int, _ pitch: Double, _ readPart: ReadPart,
                  _ agree: Double = agreeShare) -> Hum? {
    var hz = pitch
    let size = noise.count / parts
    func readAll() -> [Cx] {
        (0..<parts).map { i in
            let from = noise.startIndex + i * size
            return readPart(noise[from..<from + size], first + i * size, rate, hz)
        }
    }
    for _ in 0..<2 { // the second time at the pitch the first found
        let read = readAll()
        let turn = (1..<parts).reduce(Cx.zero) { $0 + read[$1] * read[$1 - 1].conj }
        hz += turn.arg * Double(rate) / (2 * Double.pi * Double(size))
    }
    let read = readAll()
    let typical = Cx(median(read.map(\.re)), median(read.map(\.im)))
    let agrees = read.map { ($0 - typical).abs < agree * typical.abs }
    if !(agrees[0] && agrees[parts - 1] && agrees.filter({ $0 }).count >= partsNeeded) { return nil }
    return Hum(hz, typical, variance(zip(read, agrees).filter { $0.1 }.map { $0.0 }))
}
