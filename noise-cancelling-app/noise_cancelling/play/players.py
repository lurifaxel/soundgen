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
        self.ramp = False  # for `stream_live`: changes are spread over a block, phases count from sample 0
        self.reached = [0j] * count  # where each ramp has got to
        self.sent: list[tuple[int, list[complex]]] = []  # (sample number, commands) at the end of each block
        self.burst = np.zeros(0)  # a short sound to add once, for timing
        self.burst_at: int | None = None  # the sample number it started on
        self.pilots: list[tuple[float, float]] = []  # (pitch, amplitude) of faint tones for keeping time
        self._lock = threading.Lock()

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
            if self.ramp:
                return self._render_ramped(frames)
            signal = np.zeros((frames, 2))
            steps = np.arange(frames)
            for i, (frequency_hz, amplitude, phase_rad) in enumerate(self.tones):
                step = 2.0 * math.pi * frequency_hz / self.sample_rate
                wave = amplitude * np.exp(1j * (phase_rad + self.carried[i] + step * steps))
                signal += np.imag(np.multiply.outer(wave, self.balances[i]))
                self.carried[i] = (self.carried[i] + step * frames) % (2.0 * math.pi)
            self.sample_index += frames
            return np.clip(signal, -1.0, 1.0)

    def play_once(self, samples: np.ndarray) -> None:
        """Add this sound, from the next block on."""
        with self._lock:
            self.burst, self.burst_at = np.asarray(samples, dtype=float), None

    def _render_ramped(self, frames: int) -> np.ndarray:
        signal = np.zeros(frames)
        numbers = self.sample_index + np.arange(frames)
        fraction = np.arange(1, frames + 1) / frames
        for i, (frequency_hz, amplitude, phase_rad) in enumerate(self.tones):
            wanted = amplitude * complex(math.cos(phase_rad), math.sin(phase_rad))
            command = self.reached[i] + (wanted - self.reached[i]) * fraction
            signal += np.imag(command * np.exp(2j * math.pi * frequency_hz / self.sample_rate * numbers))
            self.reached[i] = wanted
        for frequency_hz, amplitude in self.pilots:
            signal += amplitude * np.sin(2 * math.pi * frequency_hz / self.sample_rate * numbers)
        if len(self.burst):
            if self.burst_at is None:
                self.burst_at = self.sample_index
            part, self.burst = self.burst[:frames], self.burst[frames:]
            signal[: len(part)] += part
        self.sample_index += frames
        self.sent.append((self.sample_index, list(self.reached)))
        del self.sent[:-2000]
        return np.clip(np.column_stack([signal, signal]), -1.0, 1.0)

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
