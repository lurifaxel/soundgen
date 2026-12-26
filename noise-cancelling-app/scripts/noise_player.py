#!/usr/bin/env python3
"""Play a noise to be cancelled, on another computer: the recorded hums in sounds/, or a steady tone.

    python3 scripts/noise_player.py

A page opens in the browser. Nothing to install: it needs only Python 3 and a browser. The sound goes to the
computer's current output, so pick the speaker in the system's sound settings. The page is
noise_cancelling/play/noise_player.html; this serves it and the recordings, to this computer only.
"""

from __future__ import annotations

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
PAGE = APP / "noise_cancelling" / "play" / "noise_player.html"
SOUNDS = APP / "sounds"


def answer(path: str) -> tuple[str, bytes] | None:
    """The content type and body for a request, or nothing for anything but the page and the recordings."""
    recordings = {file.name: file for file in sorted(SOUNDS.glob("*.wav"))}
    if path == "/":
        return "text/html; charset=utf-8", PAGE.read_bytes()
    if path == "/sounds":
        return "application/json", json.dumps(list(recordings)).encode()
    file = recordings.get(path.removeprefix("/sounds/"))
    return ("audio/wav", file.read_bytes()) if file else None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        found = answer(self.path)
        if found is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", found[0])
        self.send_header("Content-Length", str(len(found[1])))
        self.end_headers()
        self.wfile.write(found[1])

    def log_message(self, *_args) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Noise player at {url}  (Ctrl-C to quit)", flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
