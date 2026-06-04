from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_sine_null_sweep.py"

spec = importlib.util.spec_from_file_location("run_phone_sine_null_sweep", SCRIPT)
assert spec is not None and spec.loader is not None
sweep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)


def test_should_capture_raw_only_for_selected_phases() -> None:
    assert sweep.should_capture_raw("baseline_1") is True
    assert sweep.should_capture_raw("authority_0.03") is True
    assert sweep.should_capture_raw("best_retest_2") is True
    assert sweep.should_capture_raw("sweep_0.03_180") is False
    assert sweep.should_capture_raw("final_hold_predictive") is False


def test_run_trial_telemetry_only_path_does_not_arm_raw_capture(monkeypatch, tmp_path: Path) -> None:
    anti_state = sweep.ToneState(180.0, 0.03, 180.0)
    candidate = sweep.Candidate(frequency_hz=180.0, amplitude=0.03, phase_deg=180.0)

    called = {"prepare": 0, "wait": 0}

    def fail_prepare(*args, **kwargs):  # noqa: ANN001, ANN002
        called["prepare"] += 1
        raise AssertionError("raw capture should not be prepared for telemetry-only sweep phases")

    def fail_wait(*args, **kwargs):  # noqa: ANN001, ANN002
        called["wait"] += 1
        raise AssertionError("raw capture artifact wait should not run for telemetry-only sweep phases")

    monkeypatch.setattr(sweep, "prepare_trial_capture", fail_prepare)
    monkeypatch.setattr(sweep, "wait_for_file", fail_wait)
    monkeypatch.setattr(
        sweep,
        "collect_score",
        lambda **kwargs: {
            "tone_mag_mean_dbfs": -42.0,
            "rms_mean_dbfs": -60.0,
            "samples": [],
        },
    )

    result = sweep.run_trial(
        server_url="http://127.0.0.1:8765",
        phone_server_run_dir=tmp_path,
        sample_rate=48000,
        anti_state=anti_state,
        phase_label="sweep_0.03_180",
        candidate=candidate,
        score_sec=0.4,
        poll_sec=0.25,
        frequency_hz=180.0,
        band_low_hz=170.0,
        band_high_hz=190.0,
        capture_raw=False,
    )

    assert called == {"prepare": 0, "wait": 0}
    assert result["raw_capture"] is None
    assert result["tone_band_rms_dbfs"] == -42.0

