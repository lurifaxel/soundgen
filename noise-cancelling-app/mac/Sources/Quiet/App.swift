// The app on screen: a window and a menu bar icon, both showing what `Engine` does.
import AVFoundation
import QuietCore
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

final class Model: ObservableObject {
    @Published var status = Status()
    private var engine: Engine?

    func start() {
        if engine != nil { return }
        let engine = Engine(log: Log()) { [weak self] status in
            DispatchQueue.main.async { self?.status = status }
        }
        self.engine = engine
        AVCaptureDevice.requestAccess(for: .audio) { [weak self] granted in
            DispatchQueue.main.async {
                if granted {
                    engine.start()
                } else {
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
            HStack {
                if model.status.slider == nil && model.status.canFineTune {
                    Button("Fine-tune") { model.press(.fineTune) }
                }
                if model.status.canSetEachSpeaker {
                    Button("One speaker at a time") { model.press(.eachSpeaker) }
                }
                if model.status.canGoBack { Button("Back to before") { model.press(.back) } }
            }
            HStack {
                if !model.status.problem {
                    Button(model.status.off ? "Turn on" : "Turn off") { model.toggle() }
                }
                Button("Quit") { NSApplication.shared.terminate(nil) }
            }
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
