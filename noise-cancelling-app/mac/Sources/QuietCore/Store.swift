// Settings kept per pitch, place and Mac, for the next start. See `always_on/saved.py`.
import Foundation

private let savedHz = 1.0
/// A kept setting that plays more than this times what would cancel at the Mac is not used again by itself: the
/// balance is so fine that on the real Mac one of 4.6 times made the hum louder. See `always_on/saved.py`.
private let mostTimes = 2.5

public final class Store {
    private struct One: Codable {
        var hz: Double
        var place, model: String
        var speakers: [[Double]]
        var split: [[Double]]?
        var size: Double?
    }

    private let url: URL
    private let place, model: String

    public init(url: URL, place: String, model: String) { (self.url, self.place, self.model) = (url, place, model) }

    private func all() -> [One] {
        (try? Data(contentsOf: url)).flatMap { try? JSONDecoder().decode([One].self, from: $0) } ?? []
    }

    private func mine(_ one: One, _ hz: Double) -> Bool {
        one.place == place && one.model == model && abs(one.hz - hz) <= savedHz
    }

    public func get(_ hz: Double) -> Pair? {
        guard let found = all().first(where: { mine($0, hz) }) else { return nil }
        let speakers = pair(found.speakers), shares = found.split.map { pair($0) } ?? (Cx(0.5), Cx(0.5))
        return (shares.0 * speakers.0 + shares.1 * speakers.1).abs <= mostTimes ? speakers : nil
    }

    /// Each speaker's share of what the microphone hears of both, and how much that is per unit of command.
    public func speakers(at hz: Double) -> (split: Pair, size: Double)? {
        guard let found = all().first(where: { mine($0, hz) }), let split = found.split, let size = found.size
        else { return nil }
        return (pair(split), size)
    }

    /// No speakers forgets the pitch.
    public func put(_ hz: Double, _ speakers: Pair?, split: Pair, size: Double) {
        var kept = all().filter { !mine($0, hz) }
        if let speakers {
            kept.insert(One(hz: hz, place: place, model: model, speakers: listed(speakers), split: listed(split),
                            size: size), at: 0)
        }
        try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? (try? JSONEncoder().encode(kept))?.write(to: url, options: .atomic)
    }

    private func listed(_ pair: Pair) -> [[Double]] { [[pair.0.re, pair.0.im], [pair.1.re, pair.1.im]] }
    private func pair(_ listed: [[Double]]) -> Pair {
        (Cx(listed[0][0], listed[0][1]), Cx(listed[1][0], listed[1][1]))
    }
}
