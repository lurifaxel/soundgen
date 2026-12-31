"""Score every recorded hum the same way, and say what holds each back. Start at `score`.

    python -m noise_cancelling.score_hums recordings/*.mp3 --json hums.json --csv hums.csv

The score is the hum hunter's rule on the whole sound at both ears, in dB(A): 3 or more is "clearly" quieter,
1 "partly". `now` is today's ear mode on the made-up desk (`simulate_live_ears`), the head still. The ceilings
are what could be had at best, by cutting the tones out of the recording afterwards, knowing all of it:

- low5: the five strongest tones from 90 to 450 Hz, followed second by second
- low: all of them
- mid: all up to 1500 Hz
- any: anything tone-like, followed four times a second

`cause` is the first of these that says why a hum is not "partly": see `cause`. About 3 min for 50 on 4 cores.
"""

from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.hunt.hums import CLEARLY_DB, PARTLY_DB, judge
from noise_cancelling.loop_sound import continued

RATE = desk.RATE
SECONDS, SETTLE = 40.0, 12.0  # of ear mode, and how much of it does not count
SHORTEST_SEC = 30  # a shorter recording is looped up to this
LOST_DB = 0.7  # short of the five low tones by more than this, and following is what loses it
CEILINGS = {"low5": (88, 455, 5, 1.0, 12.0), "low": (88, 455, 30, 1.0, 12.0), "mid": (40, 1500, 30, 1.0, 12.0),
            "any": (40, 3900, 60, 0.25, 10.0)}  # lowest and highest Hz, most tones, seconds a frame, prominence dB


def without_tones(noise: np.ndarray, low_hz: float, high_hz: float, most: int, frame_sec: float,
                  prominence_db: float) -> np.ndarray:
    """`noise` with the tone-like peaks of each short frame cut out perfectly."""
    size = int(RATE * frame_sec)
    window = np.hanning(size + 1)[:-1]
    hz = np.fft.rfftfreq(4 * size, 1.0 / RATE)
    out, around = np.zeros(noise.size), int(20.0 / hz[1])
    times = np.arange(size) / RATE
    for start in range(0, noise.size - size + 1, size // 2):
        frame = noise[start : start + size]
        power = np.abs(np.fft.rfft(frame * window, 4 * size)) ** 2
        peaks = np.flatnonzero((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:])) + 1
        peaks = peaks[(hz[peaks] >= low_hz) & (hz[peaks] <= high_hz)]
        found: list[float] = []
        for k in sorted(peaks, key=lambda k: -power[k]):
            floor = np.median(power[max(k - around, 0) : k + around])
            if len(found) < most and power[k] > floor * 10.0 ** (prominence_db / 10.0) \
                    and all(abs(hz[k] - other) > 2.0 / frame_sec for other in found):
                found.append(float(hz[k]))
        if found:
            waves = np.column_stack([f(2 * np.pi * pitch * times) for pitch in found for f in (np.cos, np.sin)])
            weight = np.sqrt(window)
            share = np.linalg.lstsq(waves * weight[:, None], frame * weight, rcond=None)[0]
            frame = frame - waves @ share
        out[start : start + size] += frame * window
    return out


def cause(found: dict) -> str:
    """Why a hum is not cancelled, or "cancels"."""
    if found["now"] >= PARTLY_DB and found["now"] >= found["low5"] - LOST_DB:
        return "cancels"
    if found["low5"] >= PARTLY_DB:
        return "following loses it"
    if found["low"] >= PARTLY_DB:
        return "too many tones"
    if found["mid"] >= PARTLY_DB:
        return "tones above 450 Hz"
    if found["any"] >= PARTLY_DB:
        return "changes too fast"
    return "airy noise"


def score(path: Path) -> dict:
    """One recording: the verdict, the ceilings, what ear mode gets today and the cause."""
    noise = desk.load(path)
    if noise.size < SHORTEST_SEC * RATE:
        noise = continued(noise, SHORTEST_SEC * RATE, RATE)
    body = slice(RATE, noise.size - RATE)
    found: dict = {"recording": path.stem}
    window = 8 * RATE
    verdicts = [judge(noise[i : i + window].astype(np.float32), RATE)
                for i in range(0, noise.size - window + 1, window // 2)]
    found["verdict_db"] = round(float(np.median([v.get("quieter_db", 0.0) for v in verdicts])), 1)
    for name, how in CEILINGS.items():
        left = without_tones(noise, *how)
        found[name] = round(desk.scores(noise[body], left[body], 100.0)["whole_a"], 1)
    run = desk.run(noise, desk.Settings(seconds=SECONDS, settle=SETTLE))
    ears = [ear["whole_a"] for ear in run["ears"].values()]
    found["now"] = round(float(np.mean(ears)), 1) if ears else 0.0
    found["tones_hz"], found["stopped"] = run["tones_hz"], run["stopped"][:60]
    found["cause"] = cause(found)
    return found


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(score, args.recordings))
    columns = ["recording", "cause", "now", *CEILINGS, "verdict_db"]
    print(" ".join(f"{c:>10}" for c in columns if c != "cause"), " cause")
    for row in rows:
        print(" ".join(f"{row[c]!s:>10}" for c in columns if c != "cause"), "", row["cause"])
    for level, name in ((CLEARLY_DB, "clearly"), (PARTLY_DB, "at least partly")):
        print(f"{sum(row['now'] >= level for row in rows)} of {len(rows)} {name} quieter")
    for name in sorted({row["cause"] for row in rows}):
        print(f"{sum(row['cause'] == name for row in rows):3d}  {name}")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1))
    if args.csv:
        with args.csv.open("w", newline="") as file:
            writer = csv.DictWriter(file, columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
