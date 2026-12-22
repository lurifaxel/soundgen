"""Find the tones in a recording, play several sines, and read the phone's tone bank."""

from __future__ import annotations

import math
import threading
from typing import Any

import numpy as np

try:
    from .phasor_control import Measurement, measurement_from_telemetry
except ImportError:  # run as a script
    from phasor_control import Measurement, measurement_from_telemetry


def find_tones(
    samples: np.ndarray,
    sample_rate: int,
    *,
    max_tones: int = 5,
    low_hz: float = 60.0,
    high_hz: float = 1000.0,
    min_prominence_db: float = 20.0,
    max_below_strongest_db: float = 30.0,
    min_spacing_hz: float = 8.0,
) -> list[dict[str, float]]:
    """Return the steady tones that stand out from their surroundings, strongest first.

    Frequencies are interpolated between FFT bins. The controller needs them to within
    0.1 Hz, so use a few seconds of audio.
    """
    samples = np.asarray(samples, dtype=np.float64)
    samples = samples - samples.mean()
    window = np.hanning(samples.size)
    size = 4 * samples.size
    spectrum = np.abs(np.fft.rfft(samples * window, size)) * 2.0 / window.sum()
    db = 20.0 * np.log10(np.maximum(spectrum, 1e-12))
    bin_hz = sample_rate / size
    half = int(30.0 / bin_hz)
    found: list[dict[str, float]] = []
    first, last = max(1, int(low_hz / bin_hz)), min(db.size - 2, int(high_hz / bin_hz))
    for index in first + np.argsort(db[first:last])[::-1]:
        if len(found) >= max_tones:
            break
        if found and db[index] < found[0]["magnitude_dbfs"] - max_below_strongest_db:
            break
        if db[index] < db[index - 1] or db[index] < db[index + 1]:
            continue
        if any(abs(index * bin_hz - tone["frequency_hz"]) < min_spacing_hz for tone in found):
            continue
        prominence = db[index] - np.median(db[max(0, index - half) : index + half])
        if prominence < min_prominence_db:
            continue
        a, b, c = db[index - 1], db[index], db[index + 1]
        shift = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c != 0 else 0.0
        found.append(
            {
                "frequency_hz": float((index + shift) * bin_hz),
                "magnitude_dbfs": float(b),
                "prominence_db": float(prominence),
            }
        )
    return found


class ToneSet:
    """Output stream callback that plays a set of sines, each with continuous phase."""

    def __init__(self, sample_rate: int, count: int) -> None:
        self.sample_rate = sample_rate
        self.count = count
        self.tones = [(0.0, 0.0, 0.0)] * count  # frequency Hz, amplitude, phase rad
        self.carried = [0.0] * count
        self.sample_index = 0
        self.origin_sec = 0.0  # added to the played time, to line it up with the phone clock
        self._lock = threading.Lock()

    def set(self, index: int, frequency_hz: float, amplitude: float, phase_rad: float = 0.0) -> None:
        with self._lock:
            self.tones[index] = (float(frequency_hz), float(amplitude), float(phase_rad))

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

    def render(self, frames: int) -> np.ndarray:
        with self._lock:
            return self._render(frames)

    def _render(self, frames: int) -> np.ndarray:
        tones = list(self.tones)
        signal = np.zeros(frames)
        steps = np.arange(frames)
        for i, (frequency_hz, amplitude, phase_rad) in enumerate(tones):
            step = 2.0 * math.pi * frequency_hz / self.sample_rate
            signal += amplitude * np.sin(phase_rad + self.carried[i] + step * steps)
            self.carried[i] = (self.carried[i] + step * frames) % (2.0 * math.pi)
        self.sample_index += frames
        return np.clip(signal, -1.0, 1.0)

    def __call__(self, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        if status:
            print(f"audio callback status: {status}", flush=True)
        outdata[:] = self.render(frames)[:, None]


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


def bank_measurements(telemetry: dict[str, Any] | None, count: int) -> tuple[list[Measurement], float, float] | None:
    """One measurement per tone from the phone's tone bank, plus the window's start and end."""
    if not isinstance(telemetry, dict) or len(telemetry.get("tones") or []) != count:
        return None
    shared = {k: v for k, v in telemetry.items() if k != "tones"}
    readings = [measurement_from_telemetry({**shared, **tone}) for tone in telemetry["tones"]]
    if not count or any(reading is None for reading in readings):
        return None
    half = float(telemetry["window_sec"]) / 2.0
    return readings, readings[0].time_sec - half, readings[0].time_sec + half
