// The app on screen: a window and a menu bar icon, both showing what `Engine` does.
import AVFoundation
import SwiftUI

@main
enum Main {
    static func main() {
        let arguments = CommandLine.arguments
        if arguments.contains("--self-test") { exit(selfTest()) }
        if let i = arguments.firstIndex(of: "--unattended"), arguments.count > i + 1 {
            exit(unattended(Double(arguments[i + 1]) ?? 60))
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
            if model.status.playing {
                HStack {
                    Button("Yes, it's quieter") { model.answer(.quieter) }
                    Button("No") { model.answer(.worse) }
                }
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
