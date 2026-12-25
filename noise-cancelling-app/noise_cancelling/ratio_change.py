"""How much the noise at an ear, compared with the MacBook's, changed between its hold and its check.

The app aims from what the ear heard per unit of noise at the MacBook. If that ratio has grown by `q`
by the time of the check, what is left at the ear is about `|1 - 1/q|` of the noise there, however well
the rest works. This reads a saved run and says so for each ear check. Only levels are compared, so a
change in timing alone goes unseen.

    ./.venv/bin/python -m noise_cancelling.ratio_change runs/sessions/<run>
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

SR = 48_000
WINDOW_SEC = 0.3
BEFORE_SEC, AFTER_SEC = 20.0, 4.0  # around the check, for the noise at the MacBook with nothing played
ARRIVING_SEC = 0.35  # what was played still reaches the microphone this long after


def limit_db(change: float) -> float:
    """The most an ear can get quieter once its ratio to the MacBook has grown by `change`."""
    return -20.0 * math.log10(max(abs(1.0 - 1.0 / change), 0.03))


def quiet_level(audio: np.ndarray, end: int, frequency_hz: float) -> float | None:
    """The tone at the MacBook near sample `end`, from windows with nothing played."""
    size, settle = int(WINDOW_SEC * SR), int(ARRIVING_SEC * SR)
    levels = []
    for start in range(max(0, end - int(BEFORE_SEC * SR)), min(len(audio), end + int(AFTER_SEC * SR)) - size,
                       size // 2):
        if np.abs(audio[max(0, start - settle):start + size, 1:]).max() >= 1e-6:
            continue
        turn = np.exp(-2j * math.pi * frequency_hz * np.arange(start, start + size) / SR)
        levels.append(abs(2.0 / size * np.dot(audio[start:start + size, 0], turn)))
    return float(np.median(levels)) if levels else None


def ratio_changes(folder: Path) -> list[dict]:
    """One row for each ear check of a run at one tone and one head position."""
    report = json.loads((folder / "report.json").read_text())
    events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
    audio = np.memmap(folder / "mac_audio.f32", dtype=np.float32, mode="r").reshape(-1, 3)
    at_calibration = report["mac_noise"][0]
    checks = [event for event in events
              if event["kind"] == "say" and "quieter with the anti-tones on" in event["words"]]
    rows = []
    for said, ear in zip(checks, report["ears"], strict=False):
        windows = [e for e in events if e["kind"] == "mac_window" and e["wall_sec"] <= said["wall_sec"]]
        if not windows:
            continue
        last = windows[-1]
        level = quiet_level(audio, last["start_sample"] + last["samples"], last["frequency_hz"])
        if level is None:
            continue
        heard = report["ear_responses"][ear["side"]][0]["noise"]["complex"]
        change = ear["off_levels"][0] / level / abs(complex(*heard))
        rows.append({"side": ear["side"], "mac_db": 20.0 * math.log10(level / at_calibration),
                     "ratio_db": 20.0 * math.log10(change), "limit_db": limit_db(change),
                     "got_db": ear["reduction_db"]})
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    for folder in parser.parse_args(argv).folders:
        for row in ratio_changes(folder):
            print(f"{folder.name[:15]} {row['side']:>5}: MacBook {row['mac_db']:+.1f} dB, ear compared with it "
                  f"{row['ratio_db']:+.1f} dB, so at most {row['limit_db']:.0f} dB; got {row['got_db']:.1f}")


if __name__ == "__main__":
    main()
