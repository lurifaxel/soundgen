"""Which steady tones are in a recording?"""

from __future__ import annotations

import math

import numpy as np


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
    db, bin_hz = _spectrum_db(samples, sample_rate)
    surroundings = int(30.0 / bin_hz)
    first, last = max(1, int(low_hz / bin_hz)), min(db.size - 2, int(high_hz / bin_hz))
    found: list[dict[str, float]] = []
    for index in first + np.argsort(db[first:last])[::-1]:  # loudest first
        if len(found) >= max_tones:
            break
        if found and db[index] < found[0]["magnitude_dbfs"] - max_below_strongest_db:
            break
        if not _is_peak(db, index) or _is_near(found, index * bin_hz, min_spacing_hz):
            continue
        prominence = db[index] - np.median(db[max(0, index - surroundings) : index + surroundings])
        if prominence >= min_prominence_db:
            found.append(_tone_at(db, index, bin_hz, prominence))
    return found


def a_weighting_db(frequency_hz: float) -> float:
    """How much louder or softer than at 1 kHz a level at this pitch sounds (the A curve, IEC 61672)."""
    squared = frequency_hz**2
    gain = 12194.0**2 * squared**2 / ((squared + 20.6**2) * (squared + 12194.0**2)
                                      * math.sqrt((squared + 107.7**2) * (squared + 737.9**2)))
    return 20.0 * math.log10(gain) + 2.0


def heard_tones(tones: list[dict[str, float]], most_hz: float) -> tuple[list[dict[str, float]], float]:
    """`tones` with `heard_db` added, the one to cancel first: the loudest to ears among those up to `most_hz`.
    And the share of what ears hear of all these tones that the others make."""
    weighed = [{**one, "heard_db": one["magnitude_dbfs"] + a_weighting_db(one["frequency_hz"])} for one in tones]
    weighed.sort(key=lambda one: (one["frequency_hz"] <= most_hz, one["heard_db"]), reverse=True)
    powers = [10.0 ** (one["heard_db"] / 10.0) for one in weighed]
    return weighed, 1.0 - powers[0] / sum(powers)


def _spectrum_db(samples: np.ndarray, sample_rate: int) -> tuple[np.ndarray, float]:
    """The level at every frequency, and the spacing between them."""
    samples = np.asarray(samples, dtype=np.float64)
    samples = samples - samples.mean()
    window = np.hanning(samples.size)
    size = 4 * samples.size
    spectrum = np.abs(np.fft.rfft(samples * window, size)) * 2.0 / window.sum()
    return 20.0 * np.log10(np.maximum(spectrum, 1e-12)), sample_rate / size


def _is_peak(db: np.ndarray, index: int) -> bool:
    return db[index] >= db[index - 1] and db[index] >= db[index + 1]


def _is_near(found: list[dict[str, float]], frequency_hz: float, spacing_hz: float) -> bool:
    return any(abs(frequency_hz - tone["frequency_hz"]) < spacing_hz for tone in found)


def _tone_at(db: np.ndarray, index: int, bin_hz: float, prominence_db: float) -> dict[str, float]:
    a, b, c = db[index - 1], db[index], db[index + 1]
    curve = a - 2 * b + c
    shift = 0.5 * (a - c) / curve if curve != 0 else 0.0  # fit a parabola to the peak
    return {
        "frequency_hz": float((index + shift) * bin_hz),
        "magnitude_dbfs": float(b),
        "prominence_db": float(prominence_db),
    }
