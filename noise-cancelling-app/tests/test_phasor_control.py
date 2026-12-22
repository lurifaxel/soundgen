import cmath
import math

import numpy as np
import pytest

from noise_cancelling.listen.readings import Measurement, demodulate, measurement_from_telemetry
from noise_cancelling.simulate import LoopConfig, run_loop
from noise_cancelling.solve.controller import PhasorController


def _median_over_seeds(**changes) -> float:
    results = [run_loop(LoopConfig(seed=seed, duration_sec=120.0, **changes)) for seed in range(10)]
    return float(np.median([r["median_reduction_db"] for r in results]))


def test_demodulate_gives_the_same_phasor_from_any_window() -> None:
    sample_rate = 8_000
    signal = 0.3 * np.cos(2 * math.pi * 180.0 * np.arange(32_000) / sample_rate + 0.7)

    for start in (0, 1_234, 17_001):
        phasor = demodulate(signal[start : start + 8_000], sample_rate, 180.0, start)
        assert abs(phasor) == pytest.approx(0.3, rel=1e-3)
        assert cmath.phase(phasor) == pytest.approx(0.7, abs=1e-3)


@pytest.mark.parametrize("path_phase_deg", [0.0, 95.0, 180.0, -100.0])
def test_cancels_whatever_the_speaker_path_phase_is(path_phase_deg: float) -> None:
    assert _median_over_seeds(path_phase_deg=path_phase_deg) > 25.0


def test_follows_clock_drift() -> None:
    assert _median_over_seeds(source_offset_hz=0.008, anti_offset_hz=-0.002) > 10.0


def test_without_a_shared_clock_it_cannot_cancel() -> None:
    assert _median_over_seeds(shared_clock=False) < 3.0


def test_stale_reading_does_not_change_the_command() -> None:
    controller = PhasorController()
    first = controller.update(Measurement(0.02 + 0j, 1.0))
    assert controller.update(Measurement(0.01j, 1.0)) == first
    assert controller.reason == "stale"


def test_restarted_microphone_clock_starts_calibration_again() -> None:
    controller = PhasorController()
    for i in range(8):
        controller.update(Measurement(0.02 + 0j, float(i), "a"))
    command = controller.update(Measurement(0.02 + 0j, 9.0, "b"))

    assert controller.state == "baseline"
    assert command.amplitude == 0.0


def test_invisible_probe_is_rejected() -> None:
    controller = PhasorController()
    for i in range(7):
        command = controller.update(Measurement(0.02 + 0j, float(i)))

    assert controller.reason == "probe_not_visible"
    assert command.amplitude == 0.0


def test_telemetry_without_a_shared_clock_is_ignored() -> None:
    assert measurement_from_telemetry({"phase_deg": 10.0, "magnitude_dbfs": -40.0}) is None


@pytest.mark.parametrize("offset_hz", [0.02, 0.05, -0.08])
def test_controller_tunes_to_a_source_off_the_nominal_frequency(offset_hz: float) -> None:
    from noise_cancelling.simulate import LoopConfig, run_loop

    result = run_loop(LoopConfig(source_offset_hz=offset_hz))
    assert result["median_reduction_db"] > 25


@pytest.mark.parametrize("gain,phase_deg", [(1.5, 120.0), (0.5, 200.0), (1.0, 180.0)])
def test_controller_recovers_quickly_when_the_source_changes(gain: float, phase_deg: float) -> None:
    from noise_cancelling.simulate import LoopConfig, run_loop

    result = run_loop(LoopConfig(change_at_sec=100, change_gain=gain, change_phase_deg=phase_deg, duration_sec=300))
    after = result["reductions_db"][100 // 4 + 1:]
    recovered = next(i for i in range(len(after) - 3) if min(after[i : i + 3]) > 15)
    assert recovered * 4 <= 40
    assert np.median(after[-20:]) > 25


def test_controller_stays_locked_for_half_an_hour() -> None:
    from noise_cancelling.simulate import LoopConfig, run_loop

    result = run_loop(LoopConfig(duration_sec=1800))
    assert np.percentile(result["reductions_db"][-100:], 5) > 15


def test_controller_stays_silent_for_an_intermittent_tone() -> None:
    controller = PhasorController()
    levels = [0.0004, 0.00002, 0.0005, 0.00001, 0.0003, 0.00005] * 3
    commands = [controller.update(Measurement(cmath.rect(level, 1.7 * i), 4.0 * i)) for i, level in enumerate(levels)]
    assert all(command.amplitude == 0.0 for command in commands)


def test_probe_is_quieter_for_a_quiet_tone() -> None:
    controller = PhasorController()
    for i in range(controller.config.baseline_windows):
        command = controller.update(Measurement(0.001 + 0j, 4.0 * i))
    assert command.amplitude == pytest.approx(0.004)
