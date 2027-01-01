// Quiet at your ears as your head moves, for hums too high to stay quiet at one spot. Start at `Live.measureEars`.
//
// The phone is held at each ear while the head goes to a few places, as the camera sees it. At each place each
// speaker's way to the ear is measured as `Beside.swift` does. Later each speaker plays what leaves the least at
// both ears as measured nearest to where the head is now. See `live_ears_spots.py` and `solve/ear_positions.py`.
import Foundation

public let followAboveHz = 200.0 // below it one measurement holds while the head moves a hand's breadth
private let nearPlaces = 4, quietEar = 0.3, caution = 0.03
private let movedEnoughM = 0.01, unseenSec = 3.0, lostAwayM = 1.0
private let outM = 0.04, stillM = 0.01, stillSec = 0.5, giveUpSec = 12.0, lookSec = 0.1, fewestPlaces = 3
private let firstWaitSec = 6.0, spotSettleSec = 0.4, spotWindowSec = 0.6

struct EarPlace {
    var at: [Double] // where the camera saw the head
    var noise: [Double] // for each hum, how loud at this ear against at the Mac
    var paths: [Pair] // each speaker to this ear, per unit of that hum at the Mac
}

public struct Ears {
    public let hz: [Double]
    var sides: [[EarPlace]] // left, right
    var both: [Cx] // both speakers to the Mac's microphone

    /// What each speaker plays, as a share of what would cancel at the Mac, with the head at `head`.
    func pair(_ i: Int, _ head: [Double]) -> Pair {
        let heard = sides.map { blend($0, i, head) }
        let loudest = heard.map(\.noise.abs).max() ?? 0
        let weighed = heard.map { one -> (Cx, Cx, Cx) in
            let weight = 1 / max(one.noise.abs, quietEar * loudest, 1e-30)
            return (one.paths.0 * weight, one.paths.1 * weight, one.noise * weight)
        }
        var aa = 0.0, bb = 0.0, ab = Cx.zero, u = Cx.zero, v = Cx.zero
        for (a, b, noise) in weighed {
            aa += a.abs * a.abs
            bb += b.abs * b.abs
            ab += a.conj * b
            u -= a.conj * noise
            v -= b.conj * noise
        }
        let spare = caution * (aa + bb) / 2
        (aa, bb) = (aa + spare, bb + spare)
        let det = max(aa * bb - ab.abs * ab.abs, 1e-30)
        let commands = ((bb * u - ab * v) / det, (aa * v - ab.conj * u) / det)
        return (-commands.0 * both[i], -commands.1 * both[i])
    }

    /// How far the head is from the nearest place measured.
    func away(_ head: [Double]) -> Double {
        sides.joined().map { distance($0.at, head) }.min() ?? 0
    }
}

private func distance(_ a: [Double], _ b: [Double]) -> Double {
    zip(a, b).reduce(0) { $0 + ($1.0 - $1.1) * ($1.0 - $1.1) }.squareRoot()
}

/// The places nearest to `head`, the closer the more. Each is first turned to where its paths lie closest to the
/// nearest one's: a common turn does not change the aim from one place, and would spoil a blend.
private func blend(_ places: [EarPlace], _ i: Int, _ head: [Double]) -> (noise: Cx, paths: Pair) {
    let near = places.sorted { distance($0.at, head) < distance($1.at, head) }.prefix(nearPlaces)
    let weights = near.map { 1 / (pow(distance($0.at, head), 2) + 1e-4) }
    let total = weights.reduce(0, +)
    var noise = Cx.zero, paths = (Cx.zero, Cx.zero)
    for (place, weight) in zip(near, weights) {
        let first = near[near.startIndex].paths[i], mine = place.paths[i]
        let along = mine.0.conj * first.0 + mine.1.conj * first.1
        let turn = (weight / total) * (along.isZero ? Cx(1) : along / along.abs)
        noise += turn * Cx(place.noise[i])
        paths = (paths.0 + turn * mine.0, paths.1 + turn * mine.1)
    }
    return (noise, paths)
}

/// The measured ears and where the head is now.
struct Following {
    var ears: Ears?
    private var head: [Double]?, used: [Double]?, unseen = 0.0
    private var dropped: [Double] = []

    init(ears: Ears? = nil) { self.ears = ears }

    mutating func see(_ now: [Double]?, _ seconds: Double) {
        head = now
        unseen = now == nil ? unseen + seconds : 0
        guard let now else { return }
        // Following every wobble of the camera would never leave the hum alone to be listened to.
        if used == nil || distance(used!, now) > movedEnoughM { used = now }
    }

    private func index(_ hz: Double) -> Int? {
        if near(hz, dropped) { return nil }
        return ears?.hz.firstIndex { abs($0 - hz) <= sameHz }
    }

    func pair(_ hz: Double) -> Pair? {
        guard let i = index(hz), let used else { return nil }
        return ears?.pair(i, used)
    }

    /// For a followed hum, how far the head is from the measured places; far once the camera has lost it.
    func away(_ hz: Double) -> Double? {
        guard index(hz) != nil else { return nil }
        if unseen >= unseenSec { return lostAwayM }
        return head.map { ears!.away($0) } ?? nil
    }

    func follows(_ hz: Double) -> Bool { index(hz) != nil }

    mutating func drop(_ hz: Double) { if follows(hz) { dropped.append(hz) } }

    mutating func take(up hz: Double) { dropped.removeAll { abs($0 - hz) <= sameHz } }
}

/// What the measurement needs of the rest of the app.
public struct Listener {
    public var head: () -> [Double]? // as in `Context`
    public var tell: (String) -> Void // what to do now, to show on the screen
    public var stop: () -> Bool // switched off, or the sound has gone elsewhere
    public init(head: @escaping () -> [Double]?, tell: @escaping (String) -> Void, stop: @escaping () -> Bool) {
        (self.head, self.tell, self.stop) = (head, tell, stop)
    }
}

// Where the head goes: along which axis (0 sideways, 1 towards the screen), and how to say it.
private let places: [(axis: Int?, words: String)] = [
    (nil, "Sit as you usually do"), (0, "Move your head a little to one side"), (0, "Now as far to the other side"),
    (1, "Move your head a little closer to the screen"), (1, "Now lean back a little behind where you began"),
]

/// Wait until the head is still where it was asked to go: far enough along `axis`, and on the other side of `usual`
/// than `before`. Nil if it does not get there.
private func held(_ rig: Rig, _ listener: Listener, _ axis: Int?, _ usual: [Double]?, _ before: Double) -> [Double]? {
    var waited = 0.0, still = 0.0
    var at: [Double]?
    while waited < giveUpSec && !listener.stop() {
        rig.sleep(lookSec)
        waited += lookSec
        guard let seen = listener.head() else {
            at = nil
            continue
        }
        if let axis, let usual {
            let moved = seen[axis] - usual[axis]
            if abs(moved) < outM || moved * before > 0 {
                at = nil
                continue
            }
        }
        if let from = at, distance(from, seen) <= stillM {
            still += lookSec
            if still >= stillSec { return seen }
        } else {
            (at, still) = (seen, 0)
        }
    }
    return nil
}

/// The places measured at one ear. Fewer than `fewestPlaces` are no use.
private func around(_ turns: Turns, _ listener: Listener, _ name: String) -> (places: [EarPlace], both: [Cx])? {
    listener.tell("Hold the phone at your \(name) ear and keep it there, moving with your head.")
    turns.rig.sleep(firstWaitSec)
    var found: [EarPlace] = [], both: [Cx] = []
    var usual: [Double]?, before = 0.0
    for (number, place) in places.enumerated() {
        let step = "\(name.capitalized) ear, \(number + 1) of \(places.count): "
        listener.tell(step + place.words + ", and hold.")
        guard let at = held(turns.rig, listener, place.axis, usual, before) else {
            if usual == nil || listener.stop() { return nil }
            before = 0
            continue
        }
        if usual == nil { usual = at }
        before = place.axis.map { places[number - 1].axis == $0 ? 0 : at[$0] - usual![$0] } ?? 0
        listener.tell(step + "hold still.")
        guard let heard = ways(turns, rounds: 1), let after = listener.head(), distance(at, after) <= 2 * stillM
        else { continue }
        // `ways` gives the paths against the hum at the Mac; the aim wants them in the same terms as the hum at this ear.
        found.append(EarPlace(at: at, noise: heard.map(\.noise),
                              paths: heard.map { ($0.phone.0 * $0.noise, $0.phone.1 * $0.noise) }))
        both = heard.map { $0.mac.0 + $0.mac.1 }
    }
    return found.count >= fewestPlaces ? (found, both) : nil
}

extension Live {
    /// The hums that following the ears would help with.
    public var humsToFollow: [Double] { humsToMeasure.filter { $0 > followAboveHz } }

    /// Stop, measure both ears at a few places of the head, and follow them from then on. False if it did not work.
    public func measureEars(_ phone: PhoneEar, _ listener: Listener) -> Bool {
        let hz = humsToFollow
        if hz.isEmpty { return false }
        hush()
        rig.sleep(1)
        rig.watch()
        let play = { (tones: [Playing]) in self.playEach(listener.stop() ? [] : tones) }
        let turns = Turns(play: play, rig: rig, phone: phone, hz: hz, settle: spotSettleSec, length: spotWindowSec)
        let left = around(turns, listener, "left")
        let right = left == nil ? nil : around(turns, listener, "right")
        hush()
        restart(rig.audio.heardSamples)
        var ears: Ears?
        if let left, let right, rig.spoiled().isEmpty {
            ears = Ears(hz: hz, sides: [left.places, right.places], both: left.both)
        }
        log("ears", ["hz": hz, "places": [left?.places.count ?? 0, right?.places.count ?? 0], "kept": ears != nil])
        guard let ears else { return false }
        follow(ears)
        return true
    }

    /// Whether the camera aims the hum at `hz`.
    public func follows(_ hz: Double) -> Bool { app.ears.follows(hz) }

    /// Nil stops following.
    public func follow(_ ears: Ears?) {
        app.ears = Following(ears: ears)
        for tone in app.tones { tone.own = nil } // recalled anew
        for hz in ears?.hz ?? [] {
            tested.removeAll { abs($0.hz - hz) <= sameHz }
            app.asked.append(hz)
            app.confirmed.append(hz)
        }
    }
}
