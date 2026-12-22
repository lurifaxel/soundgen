"""A reading of one tone: its level and phase, on the phone's clock.

A tone ``A cos(2 pi f n / sr + phi)`` is written ``A e^{j phi}``, where ``n`` counts
samples on one continuous clock (the phone's microphone). Readings taken at different
times are then comparable, and any leftover rotation is clock drift.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class Measurement:
    phasor: complex
    time_sec: float  # centre of the window, on the microphone's sample clock
    clock_id: str = ""


def bank_measurements(telemetry: dict[str, Any] | None, count: int) -> tuple[list[Measurement], float, float] | None:
    """One reading per tone from the phone's tone bank, plus the window's start and end."""
    if not isinstance(telemetry, dict) or len(telemetry.get("tones") or []) != count:
        return None
    shared = {k: v for k, v in telemetry.items() if k != "tones"}
    readings = [measurement_from_telemetry({**shared, **tone}) for tone in telemetry["tones"]]
    if not count or any(reading is None for reading in readings):
        return None
    half = float(telemetry["window_sec"]) / 2.0
    return readings, readings[0].time_sec - half, readings[0].time_sec + half


def measurement_from_telemetry(telemetry: dict[str, Any] | None) -> Measurement | None:
    """Read the phone's telemetry for one tone. Returns None without a shared clock."""
    if not isinstance(telemetry, dict):
        return None
    keys = ("reference_phase_deg", "magnitude_dbfs", "window_start_sample", "window_sample_rate_hz", "window_sec")
    if any(not isinstance(telemetry.get(key), (int, float)) for key in keys):
        return None
    sample_rate = float(telemetry["window_sample_rate_hz"])
    if sample_rate <= 0:
        return None
    return Measurement(
        phasor=cmath.rect(10.0 ** (telemetry["magnitude_dbfs"] / 20.0), math.radians(telemetry["reference_phase_deg"])),
        time_sec=telemetry["window_start_sample"] / sample_rate + telemetry["window_sec"] / 2.0,
        clock_id=str(telemetry.get("sample_clock_id", "")),
    )


def demodulate(samples: np.ndarray, sample_rate: int, frequency_hz: float, start_sample: int = 0) -> complex:
    """Return the tone's phasor, with phase referred to sample 0 of the clock."""
    samples = np.asarray(samples, dtype=np.float64)
    window = np.hanning(samples.size)
    n = start_sample + np.arange(samples.size)
    carrier = np.exp(-2j * math.pi * frequency_hz * n / sample_rate)
    return complex(2.0 * np.sum((samples - samples.mean()) * window * carrier) / np.sum(window))
