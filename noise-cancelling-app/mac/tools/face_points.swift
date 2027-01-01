// What Apple's Vision sees in each picture of a folder: the face box the app follows, and the face points.
// And what the app's own head tracking makes of them (`FaceMesh.swift`, `HeadPose.swift`). On a Mac, from `mac/`:
// `cp tools/face_points.swift /tmp/main.swift && swiftc -O /tmp/main.swift Sources/Quiet/{FaceMesh,HeadPose}.swift
// -o face_points && ./face_points <folder of .png> app/FaceMesh.mlpackage > vision.jsonl`
// Read by `noise_cancelling/see/compare_trackers.py`. Points are in pixels from the top left.
import CoreImage
import Foundation
import ImageIO
import Vision

let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let names = try FileManager.default.contentsOfDirectory(atPath: folder.path).filter { $0.hasSuffix(".png") }.sorted()
guard let mesh = FaceMesh(package: URL(fileURLWithPath: CommandLine.arguments[2])) else { fatalError("no face model") }
for name in names {
    if name.hasPrefix("learn") || name.hasSuffix("-0000.png") { mesh.lose() } // not a picture after the one before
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
    let box = boxes.results?.max { $0.boundingBox.width < $1.boundingBox.width }?.boundingBox
    if let points = mesh.find(CIImage(cgImage: image), box: box) {
        let used = facePoints.map { points[$0.index] }
        seen["mesh"] = used.map { [$0.x, $0.y] }
        // the drawn camera's focal length (`see/camera.py`), not the app's guess for a MacBook's
        if let head = headPlace(used, width: Double(image.width), height: Double(image.height),
                                focalPx: 1000.0 / 1280 * Double(image.width)) { seen["head"] = head }
    }
    print(String(data: try JSONSerialization.data(withJSONObject: seen), encoding: .utf8)!)
}
