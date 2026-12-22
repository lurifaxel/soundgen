import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_phone_solve_harmonics import MixedCallback, ToneState, harmonic_loop
from src.harmonic_sim import run_harmonic_loop
from src.phasor_control import HarmonicController, PhasorConfig, tone_measurements


def test_cancels_a_hum_with_overtones() -> None:
    result = run_harmonic_loop([180.0, 360.0, 540.0], [0.02, 0.01, 0.007])

    assert result["states"] == ["track"] * 3
    assert result["total_reduction_db"] > 20.0


def test_leaves_an_absent_overtone_alone() -> None:
    result = run_harmonic_loop([180.0, 360.0], [0.02, 0.0])

    assert result["states"] == ["track", "idle"]
    assert result["median_reduction_db"][0] > 20.0


def test_tones_share_the_amplitude_limit() -> None:
    controller = HarmonicController(3, PhasorConfig(max_amplitude=0.12))

    assert sum(tone.config.max_amplitude for tone in controller.tones) <= 0.12 + 1e-12


def test_telemetry_must_contain_every_tone() -> None:
    telemetry = {
        "reference_phase_deg": 0.0,
        "magnitude_dbfs": -30.0,
        "window_start_sample": 0,
        "window_sample_rate_hz": 8000,
        "window_sec": 1.0,
        "extra_tones": [{"reference_phase_deg": 90.0, "magnitude_dbfs": -40.0}],
    }

    assert [round(abs(m.phasor), 4) for m in tone_measurements(telemetry, 2)] == [0.0316, 0.01]
    assert tone_measurements(telemetry, 3) is None


def test_old_phone_app_leaves_the_anti_tones_untouched() -> None:
    applied = []
    telemetry = {
        "reference_phase_deg": 0.0,
        "magnitude_dbfs": -30.0,
        "window_start_sample": 0,
        "window_sample_rate_hz": 8000,
        "window_sec": 1.0,
    }

    history = harmonic_loop(
        HarmonicController(2), lambda: telemetry, applied.append, steps=2, settle_sec=0.0, sleep=lambda _: None
    )

    assert applied == []
    assert all("states" not in step for step in history)


def test_mixed_callback_adds_continuous_tones() -> None:
    callback = MixedCallback([ToneState(180.0, 0.2, 0.0), ToneState(360.0, 0.1, 0.0)], 48_000)
    blocks = []
    for frames in (512, 480, 1024):
        out = np.zeros((frames, 2), dtype=np.float32)
        callback(out, frames, None, None)
        blocks.append(out[:, 0].copy())

    n = np.arange(2016)
    expected = 0.2 * np.sin(2 * np.pi * 180 * n / 48_000) + 0.1 * np.sin(2 * np.pi * 360 * n / 48_000)
    np.testing.assert_allclose(np.concatenate(blocks), expected, atol=1e-5)
