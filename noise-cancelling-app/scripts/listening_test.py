#!/usr/bin/env python3
"""Let a person hear live cancelling go on and off, with each switch said aloud by the Mac.

    python scripts/listening_test.py --player http://other-mac.local:8766     # as for live_series.py

Ear next to the phone. For each noise: cancelling settles, then goes off and on three times.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import UTC, datetime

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
NAMES = {"150": "A 150 hertz tone.", "transformer-120Hz.wav": "The transformer hum."}


def say(words: str, wait: bool = False) -> None:
    speaking = subprocess.Popen(["say", words])
    if wait:
        speaking.wait()


def announced(clock=time.monotonic, speak=say):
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
        speak("Cancelling off." if done[0] % 2 else "Cancelling on.")
        return ""

    return key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", required=True)
    parser.add_argument("--noises", default="150,transformer-120Hz.wav")
    parser.add_argument("--volume", type=int, default=55, choices=range(0, 76), metavar="0-75")
    args = parser.parse_args()

    route_macos_output("MacBook Pro Speakers")
    lower_output_volume(args.volume)
    ensure_macos_output_volume(args.volume)
    anti = ToneSet(SAMPLE_RATE, 1)
    stream = open_output(resolve_output_device("MacBook Pro Speakers", role="anti")[0], SAMPLE_RATE, anti)
    phone, player = Phone("http://127.0.0.1:8765", APP_ROOT, STEADY_MIC), Player(args.player)
    folder = APP_ROOT / "runs" / "live" / f"listening-{datetime.now(UTC):%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    try:
        stream.start()
        say("Put your ear next to the phone and keep still.", wait=True)
        time.sleep(8.0)
        for noise in args.noises.split(","):
            say(NAMES.get(noise, "The next sound.") + " Cancelling is on.", wait=True)
            player.play(float(noise) if noise.isdigit() else noise, 60)
            time.sleep(1.0)
            session = Live(phone, anti, max_tones=1)
            live(session, 120.0, announced())
            player.play(None, 0)
            (folder / f"{noise}.json").write_text(json.dumps({"volume": args.volume, "history": session.history}))
            print("result:", noise, reductions(session.history), flush=True)
            say("That was the end of this sound.", wait=True)
            time.sleep(4.0)
    finally:
        stream.stop()
        stream.close()
        player.play(None, 0)
        print("saved", folder, flush=True)


if __name__ == "__main__":
    main()
