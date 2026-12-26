#!/usr/bin/env python3
"""Let a person hear live cancelling go on and off, with each switch shown large on the screen.

    python scripts/listening_test.py --player http://other-mac.local:8766     # as for live_series.py

Ear next to the phone. For each noise: cancelling settles, then goes off and on three times.
A page on this Mac says which it is; `--voice` also says it aloud.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import threading
import time
import webbrowser
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from live_series import (
    APP_ROOT,
    SAMPLE_RATE,
    STEADY_MIC,
    Live,
    Phone,
    Player,
    ToneSet,
    ensure_macos_output_volume,
    live,
    lower_output_volume,
    open_output,
    reductions,
    resolve_output_device,
    route_macos_output,
)

SETTLE_SEC, SWITCH_SEC, SWITCHES = 20.0, 8.0, 6
NAMES = {"150": "150 Hz tone", "transformer-120Hz.wav": "Transformer hum"}


PAGE = """<!doctype html><meta charset="utf-8"><title>Listening test</title>
<body style="display:grid;place-items:center;height:95vh;text-align:center;font:bold 9vw system-ui">
<div id="words"></div>
<script>setInterval(async () => {
  const words = await (await fetch("/words", {cache: "no-store"})).text();
  document.getElementById("words").textContent = words;
  document.body.style.background = words.endsWith(" ON") ? "#1a6" : words.endsWith(" OFF") ? "#b33" : "#fff";
}, 200)</script>"""


class Screen:
    """Shows the latest words in a browser on this Mac, and says them when asked to."""

    def __init__(self, voice: bool = False) -> None:
        self.voice, self.words = voice, ""
        screen = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                body = screen.words.encode() if self.path == "/words" else PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain" if self.path == "/words" else "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def show(self, words: str) -> None:
        self.words = words
        print(words, flush=True)
        if self.voice:
            subprocess.Popen(["say", words]).wait()


def announced(speak, clock=time.monotonic):
    """Enter at each switch, saying which way it goes, then q."""
    began: list[float] = []
    done = [0]

    def key() -> str | None:
        if not began:
            began.append(clock())
        if clock() - began[0] < SETTLE_SEC + done[0] * SWITCH_SEC:
            return None
        if done[0] == SWITCHES:
            return "q"
        done[0] += 1
        speak("Cancelling OFF" if done[0] % 2 else "Cancelling ON")
        return ""

    return key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", required=True)
    parser.add_argument("--noises", default="150,transformer-120Hz.wav")
    parser.add_argument("--volume", type=int, default=55, choices=range(0, 76), metavar="0-75")
    parser.add_argument("--voice", action="store_true", help="also say each switch aloud; it is loud")
    args = parser.parse_args()

    route_macos_output("MacBook Pro Speakers")
    lower_output_volume(args.volume)
    ensure_macos_output_volume(args.volume)
    anti = ToneSet(SAMPLE_RATE, 1)
    stream = open_output(resolve_output_device("MacBook Pro Speakers", role="anti")[0], SAMPLE_RATE, anti)
    phone, player = Phone("http://127.0.0.1:8765", APP_ROOT, STEADY_MIC), Player(args.player)
    folder = APP_ROOT / "runs" / "live" / f"listening-{datetime.now(UTC):%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    screen = Screen(args.voice)
    webbrowser.open(screen.url)
    try:
        stream.start()
        screen.show("Put your ear next to the phone")
        time.sleep(8.0)
        for noise in args.noises.split(","):
            screen.show(NAMES.get(noise, "Next sound") + ": cancelling ON")
            player.play(float(noise) if noise.isdigit() else noise, 60)
            time.sleep(1.0)
            session = Live(phone, anti, max_tones=1)
            live(session, 120.0, announced(screen.show))
            player.play(None, 0)
            (folder / f"{noise}.json").write_text(json.dumps({"volume": args.volume, "history": session.history}))
            print("result:", noise, reductions(session.history), flush=True)
            screen.show("That was the end of this sound")
            time.sleep(4.0)
    finally:
        stream.stop()
        stream.close()
        player.play(None, 0)
        print("saved", folder, flush=True)


if __name__ == "__main__":
    main()
