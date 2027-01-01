// What Apple's Vision sees in each picture of a folder: the face box the app follows, and the face points.
// `swiftc -O face_points.swift -o face_points && ./face_points <folder of .png> > vision.jsonl`, on a Mac.
// Read by `noise_cancelling/see/compare_trackers.py`. Points are in pixels from the top left.
import Foundation
import ImageIO
import Vision

let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let names = try FileManager.default.contentsOfDirectory(atPath: folder.path).filter { $0.hasSuffix(".png") }.sorted()
for name in names {
    guard let source = CGImageSourceCreateWithURL(folder.appendingPathComponent(name) as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fatalError("cannot read \(name)") }
    let handler = VNImageRequestHandler(cgImage: image)
    let (boxes, landmarks) = (VNDetectFaceRectanglesRequest(), VNDetectFaceLandmarksRequest())
    landmarks.constellation = .constellation76Points
    try handler.perform([boxes, landmarks])
    var seen: [String: Any] = ["name": name]
    if let box = boxes.results?.max(by: { $0.boundingBox.width < $1.boundingBox.width })?.boundingBox {
        seen["box"] = [box.minX, box.minY, box.width, box.height] // as `Chair.swift` gets it: 0 to 1, from the bottom
    }
    if let face = landmarks.results?.max(by: { $0.boundingBox.width < $1.boundingBox.width })?.landmarks {
        // The parts that stay put when someone talks.
        let parts = [face.leftEye, face.rightEye, face.leftEyebrow, face.rightEyebrow, face.nose, face.noseCrest,
                     face.faceContour, face.leftPupil, face.rightPupil]
        let size = CGSize(width: image.width, height: image.height)
        if parts.allSatisfy({ $0 != nil }) {
            seen["points"] = parts.flatMap { $0!.pointsInImage(imageSize: size) }
                .map { [$0.x, CGFloat(image.height) - $0.y] }
        }
    }
    print(String(data: try JSONSerialization.data(withJSONObject: seen), encoding: .utf8)!)
}
