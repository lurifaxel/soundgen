"""Quiet a noise at both ears by predicting its waveform from the MacBook microphone. Start at `design`.

The other way (`ear_follow.py` and its kin) follows single tones. Here the noise the MacBook hears, less what it
hears of its own speakers, is run through one long filter per speaker. `design` solves for the filters that leave
the least at both ears as heard, `Canceller` runs them block by block and mutes when the microphone gets louder
than it should. Everything is at `RATE`; delays of the sound system are inside the measured paths.
Tried in simulation only: `simulate_predict_ears.py`.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

import numpy as np
from scipy import signal

RATE = 4_000
TAPS = 600  # of each speaker's filter: 0.15 s of the past
PATH = 600  # of each measured path: the sound system's round trip and the room after it
LEAD = 16  # samples by which an ear may hear the noise before the microphone does
CAUTION = 0.1  # how much the speakers' sound at the microphone is held back: more is safer and quieter by less
LEVEL = 0.01  # how much the size of what is played is held back
EDGE_HZ = 550.0  # nothing is meant to be played above this: the paths are not known well enough there
PEAK = 0.2  # of full scale, at either speaker, whatever the filters ask for
FADE_SEC = 2.0
LOUDER = 1.6  # the microphone this much louder than expected mutes
JUDGED_SEC = 0.25
AS_HEARD = signal.zpk2sos(*signal.bilinear_zpk(
    [0, 0, 0, 0], -2 * np.pi * np.array([20.6, 20.6, 107.7, 737.9, 12194.0, 12194.0]),
    (2 * np.pi * 12194.0) ** 2 * 10 ** 0.1, RATE))  # A-weighting
ABOVE = signal.butter(4, EDGE_HZ, "highpass", fs=RATE, output="sos")
BAND = signal.butter(4, [40, 1200], "bandpass", fs=RATE, output="sos")


@dataclass(frozen=True)
class Paths:
    """What a calibration found. Ears are (left, right), speakers are (left, right)."""

    noise: np.ndarray  # ear × PATH: from the microphone's noise to each ear's, `LEAD` samples early
    ears: np.ndarray  # ear × speaker × PATH
    mac: np.ndarray  # speaker × PATH: from each speaker to the microphone


def design(x: np.ndarray, paths: Paths, caution: float = CAUTION) -> tuple[np.ndarray, float]:
    """The filters (speaker × TAPS) for a noise like `x`, and the loudest the microphone should then get."""
    n = x.size
    size = 1 << int(np.ceil(np.log2(2 * n + 2 * PATH)))
    wanted = [signal.sosfilt(AS_HEARD, signal.fftconvolve(x, g)[LEAD : LEAD + n]) for g in paths.noise]
    reached = [[signal.sosfilt(AS_HEARD, signal.fftconvolve(x, h)[:n]) for h in ear] for ear in paths.ears]
    spectra = np.array([[np.fft.rfft(r, size) for r in ear] for ear in reached])
    targets = np.array([np.fft.rfft(d, size) for d in wanted])
    energy = float(np.sum(x**2))
    at_mac = np.sqrt(energy) * np.array([np.fft.rfft(h, size) for h in paths.mac])  # alike at every pitch
    held = LEVEL * _correlation(x, size) + _correlation(signal.sosfilt(ABOVE, x), size)
    held *= float(np.sum(np.square(reached))) / 2 / max(energy, 1e-30)
    # Above EDGE_HZ the filters are also kept small where the noise is not: a feedback there would find its own pitch.
    click = signal.sosfilt(ABOVE, np.eye(1, size // 2)[0])
    held += caution * energy * _correlation(click, size)
    lags = np.arange(TAPS)[:, None] - np.arange(TAPS)[None, :]
    matrix, against = np.zeros((2 * TAPS, 2 * TAPS)), np.zeros(2 * TAPS)
    for s in (0, 1):
        rows = slice(s * TAPS, (s + 1) * TAPS)
        for t in (0, 1):
            both = np.sum(np.conj(spectra[:, s]) * spectra[:, t], axis=0) + caution * np.conj(at_mac[s]) * at_mac[t]
            matrix[rows, t * TAPS : (t + 1) * TAPS] = np.fft.irfft(both, size)[lags]  # negative lags wrap
        matrix[rows, rows] += held[np.abs(lags)]
        against[rows] = np.fft.irfft(np.sum(np.conj(spectra[:, s]) * targets, axis=0), size)[:TAPS]
    matrix[np.diag_indices_from(matrix)] += 1e-9 * np.trace(matrix) / len(matrix)
    filters = np.linalg.solve(matrix, -against).reshape(2, TAPS)
    own = sum(signal.fftconvolve(signal.fftconvolve(x, w)[:n], h)[:n] for w, h in zip(filters, paths.mac, strict=True))
    return filters, max(loudest(x), loudest(x + own))


def promised(x: np.ndarray, paths: Paths, filters: np.ndarray) -> list[float]:
    """dB quieter at each ear as heard, for the noise `x`, if the measured paths hold exactly."""
    played = [signal.fftconvolve(x, w)[: x.size] for w in filters]
    found = []
    for noise, ear in zip(paths.noise, paths.ears, strict=True):
        off = signal.fftconvolve(x, noise)[LEAD : LEAD + x.size]
        on = off + sum(signal.fftconvolve(u, h)[: x.size] for u, h in zip(played, ear, strict=True))
        heard = [np.sum(signal.sosfilt(AS_HEARD, y)[PATH + TAPS :] ** 2) for y in (off, on)]
        found.append(float(10 * np.log10(heard[0] / max(heard[1], 1e-30))))
    return found


def _correlation(x: np.ndarray, size: int) -> np.ndarray:
    return np.fft.irfft(np.abs(np.fft.rfft(x, size)) ** 2, size)[:TAPS]


def loudest(x: np.ndarray) -> float:
    """The loudest `JUDGED_SEC` of `x`, in the band the guard listens to."""
    heard = signal.sosfilt(BAND, x)
    size = int(JUDGED_SEC * RATE)
    pieces = [heard[i : i + size] for i in range(size, heard.size - size + 1, size // 2)] or [heard]
    return float(max(np.sqrt(np.mean(piece**2)) for piece in pieces))


class Canceller:
    """Runs the filters on the sound as it comes. `step` is for the audio callback."""

    def __init__(self, mac: np.ndarray) -> None:
        self.mac = mac
        self.filters = np.zeros((2, TAPS))
        self.on = False
        self.tripped = ""
        self.limit = np.inf
        self.gain = 0.0
        self.hat = np.zeros(2 * TAPS)  # the noise at the microphone without our own sound, latest last
        self.played = np.zeros((2, PATH))
        self.heard = np.zeros(int(JUDGED_SEC * RATE))  # the microphone itself, in the guard's band
        self._band = signal.sosfilt_zi(BAND) * 0.0
        self.lock = threading.Lock()

    def use(self, filters: np.ndarray, expected: float) -> None:
        with self.lock:
            self.filters, self.limit = filters, LOUDER * expected

    def switch(self, on: bool) -> None:
        self.on, self.tripped = on, ""

    def step(self, mic: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """A block from the microphone in; the block to play (samples × 2) and the noise without us out."""
        n = mic.size
        # What is played now cannot be back within this block: the sound system takes longer than that.
        own = sum(np.convolve(np.concatenate([u[n:], np.zeros(n)]), h)[PATH - n : PATH]
                  for u, h in zip(self.played, self.mac, strict=True))
        noise = mic - own
        self.hat = np.concatenate([self.hat[n:], noise])
        self._watch(mic)
        with self.lock:
            filters = self.filters
        wanted = np.stack([np.convolve(self.hat[-(TAPS + n - 1) :], w, "valid") for w in filters], axis=1)
        turn = n / (FADE_SEC * RATE)
        target = 1.0 if self.on and not self.tripped else 0.0
        step = np.clip(target - self.gain, -(1.0 if self.tripped else turn), turn)
        out = np.clip(wanted * (self.gain + step * np.arange(1, n + 1)[:, None] / n), -PEAK, PEAK)
        self.gain += float(step)
        self.played = np.concatenate([self.played[:, n:], out.T], axis=1)
        return out, noise

    def _watch(self, mic: np.ndarray) -> None:
        band, self._band = signal.sosfilt(BAND, mic, zi=self._band)
        self.heard = np.concatenate([self.heard[mic.size :], band])
        level = float(np.sqrt(np.mean(self.heard**2)))
        if self.gain > 0 and level > self.limit and not self.tripped:
            self.tripped = "the microphone got louder than the anti-noise should make it"
