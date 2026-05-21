from __future__ import annotations

import numpy as np


def rms(audio: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(audio)) + 1e-12))


def duration_s(audio: np.ndarray, sample_rate: int) -> float:
    return float(len(audio) / sample_rate)


def spectral_centroid(audio: np.ndarray, sample_rate: int) -> float:
    spec = np.abs(np.fft.rfft(audio))
    freqs = np.fft.rfftfreq(len(audio), d=1 / sample_rate)
    denom = np.sum(spec) + 1e-9
    return float(np.sum(freqs * spec) / denom)


def summarize_source(audio: np.ndarray, sample_rate: int) -> dict:
    return {
        "rms": rms(audio),
        "duration_s": duration_s(audio, sample_rate),
        "spectral_centroid": spectral_centroid(audio, sample_rate),
    }
