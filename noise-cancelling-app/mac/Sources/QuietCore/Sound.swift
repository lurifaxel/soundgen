// The sound core (`CAudio`) as the hum logic uses it, and the rig around it (`ear_rig.Rig`).
import CAudio
import Foundation

public let sampleRate = 48_000
let keptSec = 8.0 // of the microphone, the most taken in one step

/// The speakers and microphone of `CAudio`'s core. The device that drives it is opened elsewhere.
public final class Audio {
    public let core: OpaquePointer
    public let slots: Int

    public init(slots: Int) {
        core = aud_new(Int32(sampleRate), Int32(slots))
        self.slots = slots
    }

    deinit { aud_free(core) }

    public var heardSamples: Int { Int(aud_heard(core)) }
    public var slips: Int { Int(aud_slips(core)) }
    public var lateSec: Double { aud_late_sec(core) }
    public var unmeasured: Int { Int(aud_unmeasured(core)) }
    public var loopDelaySec: Double? { aud_loop_delay(core) < 0 ? nil : aud_loop_delay(core) }
    public func hush() { aud_hush(core) }

    /// The latest samples, and the number of the first one on the stream's clock.
    public func recent(_ seconds: Double) -> (sound: [Double], start: Int) {
        let wanted = Int(seconds * Double(sampleRate))
        let deadline = Date().addingTimeInterval(seconds + 5)
        while heardSamples < wanted && Date() < deadline { Thread.sleep(forTimeInterval: 0.05) }
        var samples = [Double](repeating: 0, count: max(wanted, 0))
        var copied: Int64 = 0
        let start = samples.withUnsafeMutableBufferPointer {
            aud_recent(core, $0.baseAddress, Int64(wanted), &copied)
        }
        samples.removeLast(samples.count - Int(copied))
        return (samples, Int(start))
    }

    /// Play `tones` (pitch, left, right), one per slot, gliding from what played before.
    public func play(_ tones: [Playing], glide: Double) {
        aud_begin(core)
        defer { aud_end(core) }
        aud_glide(core, glide)
        for i in 0..<slots {
            let tone = i < tones.count ? tones[i] : Playing(hz: 100, left: .zero, right: .zero)
            aud_align(core, Int32(i), tone.hz)
            aud_set_balance(core, Int32(i), tone.left.re, tone.left.im, tone.right.re, tone.right.im)
            aud_set(core, Int32(i), tone.hz, 1, 0)
        }
    }
}

public struct Playing {
    public var hz: Double
    public var left, right: Cx
    public init(hz: Double, left: Cx, right: Cx) { (self.hz, self.left, self.right) = (hz, left, right) }
}

/// The Mac's output volume, 0 to 100.
public protocol Volume {
    func get() -> Int?
    func set(_ percent: Int) -> Bool
}

public struct NoVolume: Volume {
    public init() {}
    public func get() -> Int? { nil }
    public func set(_ percent: Int) -> Bool { false }
}

/// Turn the Mac down to `limit` if it is louder. It is never turned up. False if it is louder and stays so.
@discardableResult
public func lowerVolume(_ volume: Volume, to limit: Int) -> Bool {
    guard let before = volume.get(), before > limit else { return true }
    return volume.set(limit)
}

let stalledWhy = "the Mac's sound stalled, which shifts the timing that everything was measured with"

open class Rig {
    public let audio: Audio
    let volume: Volume
    private var slipsBefore = 0
    private var watched: Int?
    private var checked = Date.distantPast
    public var volumeCheckSec = 1.0

    public init(_ audio: Audio, volume: Volume = NoVolume()) { (self.audio, self.volume) = (audio, volume) }

    /// Whatever `spoiled` reports is a change from now on. A volume turned up since is turned down again.
    open func watch() {
        if let watched { lowerVolume(volume, to: watched) }
        watched = volume.get()
        slipsBefore = audio.slips
    }

    /// Why what was measured since `watch` no longer holds, or "" if it still does.
    open func spoiled() -> String {
        if audio.slips > slipsBefore { return stalledWhy }
        if Date().timeIntervalSince(checked) < volumeCheckSec { return "" }
        checked = Date()
        guard let now = volume.get(), let watched, abs(now - watched) > 1 else { return "" }
        return "the Mac's volume changed from \(watched) to \(now)"
    }

    open func sleep(_ seconds: Double) { Thread.sleep(forTimeInterval: seconds) }
}
