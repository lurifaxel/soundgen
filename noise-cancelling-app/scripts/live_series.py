#!/usr/bin/env python3
"""Measure live cancelling on one noise after another, played by the noise player on another computer.

    python3 scripts/noise_player.py --remote                          # on the other computer
    python scripts/web_phone.py                                       # here: the phone by your ear
    python scripts/live_series.py --player http://other-mac.local:8766

For each noise, cancelling is on, off, on and off again. The result is how much lower each tone is at the phone
with it on than off, and how much quieter a short recording of the whole sound is, as ears weigh it.
Everything goes to `runs/live/series-<time>/`. Ctrl-C stops all sound.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import threading
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.listen.hum_check import _weighted_power  # noqa: E402
from noise_cancelling.live import Live, live  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.client import STEADY_MIC, Phone  # noqa: E402
from noise_cancelling.play.devices import open_output, resolve_output_device  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

SAMPLE_RATE = 48_000
NOISES = "100,150,200,fridge-hum-195Hz.wav,transformer-120Hz.wav,freezer-buzz-196Hz.wav"
SWITCH_AT_SEC = (25.0, 33.0, 48.0)  # off, on, off
END_SEC = 56.0
RECORD_AT_SEC = {"on": 42.0, "off": 50.0}  # when the whole sound is recorded, once each has settled
RECORD_SEC = 4.0
SETTLE_SEC = {True: 8.0, False: 1.5}  # readings left out after cancelling goes on, or off
LISTEN_TRIES = 4


class NotHeard(RuntimeError):
    pass


def reductions(history: list[dict]) -> list[float | None]:
    """For each tone: its median level with cancelling off minus that with it on, once each had settled."""
    kept: dict[bool, list[list[float]]] = {True: [], False: []}
    was, since = None, 0.0
    for entry in history:
        if entry["on"] != was:
            was, since = entry["on"], entry["t"]
        if entry["t"] - since >= SETTLE_SEC[was]:
            kept[was].append([tone["tone_dbfs"] for tone in entry["tones"]])
    if not (kept[True] and kept[False]):
        return []
    on, off = (map(statistics.median, zip(*kept[state], strict=True)) for state in (True, False))
    return [round(b - a, 1) for a, b in zip(on, off, strict=True)]


def switches(clock=time.monotonic, record=lambda label: None):
    """The keys a person would press: Enter at each switch, then q."""
    began: list[float] = []
    left = [*((at, "") for at in SWITCH_AT_SEC), (END_SEC, "q")]

    marks = sorted((at, label) for label, at in RECORD_AT_SEC.items())

    def key() -> str | None:
        if not began:
            began.append(clock())
        if marks and clock() - began[0] >= marks[0][0]:
            record(marks.pop(0)[1])
        if left and clock() - began[0] >= left[0][0]:
            return left.pop(0)[1]
        return None

    return key


class Player:
    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def play(self, noise: str | float | None, volume: int) -> int:
        """Play it there. Returns the volume it allowed."""
        body = json.dumps({"play": noise, "volume": volume}).encode()
        request = urllib.request.Request(f"{self.url}/command", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as response:  # it writes a long file first
            return json.load(response)["volume"]


class Recordings:
    """Short recordings of the whole sound, made while cancelling goes on: the phone keeps reporting."""

    def __init__(self, phone) -> None:
        self.phone, self.heard, self.threads = phone, {}, []

    def start(self, label: str) -> None:
        def record() -> None:
            self.heard[label] = self.phone.record(label, RECORD_SEC)

        self.threads.append(threading.Thread(target=record, daemon=True))
        self.threads[-1].start()

    def quieter_dba(self) -> float | None:
        """How much quieter the recording with cancelling on is than the one with it off."""
        for thread in self.threads:
            thread.join()
        if len(self.heard) < 2:
            return None
        on, off = (_weighted_power(*self.heard[label]) for label in ("on", "off"))
        return round(10.0 * math.log10(off / on), 1)


def measure(noise: str, player: Player, phone: Phone, anti: ToneSet, max_tones: int, volume: int) -> dict:
    """One noise: play it, louder until the phone finds a tone, then cancel on and off."""
    sound = float(noise) if noise.replace(".", "").isdigit() else noise
    tries = [0]

    def tell(line: str) -> None:
        print(line, flush=True)
        if line.startswith("no steady tone"):
            tries[0] += 1
            if tries[0] >= LISTEN_TRIES:
                raise NotHeard(noise)

    while True:
        played = player.play(sound, volume)
        time.sleep(1.0)
        session = Live(phone, anti, max_tones=max_tones, tell=tell)
        tries[0] = 0
        recordings = Recordings(phone)
        try:
            live(session, END_SEC, switches(record=recordings.start))
        except NotHeard:
            louder = player.play(sound, round(volume * 1.5))
            if louder <= played:
                return {"noise": noise, "player_volume": played, "heard": False}
            volume = louder
            continue
        return {"noise": noise, "player_volume": played, "heard": True, "frequencies_hz": session.frequencies,
                "reduction_db": reductions(session.history), "quieter_dba": recordings.quieter_dba(),
                "history": session.history}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", required=True, help="the address the noise player printed")
    parser.add_argument("--noises", default=NOISES, help="pitches in Hz and recordings' names, comma-separated")
    parser.add_argument("--player-volume", type=int, default=20, choices=range(0, 101), metavar="0-100")
    parser.add_argument("--volume", type=int, default=40, choices=range(0, 76), metavar="0-75")
    parser.add_argument("--hum-tones", type=int, default=3, choices=range(1, 6), help="tones to cancel in a recording")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    args = parser.parse_args(argv)

    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)
    anti = ToneSet(SAMPLE_RATE, 5)
    stream = open_output(resolve_output_device(args.speakers, role="anti")[0], SAMPLE_RATE, anti)
    phone = Phone(args.server_url, APP_ROOT, STEADY_MIC)
    player = Player(args.player)
    folder = APP_ROOT / "runs" / "live" / f"series-{datetime.now(UTC):%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    results = []
    try:
        stream.start()
        for noise in args.noises.split(","):
            print(f"\n== {noise}", flush=True)
            max_tones = args.hum_tones if noise.endswith(".wav") else 1
            result = measure(noise, player, phone, anti, max_tones, args.player_volume)
            (folder / f"{noise}.json").write_text(json.dumps({"volume": args.volume, **result}))
            results.append(result)
            print("result:", {k: v for k, v in result.items() if k != "history"}, flush=True)
    finally:
        stream.stop()
        stream.close()
        try:
            player.play(None, 0)
        finally:
            (folder / "summary.json").write_text(json.dumps(
                [{k: v for k, v in r.items() if k != "history"} for r in results], indent=1))
            print("saved", folder, flush=True)


if __name__ == "__main__":
    main()
