"""Audio callbacks: several sines with continuous phase, or a recording on a loop."""

from __future__ import annotations

import math
import threading
from typing import Any

import numpy as np


class ToneSet:
    """Output stream callback that plays a set of sines, each with continuous phase.

    Both speakers play the same thing unless a tone is given its own balance.
    """

    def __init__(self, sample_rate: int, count: int) -> None:
        self.sample_rate = sample_rate
        self.count = count
        self.tones = [(0.0, 0.0, 0.0)] * count  # frequency Hz, amplitude, phase rad
        self.carried = [0.0] * count
        self.balances = [(1 + 0j, 1 + 0j)] * count  # left, right
        self.sample_index = 0
        self.origin_sec = 0.0  # added to the played time, to line it up with the phone clock
        self._old: tuple | None = None  # what is being faded from: tones, phases, balances
        self._fade = (0, 0)  # samples done, and in all
        self._lock = threading.RLock()

    def __call__(self, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        if status:
            print(f"audio callback status: {status}", flush=True)
        outdata[:] = self.render(frames)

    def set(self, index: int, frequency_hz: float, amplitude: float, phase_rad: float = 0.0) -> None:
        with self._lock:
            self.tones[index] = (float(frequency_hz), float(amplitude), float(phase_rad))

    def set_balance(self, index: int, left: complex, right: complex) -> None:
        """How each speaker plays one tone: the size scales it, the angle advances its phase."""
        with self._lock:
            self.balances[index] = (complex(left), complex(right))

    def render(self, frames: int) -> np.ndarray:
        """The next block of audio: one column per speaker, left first."""
        with self._lock:
            signal = self._sines(frames, self.tones, self.carried, self.balances)
            if self._old is not None:
                done, length = self._fade
                new = np.minimum((done + np.arange(1, frames + 1)) / length, 1.0)[:, None]
                signal = new * signal + (1.0 - new) * self._sines(frames, *self._old)
                self._fade = (done + frames, length)
                if done + frames >= length:
                    self._old = None
            self.sample_index += frames
            return np.clip(signal, -1.0, 1.0)

    def _sines(self, frames: int, tones: list, carried: list, balances: list) -> np.ndarray:
        """The sum of the sines, moving `carried` on."""
        signal = np.zeros((frames, 2))
        steps = np.arange(frames)
        for i, (frequency_hz, amplitude, phase_rad) in enumerate(tones):
            step = 2.0 * math.pi * frequency_hz / self.sample_rate
            wave = amplitude * np.exp(1j * (phase_rad + carried[i] + step * steps))
            signal += np.imag(np.multiply.outer(wave, balances[i]))
            carried[i] = (carried[i] + step * frames) % (2.0 * math.pi)
        return signal

    def glide(self, seconds: float) -> None:
        """Fade from what plays now to what is set next, instead of jumping there, which is heard as a click."""
        with self._lock:
            self._old = (list(self.tones), list(self.carried), list(self.balances))
            self._fade = (0, max(1, int(seconds * self.sample_rate)))

    def together(self) -> threading.RLock:
        """Held while several tones are changed, so that no block is rendered from half of a change.

        A new pitch and the balance that goes with it make sense only together: one without the other is heard as
        a click.
        """
        return self._lock

    def clock_sec(self) -> float:
        return self.sample_index / self.sample_rate + self.origin_sec

    def align(self, index: int, frequency_hz: float) -> None:
        """Restart a slot's oscillator as if it had run at this frequency since time zero.

        That makes its phase predictable from a path measured earlier.
        """
        with self._lock:
            self.carried[index] = (2.0 * math.pi * frequency_hz * self.clock_sec()) % (2.0 * math.pi)
            _, amplitude, phase_rad = self.tones[index]
            self.tones[index] = (float(frequency_hz), amplitude, phase_rad)


class LoopSource:
    """Output stream callback that repeats a recorded noise."""

    def __init__(self, samples: np.ndarray, sample_rate: int) -> None:
        self.sample_rate = sample_rate
        self.samples = np.asarray(samples, dtype=np.float32)
        self.position = 0
        self.gain = 1.0

    def __call__(self, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        index = (self.position + np.arange(frames)) % self.samples.size
        self.position = (self.position + frames) % self.samples.size
        outdata[:] = np.clip(self.gain * self.samples[index], -1.0, 1.0)[:, None]
