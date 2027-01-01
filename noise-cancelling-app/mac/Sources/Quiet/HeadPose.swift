// Where the middle between the ears is, from where a few points of a face were seen. Start at `headPlace`.
// The same fit as `noise_cancelling/see/pose.py`: turn and move a face model until it lies over the points.
// Nothing here needs the rest of the app, so `tools/face_points.swift` checks it too.
import Foundation

/// The points that stay put when someone talks, by their number in the face mesh, with their place on a typical face
/// (cm: x to the person's left, y up, z out of the face). From `see/face.py`, after MediaPipe's canonical face.
let facePoints: [(index: Int, at: [Double])] = [
    (33, [-4.446, 2.664, 3.173]), (133, [-1.856, 2.585, 3.758]), (362, [1.856, 2.585, 3.758]),
    (263, [4.446, 2.664, 3.173]), (168, [0.0, 3.271, 5.236]), (6, [0.0, 2.473, 5.789]), (197, [0.0, 1.728, 6.317]),
    (1, [0.0, -1.127, 7.476]), (2, [0.0, -2.089, 6.058]), (98, [-1.406, -1.714, 5.241]),
    (327, [1.406, -1.714, 5.241]), (10, [0.0, 8.262, 4.482]), (151, [0.0, 6.545, 5.027]),
    (234, [-7.664, 0.673, -2.436]), (454, [7.664, 0.673, -2.436]), (127, [-7.743, 2.365, -2.005]),
    (356, [7.743, 2.365, -2.005]),
]
private let betweenEarsCm = [0.0, 0.5, -5.2]
private let outlierPx = 3.0, mostMisfitPx = 8.0

/// `seen` holds `facePoints` as they were in the picture (pixels from its top left), `focalPx` the camera's focal
/// length in pixels. The answer is in metres from the camera: right in the picture, down in it, and away. Nil if the
/// points do not lie like a face.
func headPlace(_ seen: [(x: Double, y: Double)], width: Double, height: Double, focalPx: Double) -> [Double]? {
    let model = facePoints.map { $0.at.map { $0 / 100 } }
    func eyes(_ a: (Double, Double), _ b: (Double, Double)) -> Double { hypot(a.0 - b.0, a.1 - b.1) }
    let apartPx = eyes(((seen[0].x + seen[1].x) / 2, (seen[0].y + seen[1].y) / 2),
                       ((seen[2].x + seen[3].x) / 2, (seen[2].y + seen[3].y) / 2))
    let apartM = (model[2][0] + model[3][0] - model[0][0] - model[1][0]) / 2
    let depth = focalPx * apartM / max(apartPx, 1)
    var middle = (x: 0.0, y: 0.0)
    for one in seen { middle = (middle.x + one.x / Double(seen.count), middle.y + one.y / Double(seen.count)) }
    // turn (rotation vector) and place; a face looking into the camera is turned half round its x axis
    let across: Double = (middle.x - width / 2) * depth / focalPx
    let down: Double = (middle.y - height / 2) * depth / focalPx
    var pose: [Double] = [Double.pi, 0, 0, across, down, depth]
    func misses(_ pose: [Double]) -> [Double] {
        let turn = rotation(Array(pose[0..<3]))
        var out: [Double] = []
        for (point, pixel) in zip(model, seen) {
            var at = [pose[3], pose[4], pose[5]]
            for row in 0..<3 {
                for k in 0..<3 { at[row] += turn[row][k] * point[k] }
            }
            let x: Double = at[0] / at[2] * focalPx + width / 2
            let y: Double = at[1] / at[2] * focalPx + height / 2
            out.append(x - pixel.x)
            out.append(y - pixel.y)
        }
        return out
    }
    func cost(_ misses: [Double]) -> Double {
        var total = 0.0
        for one in misses {
            let share: Double = one / outlierPx
            total += 2 * outlierPx * outlierPx * ((1 + share * share).squareRoot() - 1)
        }
        return total
    }
    var damping = 1e-3
    var now = misses(pose)
    for _ in 0..<60 { // Levenberg and Marquardt, points far off counting less
        let slopes = (0..<6).map { k -> [Double] in
            var nudged = pose
            nudged[k] += 1e-6
            return zip(misses(nudged), now).map { ($0 - $1) / 1e-6 }
        }
        let weights = now.map { 1 / (1 + pow($0 / outlierPx, 2)).squareRoot() }
        var normal = [[Double]](repeating: [Double](repeating: 0, count: 6), count: 6)
        var downhill = [Double](repeating: 0, count: 6)
        for a in 0..<6 {
            for i in now.indices {
                let weighted: Double = weights[i] * slopes[a][i]
                downhill[a] -= weighted * now[i]
                for b in 0..<6 { normal[a][b] += weighted * slopes[b][i] }
            }
        }
        for k in 0..<6 { normal[k][k] *= 1 + damping }
        guard let step = solve(normal, downhill) else { break }
        let next = zip(pose, step).map(+)
        let there = misses(next)
        if cost(there) < cost(now) {
            let gained = cost(now) - cost(there)
            (pose, now, damping) = (next, there, damping / 10)
            if gained < 1e-6 { break }
        } else {
            damping *= 10
            if damping > 1e8 { break }
        }
    }
    let apart = stride(from: 0, to: now.count, by: 2).map { hypot(now[$0], now[$0 + 1]) }.sorted()
    if apart[apart.count / 2] > mostMisfitPx { return nil }
    let turn = rotation(Array(pose[0..<3]))
    var ears = [pose[3], pose[4], pose[5]]
    for row in 0..<3 {
        for k in 0..<3 { ears[row] += turn[row][k] * betweenEarsCm[k] / 100 }
    }
    return ears
}

private func rotation(_ vector: [Double]) -> [[Double]] {
    let angle = vector.reduce(0) { $0 + $1 * $1 }.squareRoot()
    if angle < 1e-12 { return [[1, 0, 0], [0, 1, 0], [0, 0, 1]] }
    let (x, y, z) = (vector[0] / angle, vector[1] / angle, vector[2] / angle)
    let (c, s, t) = (cos(angle), sin(angle), 1 - cos(angle))
    return [[c + x * x * t, x * y * t - z * s, x * z * t + y * s],
            [y * x * t + z * s, c + y * y * t, y * z * t - x * s],
            [z * x * t - y * s, z * y * t + x * s, c + z * z * t]]
}

/// Gaussian elimination with the largest pivot first.
private func solve(_ matrix: [[Double]], _ right: [Double]) -> [Double]? {
    var a = matrix.indices.map { matrix[$0] + [right[$0]] }
    for column in a.indices {
        let pivot = (column..<a.count).max { abs(a[$0][column]) < abs(a[$1][column]) }!
        if abs(a[pivot][column]) < 1e-30 { return nil }
        a.swapAt(column, pivot)
        for row in a.indices where row != column {
            let times = a[row][column] / a[column][column]
            for k in column..<a[row].count { a[row][k] -= times * a[column][k] }
        }
    }
    return a.indices.map { a[$0][a.count] / a[$0][$0] }
}
