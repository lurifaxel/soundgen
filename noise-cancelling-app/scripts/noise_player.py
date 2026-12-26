#!/usr/bin/env python3
"""Play a noise to be cancelled, on another computer: the recorded hums in sounds/, or a steady tone.

    python3 scripts/noise_player.py             # this computer only
    python3 scripts/noise_player.py --remote    # macOS: no page; another computer on the network plays and stops

A page opens in the browser. Nothing to install: it needs only Python 3 and a browser. The sound goes to the
computer's current output, so pick the speaker in the system's sound settings. The page is
noise_cancelling/play/noise_player.html; this serves it and the recordings, to this computer only.

With --remote there is no page and no click: this plays with macOS's afplay whatever `scripts/live_series.py`
on the other computer asks for, never above --max-volume, and nothing for longer than ten minutes.
"""

from __future__ import annotations

import argparse
import array
import io
import json
import math
import shutil
import signal
import socket
import subprocess
import tempfile
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
PAGE = APP / "noise_cancelling" / "play" / "noise_player.html"
SOUNDS = APP / "sounds"


REMOTE_PORT = 8766


TONE_PEAK = 0.3  # as on the page: a steady sine sounds much louder than a recording with the same peak
PLAY_SEC = 600  # one long file, so that nothing has to restart and leave a gap


def long_wav(play: str | float) -> bytes:
    """A recording's loop, or a tone at a pitch in Hz, repeated to PLAY_SEC."""
    if isinstance(play, str):
        with wave.open(str(SOUNDS / play)) as loop:
            shape, frames = loop.getparams(), loop.readframes(loop.getnframes())
        channels, width, rate = shape.nchannels, shape.sampwidth, shape.framerate
    else:
        channels, width, rate = 1, 2, 48_000
        hz = round(play * 10) / 10  # a whole number of cycles in the 10 s block, so it joins up
        frames = array.array("h", (round(32767 * TONE_PEAK * math.sin(2 * math.pi * hz * i / rate))
                                   for i in range(10 * rate))).tobytes()
    out = io.BytesIO()
    with wave.open(out, "wb") as made:
        made.setnchannels(channels)
        made.setsampwidth(width)
        made.setframerate(rate)
        made.writeframes(frames * max(1, PLAY_SEC * rate * channels * width // len(frames)))
    return out.getvalue()


class Remote:
    """Plays what another computer asks for."""

    def __init__(self, max_volume: int, folder: Path, start=subprocess.Popen) -> None:
        self.max_volume, self.file, self.start = max_volume, folder / "playing.wav", start
        self.command: dict = {"id": 0, "play": None, "volume": 0}
        self.playing = None

    def ask(self, asked: dict) -> dict:
        """`{"play": "fridge-hum-195Hz.wav" or a pitch in Hz or null, "volume": 0-100}`."""
        play = asked.get("play")
        number = isinstance(play, (int, float)) and 50 <= play <= 1000
        if not (play is None or number or play in [file.name for file in SOUNDS.glob("*.wav")]):
            raise ValueError("play is a recording's name, 50 to 1000 Hz, or null")
        volume = max(0, min(int(asked.get("volume", 20)), self.max_volume))
        self.stop()
        if play is not None:
            self.file.write_bytes(long_wav(play))
            self.playing = self.start(["afplay", "-v", str(volume / 100), str(self.file)])
        self.command = {"id": self.command["id"] + 1, "play": play, "volume": volume}
        print("playing", play, "at volume", volume, flush=True)
        return self.command

    def stop(self) -> None:
        if self.playing:
            self.playing.terminate()
            self.playing.wait()
            self.playing = None

    def status(self) -> dict:
        return {"sounding": bool(self.playing and self.playing.poll() is None), **self.command}


def answer(path: str) -> tuple[str, bytes] | None:
    """The content type and body for a request, or nothing for anything but the page and the recordings."""
    recordings = {file.name: file for file in sorted(SOUNDS.glob("*.wav"))}
    if path == "/":
        return "text/html; charset=utf-8", PAGE.read_bytes()
    if path == "/sounds":
        return "application/json", json.dumps(list(recordings)).encode()
    originals = {file.name: file for file in (SOUNDS / "originals").glob("*.mp3")}
    if file := recordings.get(path.removeprefix("/sounds/")):
        return "audio/wav", file.read_bytes()
    file = originals.get(path.removeprefix("/sounds/originals/"))
    return ("audio/mpeg", file.read_bytes()) if file else None


class Handler(BaseHTTPRequestHandler):
    remote: Remote | None = None

    def do_GET(self) -> None:  # noqa: N802
        found = answer(self.path)
        if self.remote and self.path == "/status":
            found = _json(self.remote.status())
        self._send(found)

    def do_POST(self) -> None:  # noqa: N802
        # Only JSON: a web page elsewhere cannot send that here without asking first, and is never told yes.
        if not (self.remote and self.path == "/command" and self.headers.get("Content-Type") == "application/json"):
            self.send_error(404)
            return
        try:
            asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self._send(_json(self.remote.ask(asked)))
        except (ValueError, TypeError, AttributeError) as wrong:
            self.send_error(400, str(wrong))

    def _send(self, found: tuple[str, bytes] | None) -> None:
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


def _json(value: object) -> tuple[str, bytes]:
    return "application/json", json.dumps(value).encode()


def _network_name() -> str:
    """The name other computers on the network reach this one by."""
    if shutil.which("scutil"):  # macOS: gethostname there can be the router's name for it, which others lack
        found = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
        if found:
            return f"{found}.local"
    return socket.gethostname()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--remote", action="store_true", help="let another computer on the network control it")
    parser.add_argument("--max-volume", type=int, default=60, choices=range(0, 101), metavar="0-100")
    args = parser.parse_args()
    if args.remote and not shutil.which("afplay"):
        raise SystemExit("--remote plays with afplay, which only macOS has")
    signal.signal(signal.SIGTERM, signal.default_int_handler)  # stop the sound when killed too
    scratch = tempfile.TemporaryDirectory()
    Handler.remote = Remote(args.max_volume, Path(scratch.name)) if args.remote else None
    host, port = ("0.0.0.0", REMOTE_PORT) if args.remote else ("127.0.0.1", 0)
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    if args.remote:
        print(f"Waiting for another computer at http://{_network_name()}:{port}  (Ctrl-C to quit)", flush=True)
    else:
        print(f"Noise player at {url}  (Ctrl-C to quit)", flush=True)
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if Handler.remote:
            Handler.remote.stop()
        scratch.cleanup()


if __name__ == "__main__":
    main()
