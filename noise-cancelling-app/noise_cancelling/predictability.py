"""How much quieter could a recorded noise get at best, for a given delay? Plays nothing. Start at `reducible_db`.

    python -m noise_cancelling.predictability recording.wav [more.wav ...]

Anti-noise has to be ready one round trip ahead. This fits the best linear prediction that far ahead to the
first half of a recording and says how much of the second half it takes away, weighed as ears weigh it and
only above 90 Hz, where the Mac's speakers play. It is a ceiling: it takes the microphone for the ear, and
speakers, rooms and a moving head are left out.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.linalg import solve_toeplitz

RATE = 4000  # enough for what two speakers can cancel
SPEAKERS_FROM_HZ = 90.0
ORDER = 1200  # samples of the past used, 0.3 s
DELAYS_MS = (200.0, 50.0, 20.0, 10.0)


def as_heard(samples: np.ndarray, rate: int) -> np.ndarray:
    """At `RATE`, without what the speakers cannot reach, and weighed as ears weigh it."""
    x = signal.resample_poly(np.asarray(samples, dtype=float), RATE, rate)
    x = signal.sosfilt(signal.butter(4, SPEAKERS_FROM_HZ, "highpass", fs=RATE, output="sos"), x)
    poles = -2 * np.pi * np.array([20.6, 20.6, 107.7, 737.9, 12194.0, 12194.0])
    zeros, gain = [0, 0, 0, 0], (2 * np.pi * 12194.0) ** 2 * 10 ** (2.0 / 20)
    x = signal.sosfilt(signal.zpk2sos(*signal.bilinear_zpk(zeros, poles, gain, RATE)), x)
    return x[RATE:]  # the filters have settled


def reducible_db(x: np.ndarray, delay_ms: float) -> float:
    """Decibels the best prediction `delay_ms` ahead takes from the second half, fitted to the first."""
    ahead = max(1, round(delay_ms * RATE / 1000))
    train, test = x[: len(x) // 2], x[len(x) // 2:]
    size = 2 * len(train)
    spectrum = np.fft.rfft(train, size)
    around = np.fft.irfft(spectrum * np.conj(spectrum), size)[: ahead + ORDER] / len(train)
    first = around[:ORDER].copy()
    first[0] *= 1.001  # so that a noise of bare tones can still be solved
    weights = solve_toeplitz(first, around[ahead:])
    predicted = signal.fftconvolve(test, weights)[: len(test)]  # from the past up to each sample
    left = test[ORDER + ahead:] - predicted[ORDER:-ahead]
    return float(10 * np.log10(np.sum(test[ORDER + ahead:] ** 2) / max(np.sum(left**2), 1e-30)))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", type=Path, nargs="+")
    print("at most this many dB quieter, by delay")
    print("".join(f"{ms:7.0f} ms" for ms in DELAYS_MS))
    for path in parser.parse_args(argv).recordings:
        rate, data = wavfile.read(path)
        x = as_heard(data if data.ndim == 1 else data[:, 0], rate)
        print("".join(f"{reducible_db(x, ms):10.1f}" for ms in DELAYS_MS), path)


if __name__ == "__main__":
    main()
