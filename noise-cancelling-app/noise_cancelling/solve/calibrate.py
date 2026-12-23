"""Measure the anti speaker's path at many frequencies before cancelling ("reuse" mode).

The tones are played eight at a time, each in both phases, so a steady noise already in
the room cancels out of the result.
"""

from __future__ import annotations

import cmath
import math
import time

import numpy as np

from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.path_model import PathModel, calibration_frequencies

AMPLITUDE = 0.01
SETTLE_SEC = 0.8
READINGS_PER_SIDE = 3


def calibrate(phone, anti: ToneSet) -> PathModel:
    grid = calibration_frequencies()
    batches = [grid[i :: len(grid) // 8 + 1] for i in range(len(grid) // 8 + 1)]
    _line_up_clocks(phone, anti, batches[0])

    frequencies, paths, times, clocks = [], [], [], set()
    for batch in batches:
        values, at, clock = _measure(phone, anti, batch)
        frequencies += batch
        paths += list(values)
        times += [at] * len(batch)
        clocks.add(clock)
    again, later, clock = _measure(phone, anti, batches[0])
    clocks.add(clock)
    if len(clocks) != 1:
        raise RuntimeError("the phone microphone restarted during calibration")

    drift = _clock_drift(batches[0], paths[: len(batches[0])], again, later - times[0])
    _silence(anti)
    return PathModel(frequencies, paths, times, drift, clocks.pop())


def _line_up_clocks(phone, anti: ToneSet, frequencies: list[float]) -> None:
    """Line the player's clock up with the phone's, to within the audio delay."""
    phone.listen_for(frequencies)
    bank, start = wait_for_reading(phone, frequencies)
    anti.origin_sec += start + bank["window_sec"] - anti.clock_sec()


def _measure(phone, anti: ToneSet, frequencies: list[float]) -> tuple[np.ndarray, float, str]:
    """The path at each frequency, when it was measured, and on which phone clock."""
    phone.listen_for(frequencies)
    _silence(anti)
    for i, f in enumerate(frequencies):
        anti.align(i, f)
    plus, t1, clock = _play_and_read(phone, anti, frequencies, phase_rad=0.0)
    minus, t2, clock2 = _play_and_read(phone, anti, frequencies, phase_rad=math.pi)
    if clock != clock2:
        raise RuntimeError("the phone microphone restarted during calibration")
    return (plus - minus) / (2 * AMPLITUDE), (t1 + t2) / 2, clock


def _play_and_read(phone, anti: ToneSet, frequencies: list[float], *, phase_rad: float):
    """Average a few readings of the tones once they can be heard."""
    for i, f in enumerate(frequencies):
        anti.set(i, f, AMPLITUDE, phase_rad)
    bank, start = wait_for_reading(phone, frequencies)
    start = wait_for_reading(phone, frequencies, start + bank["window_sec"] + SETTLE_SEC)[1]
    seen = []
    for _ in range(READINGS_PER_SIDE):
        bank, start = wait_for_reading(phone, frequencies, start + 0.1 if seen else start)
        seen.append([_phasor(tone) for tone in bank["tones"]])
    return np.mean(seen, axis=0), start + bank["window_sec"] / 2, bank["sample_clock_id"]


def wait_for_reading(phone, frequencies: list[float], after_sec: float | None = None) -> tuple[dict, float]:
    """Wait for a reading of these frequencies whose window starts late enough."""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        bank = phone.tone_bank()
        if bank and [t["target_frequency_hz"] for t in bank["tones"]] == frequencies:
            start = bank["window_start_sample"] / bank["window_sample_rate_hz"]
            if after_sec is None or start >= after_sec:
                return bank, start
        time.sleep(0.03)
    raise RuntimeError("no calibration reading from the phone")


def _phasor(tone: dict) -> complex:
    return 10 ** (tone["magnitude_dbfs"] / 20) * cmath.exp(1j * math.radians(tone["reference_phase_deg"]))


def _clock_drift(frequencies: list[float], first: list[complex], again: np.ndarray, elapsed_sec: float) -> float:
    """How far the first batch has turned since tells how fast the two clocks drift apart."""
    f = np.array(frequencies)
    turned = np.angle(again * np.conj(first))
    weight = np.abs(again) * f
    return float(np.sum(weight * turned / f) / np.sum(weight) / (2 * math.pi * elapsed_sec))


def _silence(anti: ToneSet) -> None:
    for i in range(anti.count):
        anti.set(i, 0.0, 0.0)
