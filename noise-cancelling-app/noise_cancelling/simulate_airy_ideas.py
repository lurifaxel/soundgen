"""Two ways round the delay for airy noise: a learning predictor, and only the low part. Plays nothing.

    python -m noise_cancelling.simulate_airy_ideas folder_of_recordings

Both are ceilings: the microphone is taken for the ear, with no speaker or room. Each predictor learns from
the first half of a recording and is scored on the second.

- learning: a small neural network against the linear predictor, both seeing the same past. Start at `network`.
- low part: the linear predictor on the sound from 90 Hz up to 200 and 500 Hz, in plain dB, not weighed as ears do.
"""

from __future__ import annotations

import argparse
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one recording per core, set before numpy loads

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

from noise_cancelling.predictability import RATE, as_heard, reducible_db
from noise_cancelling.simulate_prediction import load

AIRY = "124284 124285 339980 344713 432712 515859 524286 540305 754556 870769".split()  # see score_hums
AHEAD_MS = (1.0, 3.0, 10.0, 42.0, 114.0)
PAST = 256  # samples the network and its linear rival see: 64 ms
HIDDEN = 64
STEPS, BATCH = 3000, 256
BANDS_HZ = (200.0, 500.0)
LOW_HZ = 90.0  # below it the Mac's speakers give little


def windows(x: np.ndarray, ahead: int) -> tuple[np.ndarray, np.ndarray]:
    """Each stretch of `PAST` samples, and the sample `ahead` after its end."""
    past = np.lib.stride_tricks.sliding_window_view(x, PAST)[: len(x) - PAST - ahead + 1]
    return past, x[PAST + ahead - 1 :]


def network(x: np.ndarray, ahead: int, seed: int = 0) -> float:
    """Decibels taken from the second half by the linear predictor plus a network trained on what it leaves.

    The network starts at nothing, so what it adds over the linear one is what learning found beyond it. The
    last fifth of the first half picks when to stop.
    """
    half = len(x) // 2
    scale = np.std(x[:half])
    past, later = windows(x[:half] / scale, ahead)
    held = len(later) // 5
    weights = np.linalg.lstsq(past[:-held].T @ past[:-held] + 1e-3 * np.eye(PAST), past[:-held].T @ later[:-held],
                              rcond=None)[0]
    left = later - past @ weights
    rng = np.random.default_rng(seed)
    w1, b1 = rng.normal(size=(PAST, HIDDEN)) / np.sqrt(PAST), np.zeros(HIDDEN)
    w2, b2 = np.zeros(HIDDEN), np.zeros(1)
    params = [w1, b1, w2, b2]
    moments = [[np.zeros_like(p), np.zeros_like(p)] for p in params]
    best, chosen = np.mean(left[-held:] ** 2), None
    for step in range(1, STEPS + 1):
        pick = rng.integers(0, len(later) - held - PAST, BATCH)
        seen, want = past[pick], left[pick]
        hidden = np.tanh(seen @ w1 + b1)
        error = (hidden @ w2 + b2 - want) / BATCH
        back = np.outer(error, w2) * (1 - hidden**2)
        grads = [seen.T @ back + 1e-4 * w1, back.sum(axis=0), hidden.T @ error + 1e-4 * w2, error.sum(keepdims=True)]
        for p, g, (m, v) in zip(params, grads, moments, strict=True):
            m += 0.1 * (g - m)
            v += 0.001 * (g**2 - v)
            p -= 1e-3 * (m / (1 - 0.9**step)) / (np.sqrt(v / (1 - 0.999**step)) + 1e-8)
        if step % 250 == 0:
            check = left[-held:] - (np.tanh(past[-held:] @ w1 + b1) @ w2 + b2)
            if np.mean(check**2) < best:
                best, chosen = np.mean(check**2), [p.copy() for p in params]
    past, later = windows(x[half:] / scale, ahead)
    guess = past @ weights
    linear = 10 * np.log10(np.sum(later**2) / np.sum((later - guess) ** 2))
    if chosen is not None:
        w1, b1, w2, b2 = chosen
        guess = guess + np.tanh(past @ w1 + b1) @ w2 + b2
    return float(linear), float(10 * np.log10(np.sum(later**2) / np.sum((later - guess) ** 2)))


def low_part(samples: np.ndarray, rate: int, top_hz: float) -> np.ndarray:
    """The recording between `LOW_HZ` and `top_hz`, at the predictor's rate, not weighed."""
    x = signal.resample_poly(samples, RATE, rate)
    return signal.sosfilt(signal.butter(8, (LOW_HZ, top_hz), "bandpass", fs=RATE, output="sos"), x)[RATE:]


def one(path: Path) -> tuple[str, list, list]:
    samples, rate = load(path)
    x = as_heard(samples, rate)
    learned = [network(x, max(1, round(ms * RATE / 1000))) for ms in AHEAD_MS]
    low = [[max(reducible_db(low_part(samples, rate, top), ms), 0.0) for ms in AHEAD_MS] for top in BANDS_HZ]
    return path.stem, learned, low


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    paths = [parser.parse_args(argv).folder / f"{name}.mp3" for name in AIRY]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(one, paths))
    head = "".join(f"{ms:>8g} ms" for ms in AHEAD_MS)
    for title, pick in (("linear, 64 ms of past", lambda r: [v[0] for v in r[1]]),
                        ("linear plus network", lambda r: [v[1] for v in r[1]]),
                        *((f"{LOW_HZ:g} to {top:g} Hz, plain dB", lambda r, i=i: r[2][i])
                          for i, top in enumerate(BANDS_HZ))):
        print(f"\n{title}\n{'recording':12}{head}")
        table = np.array([pick(row) for row in rows])
        for row, values in zip(rows, table, strict=True):
            print(f"{row[0]:12}" + "".join(f"{v + 0.0:11.1f}" for v in values))
        print(f"{'median':12}" + "".join(f"{v + 0.0:11.1f}" for v in np.median(table, axis=0)))


if __name__ == "__main__":
    main()
