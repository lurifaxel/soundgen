#!/usr/bin/env python3
"""Compare two versions of live cancelling on the same noises, one right after the other.

    python3 scripts/noise_player.py --remote                  # on the other computer
    python scripts/web_phone.py                               # here, from the fast worktree; phone by your ear
    python scripts/benchmark_live.py --player http://other-mac.local:8766 --main ~/Dev/soundgen

Each version is run as its own `scripts/live_cancel.py`, from its own checkout, with the same options; the
one phone page serves both. Every run is cancelling on, off, on and off, with the sound at the phone recorded
each time. The order turns round every time (main, fast, fast, main, ...) so that a room that slowly changes
favours neither. The scores are how much quieter it is with cancelling on than off: the whole sound as ears
weigh it, and the noise's loudest tone. Everything goes to `runs/benchmark/<time>/`. Ctrl-C stops all sound.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import queue
import statistics
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from live_series import Player  # noqa: E402

from noise_cancelling.listen.hum_check import _weighted_power, a_weight  # noqa: E402
from noise_cancelling.listen.tones import find_tones  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.client import STEADY_MIC, Phone  # noqa: E402

NOISES = "fridge-hum-195Hz.wav,freezer-buzz-196Hz.wav,transformer-120Hz.wav"
LEARN_WITHIN_SEC = 60.0
SETTLE_SEC, RECORD_SEC, AFTER_SWITCH_SEC = 10.0, 6.0, 4.0
# Where the hums are and the speakers can play. The whole sound also holds the room's hiss above this, which
# nothing here can cancel and which can hide any gain.
BAND_HZ = (90.0, 1500.0)


def schedule() -> list[tuple[str, float]]:
    """What happens once cancelling has started: wait, record on or off, or press Enter."""
    once = [("on", RECORD_SEC), ("enter", AFTER_SWITCH_SEC), ("off", RECORD_SEC), ("enter", AFTER_SWITCH_SEC)]
    return [("wait", SETTLE_SEC), *once, *once[:3]]


class Canceller:
    """One version's `live_cancel.py`, with its printed lines and keys."""

    def __init__(self, checkout: Path, options: list[str], log: Path) -> None:
        app = checkout.expanduser().resolve() / "noise-cancelling-app"
        app = app if app.exists() else checkout.expanduser().resolve()
        self.lines: queue.Queue[str] = queue.Queue()
        self.log = log.open("w")
        self.process = subprocess.Popen(
            [sys.executable, "-u", str(app / "scripts" / "live_cancel.py"), *options], cwd=app, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "NOISE_VIEW_IN_WINDOW": "1"})  # no debug page to open each time
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in self.process.stdout:
            self.log.write(line)
            self.lines.put(line)

    def wait_for(self, words: str, seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and self.process.poll() is None:
            try:
                if self.lines.get(timeout=0.5).startswith(words):
                    return True
            except queue.Empty:
                pass
        return False

    def press(self, line: str) -> None:
        self.process.stdin.write(line + "\n")
        self.process.stdin.flush()

    def stop(self) -> None:
        if self.process.poll() is None:
            try:
                self.press("q")
                self.process.wait(timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                self.process.kill()
        self.log.close()


def record(phone: Phone, label: str) -> tuple[np.ndarray, int]:
    """The sound at the phone, leaving the running canceller's tones as they are."""
    command = phone._get("/api/state", timeout=5).get("current_command", {})
    phone.frequencies = command.get("target_tone_frequencies_hz") or []
    return phone.record(label, RECORD_SEC)


def tone_level(sound: np.ndarray, rate: int, hz: float) -> float:
    """The power within 1.5 Hz of a pitch."""
    spectrum = np.abs(np.fft.rfft((sound - sound.mean()) * np.hanning(sound.size))) ** 2
    near = np.abs(np.fft.rfftfreq(sound.size, 1.0 / rate) - hz) <= 1.5
    return float(spectrum[near].sum())


def band_power(sound: np.ndarray, rate: int) -> float:
    """A-weighted power within `BAND_HZ`."""
    hz = np.fft.rfftfreq(sound.size, 1.0 / rate)
    power = np.abs(np.fft.rfft((sound - sound.mean()) * np.hanning(sound.size))) ** 2 * a_weight(hz)
    return float(power[(hz >= BAND_HZ[0]) & (hz <= BAND_HZ[1])].sum()) + 1e-30


def quieter(recordings: dict[str, list[tuple[np.ndarray, int]]], hz: float) -> dict[str, float]:
    """Decibels quieter with cancelling on than off: the whole sound, and the tone at `hz`."""
    def mean(state: str, level) -> float:
        return statistics.fmean(level(sound, rate) for sound, rate in recordings[state])

    whole = mean("off", _weighted_power) / mean("on", _weighted_power)
    def at_tone(sound, rate):
        return tone_level(sound, rate, hz) + 1e-30

    tone = mean("off", at_tone) / mean("on", at_tone)
    band = mean("off", band_power) / mean("on", band_power)
    return {"whole_dba": round(10 * math.log10(whole), 1), "band_dba": round(10 * math.log10(band), 1),
            "tone_db": round(10 * math.log10(tone), 1)}


def one_run(canceller: Canceller, phone: Phone, folder: Path) -> dict[str, list] | None:
    """Cancelling on, off, on, off, recorded each time. None when it never started."""
    if not canceller.wait_for("cancelling ", LEARN_WITHIN_SEC):
        return None
    recordings: dict[str, list] = {"on": [], "off": []}
    for step, seconds in schedule():
        if step == "enter":
            canceller.press("")
            time.sleep(seconds)
        elif step == "wait":
            time.sleep(seconds)
        else:
            sound, rate = record(phone, step)
            wavfile.write(folder / f"{step}{len(recordings[step])}.wav", rate, sound.astype(np.float32))
            recordings[step].append((sound, rate))
    return recordings


def run_version(checkout: Path, options: list[str], phone: Phone, place: Path) -> dict[str, list] | None:
    """One run of one version. None, and a line saying why, when it did not work."""
    place.mkdir()
    time.sleep(2.0)
    canceller = Canceller(checkout, options, place / "printed.txt")
    try:
        recordings = one_run(canceller, phone, place)
    except (OSError, RuntimeError) as wrong:
        print(f"   failed: {wrong}", flush=True)
        return None
    finally:
        canceller.stop()
    if recordings is None:
        print(f"   never started cancelling: see {place / 'printed.txt'}", flush=True)
    return recordings


def loudest(recordings: dict[str, list]) -> float:
    """The pitch of the noise's loudest tone, from the first recording with cancelling off."""
    tones = find_tones(*recordings["off"][0], max_tones=1)
    return tones[0]["frequency_hz"] if tones else 0.0


def summary(results: list[dict], versions: list[str]) -> str:
    """Each noise: the middle of each version's runs, with the runs themselves, and the difference."""
    lines = []
    for noise in dict.fromkeys(r["noise"] for r in results):
        lines.append(noise)
        for score, words in (("whole_dba", "whole sound, dB(A) quieter"), ("band_dba", "90-1500 Hz, dB(A) quieter"),
                            ("tone_db", "main tone, dB quieter")):
            found = {v: [r[score] for r in results if r["noise"] == noise and r["version"] == v and score in r]
                     for v in versions}
            said = [f"{v} {statistics.median(x):.1f} {x}" if x else f"{v}: no run worked" for v, x in found.items()]
            if all(found.values()):
                first, second = versions
                gap = statistics.median(found[second]) - statistics.median(found[first])
                said.append(f"{second} - {first}: {gap:+.1f}")
            lines.append(f"  {words}: " + "; ".join(said))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--player", required=True, help="the address the noise player printed")
    parser.add_argument("--main", type=Path, required=True, help="the checkout of main")
    parser.add_argument("--fast", type=Path, default=APP_ROOT, help="the other checkout; this one if not said")
    parser.add_argument("--noises", default=NOISES, help="recordings' names, comma-separated")
    parser.add_argument("--rounds", type=int, default=3, help="runs of each version on each noise")
    parser.add_argument("--player-volume", type=int, default=20, choices=range(0, 101), metavar="0-100")
    parser.add_argument("--volume", type=int, default=40, choices=range(0, 76), metavar="0-75")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    args = parser.parse_args(argv)

    checkouts = {"main": args.main, "fast": args.fast}
    options = ["--volume", str(args.volume), "--max-tones", "5", "--server-url", args.server_url]
    phone = Phone(args.server_url, APP_ROOT, STEADY_MIC)
    player = Player(args.player)
    folder = APP_ROOT / "runs" / "benchmark" / f"{datetime.now(UTC):%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    results: list[dict] = []
    try:
        for noise in args.noises.split(","):
            hz = None  # the loudest tone, taken from the first recording with cancelling off
            player.play(noise, args.player_volume)
            for turn in range(args.rounds):
                for version in list(checkouts)[:: 1 if turn % 2 == 0 else -1]:
                    print(f"== {noise}, run {turn + 1}, {version}", flush=True)
                    place = folder / f"{noise}-{turn + 1}-{version}"
                    recordings = run_version(checkouts[version], options, phone, place)
                    result = {"noise": noise, "version": version, "round": turn + 1}
                    if recordings:
                        hz = hz or loudest(recordings)
                        result.update(tone_hz=hz, **quieter(recordings, hz))
                    results.append(result)
                    print("  ", {k: v for k, v in result.items() if k not in ("noise", "version")}, flush=True)
                    (folder / "results.json").write_text(json.dumps(results, indent=1))
    finally:
        player.play(None, 0)
        (folder / "summary.txt").write_text(summary(results, list(checkouts)) + "\n")
        print("\n" + summary(results, list(checkouts)), "\nsaved", folder, flush=True)


if __name__ == "__main__":
    main()
