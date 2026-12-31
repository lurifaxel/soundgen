// What the app said and measured, one JSON line each, so that a run can be read without anyone at the Mac.
import Foundation
import QuietCore

final class Log {
    private let file: FileHandle?
    let url: URL
    private let echo: Bool

    init(echo: Bool = false) {
        self.echo = echo
        let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        url = folder.appendingPathComponent("log.jsonl")
        FileManager.default.createFile(atPath: url.path, contents: nil) // one run is kept
        file = try? FileHandle(forWritingTo: url)
    }

    func say(_ words: String) {
        if echo { print(words) }
        line(["kind": "said", "words": words])
    }

    /// Writes the entries of `history` from `from` on; returns where to go on from.
    func write(_ history: [[String: Any]], from: Int) -> Int {
        for entry in history.dropFirst(min(from, history.count)) { line(entry) }
        return history.count
    }

    private func line(_ entry: [String: Any]) {
        guard var data = try? JSONSerialization.data(withJSONObject: plain(entry)) else { return }
        data.append(10)
        try? file?.write(contentsOf: data)
    }
}
