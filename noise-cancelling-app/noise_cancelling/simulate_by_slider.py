"""Does sliding until quietest beat answering "is this quieter"? Start at `main`.

    OMP_NUM_THREADS=1 python -m noise_cancelling.simulate_by_slider [RUN_FOLDER...]   # about 10 minutes

The made-up listener of `simulate_by_ear.py`, with the same rooms, moves `Slides` (`solve/by_ear_slide.py`) through
all its places and stops in the middle of those they cannot tell from the quietest, give or take. `--judge-db` is
that smallest step they notice, and in `KnobSearch`'s yes/no answers how far off each comparison is. With run
folders (the phone at a person's ears), the same on the noise and speaker paths measured there.

Reported: the reduction at the worse ear, median, and the share of pairs of ears where both gain 6 dB.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from noise_cancelling.replay_by_ear import mac_paths, measurements
from noise_cancelling.simulate_by_ear import MONO, left, loudness_db, room, search, summary
from noise_cancelling.solve.by_ear_slide import Slides

PLACES = np.linspace(0.0, 1.0, 72)  # of the slider
ANSWERS = (5, 10, 20)


def stop_at(loud: np.ndarray, noticed_db: float, rng) -> int:
    """Where the listener leaves the slider: the middle of the places around the quietest that sound like it."""
    loud = loud + rng.normal(0.0, 0.3 * noticed_db, len(loud))
    low = high = best = int(np.argmin(loud))
    while low > 0 and loud[low - 1] <= loud[best] + noticed_db:
        low -= 1
    while high < len(loud) - 1 and loud[high + 1] <= loud[best] + noticed_db:
        high += 1
    return int(np.clip(round((low + high) / 2 + rng.normal(0.0, (high - low) / 6)), 0, len(loud) - 1))


def slide(noise, paths, at_mac, limit, args, rng) -> dict[str, np.ndarray]:
    """What is left at each ear after each slide, up to the two asked for again."""
    floor = float(np.mean(np.abs(noise))) * 10.0 ** (-args.floor_db / 20.0)
    slides, noise, found = Slides(at_mac, limit), noise.copy(), {}
    slides.ask_more()
    for _ in range(12):  # a slide left at its end comes again
        if slides.over:
            break
        noise = noise * np.exp(1j * np.radians(args.creep_deg) * rng.standard_normal())
        loud = []
        for place in PLACES:
            slides.position = place
            loud.append(loudness_db(np.abs(noise + paths @ MONO @ slides.candidate()), floor))
        slides.position = PLACES[stop_at(np.array(loud), args.judge_db, rng)]
        slides.confirm()
        found[f"{slides.done} slides"] = left(noise, paths, MONO @ slides.best)
    return found


def compare(noise, paths, at_mac, limit, args, seed: int) -> dict[str, np.ndarray]:
    scale = min(limit, abs(at_mac))
    found = slide(noise, paths, at_mac, limit, args, np.random.default_rng((3, seed)))
    for answers in ANSWERS:
        command, crept = search(noise, paths, scale, limit, answers, args, np.random.default_rng((4, seed, answers)))
        found[f"{answers} answers"] = left(crept, paths, command)
    return found


def show(title: str, rows: list[dict]) -> None:
    print(title, flush=True)
    for way in ("1 slides", "2 slides", "4 slides", *(f"{n} answers" for n in ANSWERS)):
        print(f"    {way:12s}{summary(np.array([row[way] for row in rows if way in row]))}", flush=True)


def measured(folders: list[Path], args) -> list[dict]:
    rows = []
    for folder in folders:
        if not (folder / "report.json").is_file() or not (tones := measurements(folder)):
            continue
        if not (macs := mac_paths(folder, len(tones))):
            continue
        for i, (hz, noise, paths) in enumerate(tones):
            if abs(hz - 150.0) < 25.0:
                at_mac = complex(-1.0 / np.sum(macs[i]))
                rows += [compare(noise, paths, at_mac, 30.0 * abs(at_mac), args, len(rows) + trial)
                         for trial in range(10)]
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=Path, nargs="*")
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200])
    parser.add_argument("--cases", type=int, default=200)
    parser.add_argument("--judge-db", type=float, nargs="+", default=[1.0, 3.0])
    parser.add_argument("--floor-db", type=float, default=30.0)
    parser.add_argument("--creep-deg", type=float, default=2.0)
    args = parser.parse_args()
    steps = args.judge_db
    for args.judge_db in steps:
        print(f"the listener notices {args.judge_db:g} dB")
        for frequency in args.frequencies:
            rows = []
            for case in range(args.cases):
                sound, speakers, limit = room(frequency, case, 15.0)
                at_mac = complex(-sound[0] / np.sum(speakers[0]))
                rows.append(compare(sound[1:], speakers[1:], at_mac, limit, args, case))
            show(f"  made-up rooms, {frequency:g} Hz", rows)
        if rows := measured(args.runs, args):
            show(f"  {len(rows) // 10} tones at ears measured in real runs, 150 Hz", rows)


if __name__ == "__main__":
    main()
