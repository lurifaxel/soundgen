// What can be played against before anything is measured, and up to which pitch. See `always_on/profile.py`.
// The phone step extends this: a measurement at the ears gives knobs above 160 Hz, which the Mac alone cannot guess.
import Foundation

public protocol Reach {
    var lowestHz: Double { get }
    var highestHz: Double { get }
    /// The anti-tone, as a factor on the command that would cancel `hz` at the MacBook microphone; nil to leave it.
    func knob(_ hz: Double) -> Cx?
}

/// Outside `ProfileReach` a hum is played only where a setting was kept for it, or the listener asks to try it.
/// Below, the speakers are too weak; above, the quiet spot is a few centimetres wide. See `always_on/profile.py`.
public let tryLowestHz = 50.0, tryHighestHz = 1000.0

/// The per-model guess (`solve/start_guess.py`), for 90 to 160 Hz.
public struct ProfileReach: Reach {
    public let lowestHz = 90.0, highestHz = 160.0
    private let points: [[Double]] // Hz, dB, degrees

    public init(model: String) {
        let all = (try? JSONDecoder().decode([String: [[Double]]].self, from: Data(macProfilesJSON.utf8))) ?? [:]
        points = (all[model] ?? all["general"] ?? []).sorted { $0[0] < $1[0] }
    }

    public func knob(_ hz: Double) -> Cx? {
        guard hz >= lowestHz, hz <= highestHz, !points.isEmpty else { return nil }
        let at = log(hz)
        func value(_ column: Int) -> Double {
            if at <= log(points[0][0]) { return points[0][column] }
            for (a, b) in zip(points, points.dropFirst()) where at <= log(b[0]) {
                return a[column] + (b[column] - a[column]) * (at - log(a[0])) / (log(b[0]) - log(a[0]))
            }
            return points[points.count - 1][column]
        }
        return Cx.polar(pow(10, value(1) / 20), value(2) * Double.pi / 180)
    }
}
