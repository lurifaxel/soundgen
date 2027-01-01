// The face's points in a camera picture, by MediaPipe's face landmark model run by Core ML. Start at `FaceMesh.find`.
//
// The model (Apache 2.0, The MediaPipe Authors; `tools/convert_face_model.py` changes only its file format) wants a
// square around the face, upright. The first square comes from Vision's face box, every later one from the points of
// the picture before, as MediaPipe does it. Nothing here needs the rest of the app.
import CoreImage
import CoreML
import Foundation

private let side = 256, meshPoints = 468, wider = 1.5

final class FaceMesh {
    /// The square the model looks at: its middle and size in pixels from the top left, and how it is tilted.
    struct Square { var x, y, size, tilt: Double }

    private let model: MLModel
    private let context = CIContext(options: [.workingColorSpace: NSNull()])
    private var square: Square?

    /// `package` is `FaceMesh.mlpackage`. Nil if Core ML will not take it.
    init?(package: URL) {
        guard let compiled = try? MLModel.compileModel(at: package), let model = try? MLModel(contentsOf: compiled) else {
            return nil
        }
        self.model = model
    }

    /// Whether the model runs at all, tried on a blank picture: for the self test.
    var runs: Bool {
        guard let blank = try? MLMultiArray(shape: [1, 3, NSNumber(value: side), NSNumber(value: side)], dataType: .float32),
              let given = try? MLDictionaryFeatureProvider(dictionary: ["picture": blank]),
              let made = try? model.prediction(from: given) else { return false }
        return made.featureValue(for: "points")?.multiArrayValue?.count ?? 0 >= 3 * meshPoints
    }

    /// The model as the built app carries it.
    static func bundled() -> FaceMesh? {
        Bundle.main.url(forResource: "FaceMesh", withExtension: "mlpackage").flatMap { FaceMesh(package: $0) }
    }

    /// Forget where the face was: the next picture starts from Vision's box again.
    func lose() { square = nil }

    /// The points, in pixels from the picture's top left. `box` is Vision's, 0 to 1 from the bottom left, and is used
    /// where there is nothing from the picture before. Nil if the model sees no face there.
    func find(_ picture: CIImage, box: CGRect?) -> [(x: Double, y: Double)]? {
        let (width, height) = (Double(picture.extent.width), Double(picture.extent.height))
        guard let looked = square ?? box.map({ box in
            Square(x: Double(box.midX) * width, y: (1 - Double(box.midY)) * height,
                   size: max(Double(box.width) * width, Double(box.height) * height) * wider, tilt: 0)
        }) else { return nil }
        guard let points = run(picture, looked) else {
            square = nil
            return nil
        }
        square = around(points)
        return points
    }

    private func run(_ picture: CIImage, _ square: Square) -> [(x: Double, y: Double)]? {
        let height = Double(picture.extent.height), scale = Double(side) / square.size
        // Core Image counts from the bottom: there the same tilt turns the other way.
        let placed = picture
            .transformed(by: CGAffineTransform(translationX: -square.x, y: -(height - square.y)))
            .transformed(by: CGAffineTransform(rotationAngle: square.tilt))
            .transformed(by: CGAffineTransform(scaleX: scale, y: scale))
            .transformed(by: CGAffineTransform(translationX: Double(side) / 2, y: Double(side) / 2))
        var bytes = [UInt8](repeating: 0, count: side * side * 4)
        context.render(placed, toBitmap: &bytes, rowBytes: side * 4, bounds: CGRect(x: 0, y: 0, width: side, height: side),
                       format: .RGBA8, colorSpace: nil)
        guard let input = try? MLMultiArray(shape: [1, 3, NSNumber(value: side), NSNumber(value: side)],
                                            dataType: .float32) else { return nil }
        let values = input.dataPointer.assumingMemoryBound(to: Float32.self)
        for colour in 0..<3 {
            for pixel in 0..<side * side { values[colour * side * side + pixel] = Float32(bytes[pixel * 4 + colour]) / 255 }
        }
        guard let given = try? MLDictionaryFeatureProvider(dictionary: ["picture": input]),
              let made = try? model.prediction(from: given),
              let points = made.featureValue(for: "points")?.multiArrayValue,
              let score = made.featureValue(for: "score")?.multiArrayValue, score[0].doubleValue > 0 else { return nil }
        let (c, s) = (cos(square.tilt), sin(square.tilt))
        return (0..<meshPoints).map { i in
            let x = (points[3 * i].doubleValue - Double(side) / 2) / scale
            let y = (points[3 * i + 1].doubleValue - Double(side) / 2) / scale
            return (square.x + c * x - s * y, square.y + s * x + c * y)
        }
    }

    /// Where to look in the next picture: around these points, upright by the outer corners of the eyes.
    private func around(_ points: [(x: Double, y: Double)]) -> Square {
        let (right, left) = (points[33], points[263])
        let tilt = atan2(left.y - right.y, left.x - right.x)
        let (c, s) = (cos(tilt), sin(tilt))
        let along = points.map { c * $0.x + s * $0.y }, across = points.map { -s * $0.x + c * $0.y }
        let (low, high, top, bottom) = (along.min()!, along.max()!, across.min()!, across.max()!)
        let (u, v) = ((low + high) / 2, (top + bottom) / 2)
        return Square(x: c * u - s * v, y: s * u + c * v, size: max(high - low, bottom - top) * wider, tilt: tilt)
    }
}
