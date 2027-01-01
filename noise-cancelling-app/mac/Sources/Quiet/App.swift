// The app on screen: a window and a menu bar icon, both showing what `Engine` does.
import AVFoundation
import CoreImage.CIFilterBuiltins
import QuietCore
import ServiceManagement
import SwiftUI

@main
enum Main {
    static func main() {
        let arguments = CommandLine.arguments
        if arguments.contains("--self-test") { exit(selfTest()) }
        if let i = arguments.firstIndex(of: "--unattended"), arguments.count > i + 1 {
            exit(unattended(Double(arguments[i + 1]) ?? 60))
        }
        if let i = arguments.firstIndex(of: "--link-check"), arguments.count > i + 1,
           let site = URL(string: arguments[i + 1]) {
            linkCheck(site, seconds: 45)
        }
        QuietApp.main()
    }
}

private let microphoneSettings =
    URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone")!
private let phoneSite = URL(string: "https://soundgen-phone.vercel.app")!

final class Model: ObservableObject {
    @Published var status = Status()
    @Published var microphoneRefused = false
    @Published var startsAtLogin = SMAppService.mainApp.status == .enabled {
        didSet {
            let now = SMAppService.mainApp.status == .enabled
            if startsAtLogin == now { return }
            try? startsAtLogin ? SMAppService.mainApp.register() : SMAppService.mainApp.unregister()
            startsAtLogin = SMAppService.mainApp.status == .enabled // shown as it is, not as asked
        }
    }
    @Published var watchesChair = UserDefaults.standard.bool(forKey: "watchesChair") {
        didSet {
            UserDefaults.standard.set(watchesChair, forKey: "watchesChair")
            watchChair(watchesChair)
        }
    }
    private var engine: Engine?
    private var link: PhoneLink?
    private var watch: Timer?
    @Published var phoneAddress = "" // empty until the phone is asked for
    @Published var phoneHeard = false

    /// Start waiting for the phone at the hosted page.
    func askForPhone() {
        guard link == nil, let engine else { return }
        let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        let link = PhoneLink(site: phoneSite, secretFile: folder.appendingPathComponent("phone-secret.txt")) {
            engine.phone.take(path: $0, body: $1)
        }
        self.link = link
        phoneAddress = link.address
        watch = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in
            self?.phoneHeard = engine.phone.live
        }
    }

    func measure() { engine?.measure() }

    func follow() { engine?.follow() }

    func tryHum(_ hz: Double) { engine?.tryHum(hz) }

    /// Ask for the camera the first time it is wanted.
    func watchChair(_ on: Bool) {
        guard let engine else { return }
        if !on {
            engine.watchChair(false)
            return
        }
        AVCaptureDevice.requestAccess(for: .video) { [weak self] granted in
            DispatchQueue.main.async {
                if granted && self?.watchesChair == true {
                    engine.watchChair(true)
                } else if !granted {
                    self?.watchesChair = false
                }
            }
        }
    }

    func start() {
        if engine != nil { return }
        let engine = Engine(log: Log()) { [weak self] status in
            DispatchQueue.main.async { self?.status = status }
        }
        self.engine = engine
        if watchesChair { watchChair(true) }
        AVCaptureDevice.requestAccess(for: .audio) { [weak self] granted in
            DispatchQueue.main.async {
                if granted {
                    engine.start()
                } else {
                    self?.microphoneRefused = true
                    self?.status = Status(title: "Quiet is off", text: "I need the microphone to hear the hum. "
                        + "Allow it in System Settings, Privacy & Security, Microphone.", problem: true)
                }
            }
        }
        NotificationCenter.default.addObserver(forName: NSApplication.willTerminateNotification, object: nil,
                                               queue: nil) { _ in engine.stop() }
    }

    func answer(_ answer: Answer) { engine?.answer(answer) }

    func press(_ press: Press) { engine?.press(press) }

    func toggle() {
        status.off.toggle()
        engine?.turn(off: status.off)
    }
}

struct QuietApp: App {
    @StateObject private var model = Model()

    var body: some Scene {
        Window("Quiet", id: "main") {
            Panel(model: model).onAppear { model.start() }
        }
        .windowResizability(.contentSize)
        MenuBarExtra("Quiet", systemImage: model.status.playing ? "waveform.circle.fill" : "waveform.circle") {
            Panel(model: model)
        }
        .menuBarExtraStyle(.window)
    }
}

struct Panel: View {
    @ObservedObject var model: Model

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(model.status.title).font(.title2.bold())
            Text(model.status.text).fixedSize(horizontal: false, vertical: true)
            if let slider = model.status.slider {
                FineTune(model: model, slider: slider).id(slider.id)
            } else if model.status.playing {
                HStack {
                    Button("Yes, it's quieter") { model.answer(.quieter) }
                    Button("No") { model.answer(.worse) }
                }
            }
            ForEach(model.status.offers, id: \.self) { hz in
                Button(String(format: "Try the hum at %.0f Hz", hz)) { model.tryHum(hz) }
            }
            if !model.status.offers.isEmpty && model.status.playing {
                Text("I can't tell by myself whether these would get quieter: try one and judge by ear.")
                    .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
            }
            HStack {
                if model.status.slider == nil && model.status.canFineTune {
                    Button("Fine-tune") { model.press(.fineTune) }
                }
                if model.status.canSetEachSpeaker {
                    Button("One speaker at a time") { model.press(.eachSpeaker) }
                }
                if model.status.canGoBack { Button("Back to before") { model.press(.back) } }
            }
            if !model.status.problem {
                Toggle("Go quiet when I leave (uses the camera)", isOn: $model.watchesChair)
                PhoneStep(model: model)
            }
            if model.microphoneRefused {
                Button("Open the Microphone settings") { NSWorkspace.shared.open(microphoneSettings) }
            }
            Toggle("Start when I log in", isOn: $model.startsAtLogin)
            HStack {
                if !model.status.problem {
                    Button(model.status.off ? "Turn on" : "Turn off") { model.toggle() }
                }
                Button("Quit") { NSApplication.shared.terminate(nil) }
            }
            Link("Privacy", destination: phoneSite.appendingPathComponent("privacy.html"))
            Text("Take headphones off. I can't help with rushing air, voices or music.")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(16)
        .frame(width: 320, alignment: .leading)
    }
}

/// One slider, to be left where the hum is quietest.
struct FineTune: View {
    let model: Model
    let slider: QuietCore.Slider
    @State private var at: Double

    init(model: Model, slider: QuietCore.Slider) {
        (self.model, self.slider) = (model, slider)
        _at = State(initialValue: slider.at)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Slide until it's quietest: \(slider.title)").fixedSize(horizontal: false, vertical: true)
            SwiftUI.Slider(value: $at, in: 0...1).onChange(of: at) { model.press(.slid($0)) }
            HStack {
                Button("That's the quietest") { model.press(.confirm) }
                if slider.canWiden { Button("Not in here? Search wider") { model.press(.wider) } }
            }
        }
    }
}

/// Optional: measure where you sit with the phone.
struct PhoneStep: View {
    @ObservedObject var model: Model

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if model.phoneAddress.isEmpty {
                Button("Make it better with your phone") { model.askForPhone() }
            } else if !model.phoneHeard {
                Text("Scan this with your phone's camera and tap Start. The phone needs the same Wi-Fi.")
                    .fixedSize(horizontal: false, vertical: true)
                if let code = qrCode(model.phoneAddress) {
                    Image(nsImage: code).interpolation(.none).resizable().frame(width: 180, height: 180)
                }
            } else {
                Text("Put the phone about 20 cm beside your head, its microphone up. Then press Measure.")
                    .fixedSize(horizontal: false, vertical: true)
                Button("Measure") { model.measure() }.disabled(!model.status.canMeasure)
                if model.status.highHum {
                    Text("For a high hum, I can also follow your ears as you move. Hold the phone at each ear as I ask, "
                        + "about two minutes in all.").fixedSize(horizontal: false, vertical: true)
                    Button("Follow my ears") { model.follow() }.disabled(!model.status.canFollow)
                    if !model.status.canFollow {
                        Text("This needs the camera: turn on “Go quiet when I leave” first.").font(.caption)
                            .foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                    }
                }
                if !model.status.measured.isEmpty {
                    Text(model.status.measured).fixedSize(horizontal: false, vertical: true)
                }
            }
        }
    }
}

private func qrCode(_ words: String) -> NSImage? {
    let filter = CIFilter.qrCodeGenerator()
    filter.message = Data(words.utf8)
    guard let image = filter.outputImage else { return nil }
    let representation = NSCIImageRep(ciImage: image)
    let code = NSImage(size: representation.size)
    code.addRepresentation(representation)
    return code
}
