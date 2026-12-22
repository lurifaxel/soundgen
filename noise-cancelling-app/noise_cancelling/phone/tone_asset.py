"""A tone as a WAV file, for when the phone is the noise source."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile


def write_tone_asset(
    path: Path,
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
) -> Path:
    wave = generate_tone_wave(sample_rate, frequency_hz, amplitude, duration_sec)
    pcm16 = np.asarray(np.round(np.clip(wave, -1.0, 1.0) * 32767.0), dtype=np.int16)
    wavfile.write(path, int(sample_rate), pcm16)
    return path


def generate_tone_wave(
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
    *,
    fade_sec: float = 0.01,
) -> np.ndarray:
    n = max(1, int(round(float(duration_sec) * float(sample_rate))))
    t = np.arange(n, dtype=np.float64) / float(sample_rate)
    wave = np.sin(2.0 * np.pi * float(frequency_hz) * t)
    fade_n = min(max(1, int(round(float(fade_sec) * float(sample_rate)))), max(1, n // 2))
    envelope = np.ones(n, dtype=np.float64)
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float64)
    envelope[:fade_n] = ramp
    envelope[-fade_n:] = ramp[::-1]
    wave *= envelope
    peak = float(np.max(np.abs(wave)))
    if peak > 1e-12:
        wave /= peak
    wave *= float(np.clip(amplitude, 0.0, 1.0))
    return wave.astype(np.float32)
