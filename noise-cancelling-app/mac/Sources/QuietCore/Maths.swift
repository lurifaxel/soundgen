// The little of numpy that the hum logic uses: complex numbers, a real FFT of any length, medians.
import Foundation

public struct Cx: Equatable, Sendable {
    public var re, im: Double
    public init(_ re: Double, _ im: Double = 0) { (self.re, self.im) = (re, im) }
    public static let zero = Cx(0)
    /// `size * e^(i angle)`
    public static func polar(_ size: Double, _ angle: Double) -> Cx { Cx(size * cos(angle), size * sin(angle)) }
    public var abs: Double { hypot(re, im) }
    public var arg: Double { atan2(im, re) }
    public var conj: Cx { Cx(re, -im) }
    public var isZero: Bool { re == 0 && im == 0 }

    public static func + (a: Cx, b: Cx) -> Cx { Cx(a.re + b.re, a.im + b.im) }
    public static func - (a: Cx, b: Cx) -> Cx { Cx(a.re - b.re, a.im - b.im) }
    public static prefix func - (a: Cx) -> Cx { Cx(-a.re, -a.im) }
    public static func * (a: Cx, b: Cx) -> Cx { Cx(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re) }
    public static func * (a: Double, b: Cx) -> Cx { Cx(a * b.re, a * b.im) }
    public static func * (b: Cx, a: Double) -> Cx { Cx(a * b.re, a * b.im) }
    public static func / (a: Cx, b: Double) -> Cx { Cx(a.re / b, a.im / b) }
    public static func / (a: Cx, b: Cx) -> Cx {
        if Swift.abs(b.re) >= Swift.abs(b.im) {
            let r = b.im / b.re, d = b.re + b.im * r
            return Cx((a.re + a.im * r) / d, (a.im - a.re * r) / d)
        }
        let r = b.re / b.im, d = b.im + b.re * r
        return Cx((a.re * r + a.im) / d, (a.im * r - a.re) / d)
    }
    public static func += (a: inout Cx, b: Cx) { a = a + b }
    public static func -= (a: inout Cx, b: Cx) { a = a - b }
    public static func *= (a: inout Cx, b: Cx) { a = a * b }
    public static func *= (a: inout Cx, b: Double) { a = a * b }
}

func hanning(_ count: Int) -> [Double] {
    count == 1 ? [1] : (0..<count).map { 0.5 - 0.5 * cos(2 * Double.pi * Double($0) / Double(count - 1)) }
}

func median(_ values: [Double]) -> Double {
    let sorted = values.sorted()
    let n = sorted.count
    return n == 0 ? .nan : n % 2 == 1 ? sorted[n / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2
}

/// As `np.percentile`: between the two nearest ranks.
func percentile(_ values: [Double], _ share: Double) -> Double {
    let sorted = values.sorted()
    let at = share / 100 * Double(sorted.count - 1)
    let low = Int(at)
    let high = min(low + 1, sorted.count - 1)
    return sorted[low] + (sorted[high] - sorted[low]) * (at - Double(low))
}

func variance(_ values: [Cx]) -> Double {
    let mean = values.reduce(.zero, +) / Double(values.count)
    return values.reduce(0) { $0 + ($1 - mean).abs * ($1 - mean).abs } / Double(values.count)
}

func std(_ values: [Double]) -> Double {
    let mean = values.reduce(0, +) / Double(values.count)
    return (values.reduce(0) { $0 + ($1 - mean) * ($1 - mean) } / Double(values.count)).squareRoot()
}

/// In place, `count` a power of two.
private func radix2(_ data: inout [Cx], _ twiddles: [Cx]) {
    let n = data.count
    var j = 0
    for i in 1..<max(n, 1) {
        var bit = n >> 1
        while j & bit != 0 {
            j ^= bit
            bit >>= 1
        }
        j |= bit
        if i < j { data.swapAt(i, j) }
    }
    data.withUnsafeMutableBufferPointer { d in
        var length = 2
        while length <= n {
            let half = length / 2, stride = n / length
            for start in Swift.stride(from: 0, to: n, by: length) {
                for k in 0..<half {
                    let odd = d[start + k + half] * twiddles[k * stride]
                    d[start + k + half] = d[start + k] - odd
                    d[start + k] += odd
                }
            }
            length *= 2
        }
    }
}

private func twiddles(_ n: Int) -> [Cx] { (0..<max(n / 2, 1)).map { Cx.polar(1, -2 * Double.pi * Double($0) / Double(n)) } }

/// The first `size / 2 + 1` bins of the transform of `signal`, padded with zeros to `size` (any length).
func rfft(_ signal: [Double], _ size: Int) -> [Cx] {
    let n = size
    if n & (n - 1) == 0 {
        var data = [Cx](repeating: .zero, count: n)
        for i in 0..<min(signal.count, n) { data[i] = Cx(signal[i]) }
        radix2(&data, twiddles(n))
        return Array(data[0...(n / 2)])
    }
    // Bluestein: any length as a convolution of a power-of-two length.
    var m = 1
    while m < 2 * n - 1 { m *= 2 }
    let chirp = (0..<n).map { Cx.polar(1, -Double.pi * Double(($0 * $0) % (2 * n)) / Double(n)) }
    var a = [Cx](repeating: .zero, count: m), b = a
    for i in 0..<min(signal.count, n) { a[i] = signal[i] * chirp[i] }
    b[0] = chirp[0].conj
    for i in 1..<max(n, 1) {
        b[i] = chirp[i].conj
        b[m - i] = chirp[i].conj
    }
    let w = twiddles(m)
    radix2(&a, w)
    radix2(&b, w)
    for i in 0..<m { a[i] = (a[i] * b[i]).conj }
    radix2(&a, w)
    return (0...(n / 2)).map { chirp[$0] * (a[$0].conj / Double(m)) }
}
