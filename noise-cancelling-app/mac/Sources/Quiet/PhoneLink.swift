// The Mac's end of the hosted phone page. Start at `PhoneLink.init`. See `phone/web/hosted.py` and ADR 0010.
// The WebRTC connection is WebKit's own, in a web view that is never shown, so the app carries no WebRTC library.
import Foundation
import WebKit

final class PhoneLink: NSObject, WKScriptMessageHandler {
    /// The address for the phone: the page, and the secret that only it and this Mac hold.
    let address: String
    private let web: WKWebView
    private let got: (String, Data) -> Void
    private var wanted: String?

    /// `got` is told what the phone sends: the path the Mac's own page server would take, and the body.
    init(site: URL, secretFile: URL, got: @escaping (String, Data) -> Void) {
        let secret = keptSecret(secretFile)
        var base = site.absoluteString
        while base.hasSuffix("/") { base.removeLast() }
        address = "\(base)/#k=\(secret)"
        self.got = got
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        if #available(macOS 14.0, *) { // never shown, but never to be put to sleep
            configuration.preferences.inactiveSchedulingPolicy = .none
        }
        web = WKWebView(frame: .zero, configuration: configuration)
        super.init()
        configuration.userContentController.add(self, name: "mac")
        // As a page of the site, so that the pairing box is asked from its own address.
        web.loadHTMLString("<script>const SECRET = '\(secret)';\n\(hostScript)</script>", baseURL: site)
    }

    /// What the phone is asked to do next, as JSON with `revision` and `current_command`.
    func send(_ snapshot: String) {
        wanted = snapshot
        web.callAsyncJavaScript("push(snapshot)", arguments: ["snapshot": snapshot], in: nil, in: .page,
                                completionHandler: nil)
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let parts = message.body as? [String: String], let path = parts["path"],
              let body = parts["body"].flatMap({ Data(base64Encoded: $0) }) else { return }
        // The first note says that the page's script runs: what was sent before that was lost.
        if path == "/link/note", let wanted { send(wanted) }
        got(path, body)
    }
}

/// Kept, so that the phone's page still works after the app is started again.
private func keptSecret(_ file: URL) -> String {
    if let kept = try? String(contentsOf: file, encoding: .utf8), !kept.isEmpty { return kept }
    var generator = SystemRandomNumberGenerator()
    let bytes = (0..<32).map { _ in UInt8.random(in: 0...255, using: &generator) }
    let secret = Data(bytes).base64EncodedString().replacingOccurrences(of: "+", with: "-")
        .replacingOccurrences(of: "/", with: "_").replacingOccurrences(of: "=", with: "")
    try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
    FileManager.default.createFile(atPath: file.path, contents: Data(secret.utf8), attributes: [.posixPermissions: 0o600])
    return secret
}
