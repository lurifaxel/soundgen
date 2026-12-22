"""Judge the result from the phone's raw audio and from the controller's history."""

from __future__ import annotations

import math

import numpy as np


def analyse(audio: np.ndarray, rate: int, frequencies: list[float]) -> dict:
    """Level of each tone, and of everything from 50 to 2000 Hz, as medians over 1 s windows."""
    window = np.hanning(rate)
    starts = range(0, audio.size - rate + 1, rate // 2)
    tones = [_tone_level(audio, rate, f, window, starts) for f in frequencies]
    band = [_band_level(audio[i : i + rate] * window, window, rate) for i in starts]
    return {"tone_dbfs": tones, "band_dbfs": float(np.median(band))}


def locked_after(history: list[dict], count: int, reduction_db: float = 15.0) -> float | None:
    """Seconds until every tone first read at least `reduction_db` down."""
    for entry in history:
        tones = entry.get("tones") or []
        if count and len(tones) == count and all((t["reduction_db"] or 0.0) >= reduction_db for t in tones):
            return entry["t"]
    return None


def _tone_level(audio, rate: int, frequency_hz: float, window, starts) -> float:
    carrier = np.exp(-2j * math.pi * frequency_hz * np.arange(rate) / rate) * window
    levels = [20 * math.log10(abs(2 * np.dot(audio[i : i + rate], carrier)) / window.sum() + 1e-12) for i in starts]
    return float(np.median(levels))


def _band_level(windowed, window, rate: int) -> float:
    power = np.abs(np.fft.rfft(windowed)) ** 2
    return 10 * math.log10(2 * power[50:2001].sum() / (window**2).sum() / rate + 1e-20)
