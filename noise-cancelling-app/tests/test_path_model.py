"""Reusing a measured speaker path instead of probing each tone."""

import cmath
import math

import numpy as np
import pytest

from noise_cancelling.listen.readings import Measurement
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.controller import PhasorController
from noise_cancelling.solve.path_model import PathModel, calibration_frequencies

DELAY, DRIFT = 0.2371, -12e-6


def _path(frequency_hz: float, time_sec: float) -> complex:
    """A speaker with a smooth response, a delay, and a clock that drifts from the phone's."""
    response = 0.4 * (1 + 0.5j * math.sin(frequency_hz / 90.0))
    return response * cmath.exp(2j * math.pi * frequency_hz * (DRIFT * time_sec - DELAY))


def _model() -> PathModel:
    frequencies = calibration_frequencies()
    times = [5.0 + 0.3 * i for i in range(len(frequencies))]
    return PathModel(frequencies, [_path(f, t) for f, t in zip(frequencies, times, strict=False)], times, DRIFT, "a")


@pytest.mark.parametrize("frequency_hz", [83.0, 100.0, 217.4, 455.5, 640.0])
def test_path_is_interpolated_between_the_measured_frequencies(frequency_hz: float) -> None:
    predicted = _model().path(frequency_hz, 300.0)
    assert abs(predicted - _path(frequency_hz, 300.0)) < 0.05 * abs(_path(frequency_hz, 300.0))


def test_path_is_unknown_outside_the_measured_range() -> None:
    assert _model().path(900.0, 10.0) is None
    assert _model().for_tone(200.0)(10.0, 0.0, "another clock") is None


def _run(model: PathModel | None, true_path: complex, steps: int = 20) -> tuple[list[str], float]:
    controller = PhasorController(known_path=(lambda t, offset, clock: model) if model else None)
    source = cmath.rect(0.02, 1.0)
    reasons, residual = [], source
    for step in range(steps):
        command = controller.update(Measurement(residual, 1.0 + step))
        reasons.append(controller.reason)
        residual = source + true_path * cmath.rect(command.amplitude, command.phase_rad)
    return reasons, 20 * math.log10(abs(source) / max(abs(residual), 1e-9))


def test_a_known_path_cancels_without_a_probe() -> None:
    reasons, reduction = _run(0.5 + 0.1j, 0.5 + 0.1j, steps=7)
    assert "reused" in reasons and "probing" not in reasons
    assert reduction > 40


def test_a_wrong_known_path_falls_back_to_probing() -> None:
    reasons, reduction = _run(-2.5 + 0j, 0.5 + 0j, steps=40)  # far too far off to re-solve from
    assert "recalibrate" in reasons and "probing" in reasons
    assert reduction > 40


def test_aligned_oscillator_has_the_phase_of_one_running_since_time_zero() -> None:
    player = ToneSet(48_000, 1)
    player.render(12_345)
    player.align(0, 210.0)
    player.set(0, 210.0, 0.5, 0.0)
    expected = 0.5 * np.sin(2 * math.pi * 210.0 * (12_345 + np.arange(100)) / 48_000)
    assert np.allclose(player.render(100), expected[:, None])


def test_extra_delay_at_low_frequencies_is_still_interpolated() -> None:
    def resonant(f: float) -> complex:
        return cmath.exp(-2j * math.atan((f - 150.0) / 40.0)) * cmath.exp(-2j * math.pi * f * DELAY)

    frequencies = calibration_frequencies()
    model = PathModel(frequencies, [resonant(f) for f in frequencies], [0.0] * len(frequencies), 0.0, "a")
    for f in (101.0, 155.0, 333.0):
        assert abs(model.path(f, 0.0) - resonant(f)) < 0.08


def test_an_approximate_known_path_is_corrected_from_its_first_response() -> None:
    reasons, reduction = _run(1.0 + 0.45j, 0.5 + 0j, steps=8)  # twice the size and 24 degrees off
    assert "refined" in reasons and "probing" not in reasons
    assert reduction > 40
