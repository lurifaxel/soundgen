// Is anyone at the desk, as far as the camera can tell? See `always_on/chair.py`. No picture is kept or sent.
//
// The chair counts as empty only once a face has been seen: a camera that never finds one (dark room, lid angle),
// has stopped or was never there leaves the sound on. `AlwaysOn` waits 10 s without a face before it is quiet.
import AVFoundation
import Vision

private let everySec = 0.2, staleSec = 2.0

final class Chair: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    private let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "chair", qos: .utility)
    private let lock = NSLock()
    private var looked = -Double.infinity
    private var here = false, seen = false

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

    func captureOutput(_ output: AVCaptureOutput, didOutput buffer: CMSampleBuffer, from connection: AVCaptureConnection) {
        let now = ProcessInfo.processInfo.systemUptime
        if now - looked < everySec { return }
        guard let picture = CMSampleBufferGetImageBuffer(buffer) else { return }
        let request = VNDetectFaceRectanglesRequest()
        guard (try? VNImageRequestHandler(cvPixelBuffer: picture).perform([request])) != nil else { return }
        lock.lock()
        defer { lock.unlock() }
        (looked, here) = (now, !(request.results ?? []).isEmpty)
        seen = seen || here
    }
}
