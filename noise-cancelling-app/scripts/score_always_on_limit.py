"""How near always-on gets to the common yardstick (`noise_cancelling/limit.py`) on recorded hums. Start at `main`.

The recordings for which the yardstick says 1 dB(A) or more can be had at a short sound delay are each played as the
room of the made-up Mac, as in `simulate_always_on_sounds.py`. Scored as the yardstick scores: dB(A) off the whole
sound, and no third of an octave credited with more than a head a few centimetres off would keep. The anti-tone is
taken as perfectly aimed at the microphone, so like the yardstick this is generous.

    DELAY=8640 python scripts/score_always_on_limit.py <folder of recordings> [--csv out.csv]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import simulate_always_on_sounds as sounds  # noqa: E402

from noise_cancelling import limit  # noqa: E402
from noise_cancelling.listen.hum_check import a_weight  # noqa: E402
from noise_cancelling.simulate_live_ears import RATE, load  # noqa: E402

LIMITS = Path(__file__).resolve().parents[1] / "docs/experiments/2026-12-31_17-40_limits_of_recorded_hums.csv"
SCORED_SEC = 30  # the last ones of the run


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args(argv)
    column = "limit_200ms" if int(os.environ.get("DELAY", "45120")) < sounds.FS // 2 else None
    if column is None:
        parser.error("set DELAY=8640: the yardstick has no column for the big buffer")
    with LIMITS.open(encoding="utf-8") as f:
        limits = {r["recording"]: float(r[column]) for r in csv.DictReader(f) if float(r[column]) >= 1.0}
    paths = [p for p in sorted(args.folder.rglob("*.mp3")) if p.stem in limits]
    with ProcessPoolExecutor() as pool:
        rows = [{**row, "limit": limits[row["recording"]]} for row in pool.map(score, paths)]
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    for name, some in (("tuned on", False), ("held out", True)):
        report(name, [r for r in rows if limit.held_out(r["recording"]) is some])
    report("all", rows)


def report(name: str, rows: list[dict]) -> None:
    app, best = (np.array([r[key] for r in rows]) for key in ("app", "limit"))
    print(f"{name:9} {len(rows):3} recordings. App {app.mean():.2f} dB(A), limit {best.mean():.2f}. "
          f"1 dB or more {np.sum(app >= 1):3}, 3 dB or more {np.sum(app >= 3):3}. "
          f"Short of the limit by 1 dB+ {np.sum(best - app >= 1):3}, by 3 dB+ {np.sum(best - app >= 3):3}. "
          f"Louder by 0.5 dB+ {np.sum(app <= -0.5)}, stopped {sum(r['stopped'] for r in rows)}")


def score(path: Path) -> dict:
    noise = load(path)
    noise = noise[limit.FROM_SEC * RATE :] if noise.size > (limit.FROM_SEC + 12) * RATE else noise
    sounds.made_up_mac.WAYS = sounds.rehearse_live.WAYS = sounds.REAL_WAYS
    sounds.decide.predicted_knob = lambda model, hz: 1 + 0j if 90 <= hz <= 160 else None  # aimed at the mic
    count = (sounds.SECONDS + 60) * sounds.FS
    room = np.resize(sounds.resample_poly(noise, sounds.FS, RATE), count)
    room = room * sounds.LEVEL / room.std()
    ours, played, stopped = sounds.play(room)
    cut = slice(ours.size - SCORED_SEC * sounds.FS, ours.size)
    app, at_mic = scored(room[cut], room[cut] + ours[cut])
    return {"recording": path.stem, "app": round(app, 2), "at_mic": round(at_mic, 2), "tones": len(played),
            "stopped": int(stopped)}


def scored(before: np.ndarray, after: np.ndarray) -> tuple[float, float]:
    """dB(A) off the whole sound: with the yardstick's allowance for the head, and at the microphone as it is."""
    hz = np.fft.rfftfreq(before.size, 1.0 / sounds.FS)
    heard, left = (a_weight(hz) * np.abs(np.fft.rfft(x)) ** 2 for x in (before, after))
    at_mic = 10 * np.log10(heard.sum() / left.sum())
    head = 10.0 ** (-np.interp(hz, *zip(*limit.LEFT_BY_HEAD, strict=True)) / 10.0)
    edges = limit.SPEAKERS_HZ[0] * 2.0 ** (np.arange(0, 12) / 3.0)
    for low, high in zip(edges, edges[1:], strict=False):
        band = (hz >= low) & (hz < min(high, limit.SPEAKERS_HZ[1]))
        total = heard[band].sum()
        if total > 0.0:
            share = max(left[band].sum() / total, float(np.sum(head[band] * heard[band]) / total))
            left[band] = heard[band] * share
    return float(10 * np.log10(heard.sum() / left.sum())), float(at_mic)


if __name__ == "__main__":
    main()
