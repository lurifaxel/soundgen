// The phone's sound as it arrives, ready for `measureBeside`. The blocks are those of `phone/web/app.js`.
import Foundation

private let keptBlocksSec = 8.0

public final class PhoneSound: PhoneEar {
    private let lock = NSLock()
    private var clock = "", rate = 0
    private var sound: [Double] = []
    private var first = 0 // the sample number of sound[0]
    private var offset = Double.infinity // seconds of this Mac's clock at the phone's sample 0
    private var arrived = -Double.infinity
    private let now: () -> Double

    public init(now: @escaping () -> Double = { ProcessInfo.processInfo.systemUptime }) { self.now = now }

    /// One block: the path it was sent to, with its clock, rate and first sample, and 32 bit floats.
    public func take(path: String, body: Data) {
        guard let query = URLComponents(string: path), query.path == "/api/stream" else { return }
        let value = Dictionary(uniqueKeysWithValues: (query.queryItems ?? []).map { ($0.name, $0.value ?? "") })
        guard let name = value["clock"], let hz = value["rate"].flatMap(Double.init),
              let start = value["start"].flatMap(Int.init), hz >= 1000, hz <= 48_000 else { return }
        let block = body.withUnsafeBytes { raw in
            (0..<raw.count / 4).map { Double(Float32(bitPattern: raw.loadUnaligned(fromByteOffset: 4 * $0, as: UInt32.self))) }
        }
        lock.lock()
        defer { lock.unlock() }
        if name != clock || Int(hz) != rate || start != first + sound.count { // a new clock or a gap: start over
            if name != clock || Int(hz) != rate { offset = .infinity }
            (clock, rate, sound, first) = (name, Int(hz), [], start)
        }
        sound += block
        arrived = now()
        // The quickest block says best when the samples were heard; a little is given up so that clocks may drift.
        offset = min(offset + 0.0001, arrived - Double(start + block.count) / hz)
        let spare = sound.count - Int(keptBlocksSec * hz)
        if spare > 0 {
            sound.removeFirst(spare)
            first += spare
        }
    }

    /// Whether sound has arrived in the last two seconds.
    public var live: Bool {
        lock.lock()
        defer { lock.unlock() }
        return now() - arrived < 2
    }

    public func window(ago: Double, seconds: Double) -> (sound: [Double], first: Int, rate: Int)? {
        lock.lock()
        defer { lock.unlock() }
        if rate == 0 { return nil }
        let end = Int((now() - ago - offset) * Double(rate)), count = Int(seconds * Double(rate))
        let from = end - count - first
        if from < 0 || from + count > sound.count { return nil }
        return (Array(sound[from..<from + count]), first + from, rate)
    }
}
