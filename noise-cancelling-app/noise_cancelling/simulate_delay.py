"""What a shorter delay could give on the recorded hums, at best. Start at `main`.

    python -m noise_cancelling.simulate_delay

The main tone of each recording is read in windows and guessed ahead by linear prediction (or just held), and
the guess is taken from the recording. No speakers, room or second microphone: an upper bound for any loop
with that delay, the Mac's microphone included. The score is A-weighted, on the whole sound.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from noise_cancelling.simulate_live import _decibels

SOUNDS = Path(__file__).resolve().parents[1] / "sounds"
R, HOP = 8000, 160  # 20 ms
def load(path: Path) -> np.ndarray:
    rate, x = wavfile.read(path)
    x = (x if x.ndim == 1 else x[:, 0]).astype(float)
    x = resample_poly(x, R, rate)
    return np.tile(x, int(np.ceil(90 * R / len(x))))[: 90 * R]


def _predict(N: np.ndarray, ahead: int, order: int) -> np.ndarray:
    """Each reading guessed from those `ahead` steps back and earlier, fitted on the last 30 s."""
    sp = 5  # predictor taps 0.1 s apart
    pred = np.zeros_like(N)
    coef = None
    for i in range(len(N)):
        j = i - ahead
        if j < sp * order + 100:
            continue
        if coef is None or i % 25 == 0:
            ks = np.arange(max(sp * order + ahead, j - 1500), j + 1, 3)
            A = np.stack([N[ks - ahead - sp * m] for m in range(order)], 1)
            b = N[ks]
            lam = 1e-3 * np.mean(abs(b) ** 2) * len(b)
            coef = np.linalg.solve(A.conj().T @ A + lam * np.eye(order), A.conj().T @ b)
        pred[i] = N[[j - sp * m for m in range(order)]] @ coef
    return pred


def study(x: np.ndarray, hz: float, window: float, to_sound: float, order: int) -> float:
    """dB(A) quieter with a reading `window` long that is heard `to_sound` s after it ends. Order 0 holds it."""
    n = np.arange(len(x))
    carrier = np.exp(-2j * np.pi * hz * n / R)
    w = np.hanning(int(window * R))
    ends = np.arange(len(w), len(x), HOP)
    N = np.array([2 * np.sum(x[e - len(w) : e] * w * carrier[e - len(w) : e]) / w.sum() for e in ends])
    middle = (ends - len(w) / 2) / R
    ahead = int(round((to_sound + window / 2) / 0.02))
    if order:
        pred = _predict(N, ahead, order)
    else:
        pred = np.zeros_like(N)
        pred[ahead:] = N[:-ahead]
    env = np.interp(n / R, middle, pred.real) + 1j * np.interp(n / R, middle, pred.imag)
    y = x - np.real(env * np.conj(carrier))
    return _decibels(x[30 * R :], y[30 * R :])


def main() -> None:
    for name, hz in (("fridge-hum-195Hz", 195.3), ("freezer-buzz-196Hz", 196.32), ("transformer-120Hz", 119.96)):
        x = load(SOUNDS / f"{name}.wav")
        print(name)
        for window in (0.2, 0.4):
            for to_sound in (0.0, 0.1, 0.26, 0.4, 0.6, 1.0):
                best = max(study(x, hz, window, to_sound, order) for order in (3, 6, 10))
                print(f"  window {window} s, heard {to_sound:4.2f} s after: held "
                      f"{study(x, hz, window, to_sound, 0):5.1f}  predicted {best:5.1f} dB(A)", flush=True)


if __name__ == "__main__":
    main()
