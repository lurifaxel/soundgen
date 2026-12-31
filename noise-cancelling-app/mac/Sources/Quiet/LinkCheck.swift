// `Quiet --link-check <site>`: wait for a phone at the site, and pass once its heartbeat, a tone reading that it was
// asked for and a stretch of its sound long enough to measure with have arrived. `phone_check.cjs` plays the phone.
import AppKit
import Foundation
import QuietCore

private let asked = #"{"revision":1,"current_command":{"command_id":"check","kind":"enable_mic_meter","#
    + #""target_tone_frequencies_hz":[440]}}"#

func linkCheck(_ site: URL, seconds: Double) -> Never {
    var sound = 0
    var heartbeat = false, reading = false
    var link: PhoneLink?
    let ear = PhoneSound()
    func finish(_ passed: Bool) -> Never {
        print("sound bytes \(sound), heartbeat \(heartbeat), tone reading \(reading)")
        print(passed ? "PASS: the phone is linked" : "FAIL: the phone did not get through")
        exit(passed ? 0 : 1)
    }
    let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
    _ = NSApplication.shared // a web view needs it
    _ = ProcessInfo.processInfo.beginActivity(options: .userInitiated, reason: "waiting for the phone")
    let began = Date()
    Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { _ in
        print(String(format: "after %.0f s: sound bytes %d", Date().timeIntervalSince(began), sound))
    }
    link = PhoneLink(site: site, secretFile: folder.appendingPathComponent("phone-secret.txt")) { path, body in
        if path == "/link/note" { print(String(decoding: body, as: UTF8.self)) }
        ear.take(path: path, body: body)
        if path.hasPrefix("/api/stream") { sound += body.count }
        if path == "/api/phone-heartbeat" { heartbeat = true }
        if path == "/api/tone-bank" { reading = true }
        if heartbeat && reading && ear.window(ago: 0.4, seconds: 1.2) != nil { finish(true) }
    }
    link?.send(asked)
    print("address \(link!.address)")
    fflush(stdout)
    Timer.scheduledTimer(withTimeInterval: seconds, repeats: false) { _ in finish(false) }
    RunLoop.main.run()
    finish(false)
}
