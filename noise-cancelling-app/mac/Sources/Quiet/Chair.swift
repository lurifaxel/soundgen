// Is anyone at the desk, and has their head moved, as far as the camera can tell? See `always_on/chair.py`. No picture is kept or sent.
//
// The chair counts as empty only once a face has been seen: a camera that never finds one (dark room, lid angle),
// has stopped or was never there leaves the sound on. `AlwaysOn` waits 10 s without a face before it is quiet.
import AVFoundation
import Vision

private let everySec = 0.2, staleSec = 2.0
// Rough, for how far a head has moved: a face is about this wide and high, and a MacBook camera this long in the lens.
private let faceWideM = 0.15, faceHighM = 0.2, focalInWidths = 0.87

final class Chair: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    private let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "chair", qos: .utility)
    private let lock = NSLock()
    private var looked = -Double.infinity
    private var here = false, seen = false
    private var box: CGRect?, marked: CGRect?, first: CGRect? // the face now, where the settings were made, at first

    /// False where there is no camera that can be used.
    func start() -> Bool {
        guard let camera = AVCaptureDevice.default(for: .video), let input = try? AVCaptureDeviceInput(device: camera),
              session.canAddInput(input) else { return false }
        let output = AVCaptureVideoDataOutput()
        output.alwaysDiscardsLateVideoFrames = true
        output.setSampleBufferDelegate(self, queue: queue)
        guard session.canAddOutput(output) else { return false }
        session.sessionPreset = .vga640x480 // a face at a desk is large
        session.addInput(input)
        session.addOutput(output)
        session.startRunning()
        return true
    }

    func stop() { session.stopRunning() }

    /// False only when a face was seen before and the camera, still running, sees none now.
    var face: Bool {
        lock.lock()
        defer { lock.unlock() }
        if ProcessInfo.processInfo.systemUptime - looked > staleSec { return true }
        return here || !seen
    }

    /// The head is now where a setting is being made.
    func mark() {
        lock.lock()
        defer { lock.unlock() }
        marked = box
    }

    /// How far the head is from there, in metres as far as one camera can tell. 0 where it cannot.
    var awayM: Double {
        lock.lock()
        defer { lock.unlock() }
        return moved(from: marked)?.reduce(0) { $0 + $1 * $1 }.squareRoot() ?? 0
    }

    /// Where the head is now: sideways, towards the screen and up from where it was first seen. Nil where unseen.
    var head: [Double]? {
        lock.lock()
        defer { lock.unlock() }
        if ProcessInfo.processInfo.systemUptime - looked > staleSec { return nil }
        return moved(from: first)
    }

    private func moved(from then: CGRect?) -> [Double]? {
        guard here, let now = box, let then, now.width > 0, then.width > 0 else { return nil }
        let side = Double((now.midX - then.midX) / then.width) * faceWideM
        let up = Double((now.midY - then.midY) / then.height) * faceHighM
        let farther = focalInWidths * faceWideM / Double(then.width) * (Double(then.width / now.width) - 1)
        return [side, -farther, up]
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput buffer: CMSampleBuffer, from connection: AVCaptureConnection) {
        let now = ProcessInfo.processInfo.systemUptime
        if now - looked < everySec { return }
        guard let picture = CMSampleBufferGetImageBuffer(buffer) else { return }
        let request = VNDetectFaceRectanglesRequest()
        guard (try? VNImageRequestHandler(cvPixelBuffer: picture).perform([request])) != nil else { return }
        lock.lock()
        defer { lock.unlock() }
        (looked, here) = (now, !(request.results ?? []).isEmpty)
        box = request.results?.max { $0.boundingBox.width < $1.boundingBox.width }?.boundingBox
        marked = marked ?? box
        first = first ?? box
        seen = seen || here
    }
}
