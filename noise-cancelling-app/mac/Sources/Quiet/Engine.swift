// The app's work, off the screen: opens the sound, turns the Mac down and runs `Live` step by step.
// Start at `Engine.run`.
import CAudio
import Foundation
import QuietCore

let volumeLimit = 70 // of the Mac's volume; it is turned down to this and never up
private let ceiling = 0.2 // of full scale, the most either speaker is ever given
private let largeBlock: Int32 = 2048, stallsBeforeLarge = 2

/// What the screen shows.
struct Status: Equatable {
    var title = "Waking up"
    var text = ""
    var playing = false
    var off = false
    var problem = false
    var slider: Slider?
    var canFineTune = false, canSetEachSpeaker = false, canGoBack = false
    var canMeasure = false
    var measured = "" // what the latest measurement beside the head found
}

struct MacVolume: Volume {
    func get() -> Int? {
        let now = aud_mac_volume()
        return now < 0 ? nil : Int(now)
    }

    func set(_ percent: Int) -> Bool { aud_mac_set_volume(Int32(percent)) }
}

enum Answer { case quieter, worse }

final class Engine {
    private let lock = NSLock()
    private var answered: Answer?
    private var pressed: [Press] = []
    private var switchedOff = false, quitting = false, measureAsked = false
    private let finished = DispatchSemaphore(value: 0)
    private let show: (Status) -> Void
    private let log: Log
    let phone = PhoneSound()
    private var measured = ""
    private var chair: Chair?

    init(log: Log, show: @escaping (Status) -> Void) { (self.log, self.show) = (log, show) }

    func start() {
        let thread = Thread { [self] in
            run()
            finished.signal()
        }
        thread.qualityOfService = .userInteractive
        thread.start()
    }

    func answer(_ answer: Answer) { locked { answered = answer } }
    func turn(off: Bool) { locked { switchedOff = off } }
    func measure() { locked { measureAsked = true } }

    /// The camera watches the chair only while the listener asks it to.
    func watchChair(_ on: Bool) {
        let new = on ? Chair() : nil
        if new?.start() == false { log.say("no camera: it will not go quiet when you leave") }
        let old = locked { () -> Chair? in
            defer { chair = new }
            return chair
        }
        old?.stop()
    }

    /// A slider sends many positions: only the latest of a row of them matters.
    func press(_ press: Press) {
        locked {
            if case .slid = press, case .slid = pressed.last { pressed.removeLast() }
            pressed.append(press)
        }
    }

    /// Ten times a second, so that the sliders are heard at once.
    private func take(_ live: Live, _ tuning: Tuning, _ off: Bool) {
        let presses = locked { () -> [Press] in
            defer { pressed = [] }
            return pressed
        }
        if presses.isEmpty { return }
        presses.forEach { tuning.press($0) }
        show(status(live, tuning, off))
    }

    /// Fall silent and close the sound; waits for it.
    func stop() {
        locked { quitting = true }
        _ = finished.wait(timeout: .now() + 3)
    }

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }

    private var quit: Bool { locked { quitting } }

    private func fail(_ why: String) {
        log.say(why)
        show(Status(title: "Quiet is off", text: why, problem: true))
    }

    private func run() {
        // Without this macOS slows an app that nobody looks at, and the sound stalls.
        let awake = ProcessInfo.processInfo.beginActivity(options: [.userInitiatedAllowingIdleSystemSleep, .latencyCritical],
                                                          reason: "playing against a hum")
        defer { ProcessInfo.processInfo.endActivity(awake) }
        let volume = MacVolume()
        if !aud_mac_output_is_speakers() {
            return fail("Choose the MacBook's own speakers as the sound output, without headphones, then open me again.")
        }
        if volume.get() == nil || !lowerVolume(volume, to: volumeLimit) {
            return fail("I cannot read or turn down the Mac's volume, so I will not play.")
        }
        let audio = Audio(slots: toneSlots)
        aud_set_ceiling(audio.core, ceiling)
        var error = [CChar](repeating: 0, count: 200)
        guard var stream = aud_mac_open(audio.core, 0, &error, Int32(error.count)) else {
            return fail("I cannot open the sound: \(String(cString: error))")
        }
        defer {
            audio.hush()
            Thread.sleep(forTimeInterval: 0.2)
            aud_mac_close(stream)
        }
        Thread.sleep(forTimeInterval: 1.5) // the delay is read from the sound system's stamps
        if audio.heardSamples == 0 { return fail("The microphone delivers no sound.") }

        var model = [CChar](repeating: 0, count: 64)
        aud_mac_model(&model, Int32(model.count))
        let rig = Rig(audio, volume: volume)
        let live = Live(rig: rig, reach: ProfileReach(model: String(cString: model))) { [log] in log.say($0) }
        live.delaySec = audio.loopDelaySec ?? aud_mac_delay(stream)
        log.say(String(format: "%@, sound delay %.3f s", String(cString: model), live.delaySec))

        let store = Store(url: log.url.deletingLastPathComponent().appendingPathComponent("settings.json"),
                          place: "desk", model: String(cString: model))
        let tuning = Tuning(live, store: store)
        live.between = { [unowned self, unowned live] in
            if !aud_mac_output_is_speakers() { audio.hush() } // at once: the listener may now wear headphones
            take(live, tuning, locked { switchedOff })
        }
        var large = false, logged = 0
        while !quit && live.stopped.isEmpty {
            if !aud_mac_output_is_speakers() {
                audio.hush() // for good: the listener may now wear headphones
                return fail("The sound output changed, so I stopped. Open me again on the MacBook's speakers.")
            }
            let (answer, off) = locked { () -> (Answer?, Bool) in
                defer { answered = nil }
                return (answered, switchedOff)
            }
            if locked({ () -> Bool in
                defer { measureAsked = false }
                return measureAsked && !off
            }) { measure(live, store) }
            let face = locked { chair }?.face ?? true
            live.step(Context(face: face, worse: answer == .worse, quieter: answer == .quieter, off: off))
            logged = log.write(live.history, from: logged)
            show(status(live, tuning, off))
            if !large && audio.slips >= stallsBeforeLarge { // keep more sound in hand, as `buffers.py` does
                large = true
                live.hush()
                aud_mac_close(stream)
                aud_new_stream(audio.core)
                guard let wider = aud_mac_open(audio.core, largeBlock, &error, Int32(error.count)) else {
                    return fail("I cannot open the sound again: \(String(cString: error))")
                }
                stream = wider
                Thread.sleep(forTimeInterval: 1.5)
                live.rebuffered(audio.loopDelaySec ?? aud_mac_delay(stream))
            }
        }
        if !live.stopped.isEmpty { fail("I stopped: \(live.stopped). Open me again.") }
    }

    private func measure(_ live: Live, _ store: Store) {
        show(Status(title: "Measuring", text: "Keep still and quiet for about half a minute."))
        if let found = live.measureBeside(phone, store) {
            measured = found.map { one in
                String(format: "%.0f Hz: ", one.hz) + (one.kept ? "quieter beside your head, and kept."
                                                       : "not quieter there, so left as it was.")
            }.joined(separator: " ")
        } else {
            measured = "The phone went silent, or the sound stalled. Try again."
        }
        log.say(measured)
    }

    private func status(_ live: Live, _ tuning: Tuning, _ off: Bool) -> Status {
        var status = summary(live, off)
        status.slider = tuning.slider
        status.canFineTune = tuning.canFineTune
        status.canSetEachSpeaker = tuning.canSetEachSpeaker
        status.canGoBack = tuning.canGoBack
        status.canMeasure = !off && !live.humsToMeasure.isEmpty
        status.measured = measured
        return status
    }

    private func summary(_ live: Live, _ off: Bool) -> Status {
        let playing = live.app.tones.filter { !$0.command.isZero }
        if off { return Status(title: "Quiet is off", off: true) }
        if !live.app.silentBecause.isEmpty {
            return Status(title: "Paused", text: "Nobody is at the desk. I start again when you are back.")
        }
        if playing.isEmpty {
            return Status(title: "Listening", text: "I quiet low, steady hums. A new one takes about 20 seconds.")
        }
        let hums = playing.map { String(format: "%.0f Hz", $0.playedHz) }.joined(separator: " and ")
        return Status(title: "Cancelling", text: "Playing against a hum at \(hums). Is it quieter?", playing: true)
    }
}
