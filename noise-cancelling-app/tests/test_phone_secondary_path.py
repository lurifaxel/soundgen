from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.phone_secondary_path import collect_secondary_path_estimator_report, normalize_phase_deg, signed_phase_delta_deg
import pytest


ROOT = Path(__file__).resolve().parents[1]
PROBE_REPORT = ROOT / "runs" / "mac_tone_benchmark" / "round_03" / "probe" / "20260602-084721" / "secondary_path_report.json"
SOURCE_REPORT = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"


def _load_source_control_wav_path() -> Path:
    report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    final_score = report["final_score"]
    local_control_score = final_score["local_control_score"]
    raw_capture = local_control_score["raw_capture"]
    artifacts = raw_capture["artifacts"]
    return Path(artifacts["wav_path"])


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_secondary_path_report_ranks_saved_artifacts_and_prefers_the_best_estimator() -> None:
    report = collect_secondary_path_estimator_report(
        PROBE_REPORT,
        _load_source_control_wav_path(),
        frequency_hz=180.0,
        window_sec=0.2,
    )

    variants = report["estimator_variants"]
    best = report["best_estimator"]

    assert report["reference_method"] == "full_ir_fft"
    assert len(variants) >= 5
    assert [variant["residual_error_db"] for variant in variants] == sorted(
        variant["residual_error_db"] for variant in variants
    )
    assert best["name"] == "hann_taper_fft"
    assert best["residual_error_db"] == min(variant["residual_error_db"] for variant in variants)
    assert best["magnitude_consistency_db"] == min(variant["magnitude_consistency_db"] for variant in variants)
    assert best["phase_consistency_deg"] < 20.0


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_secondary_path_report_produces_bounded_direct_anti_tone_candidate() -> None:
    report = collect_secondary_path_estimator_report(
        PROBE_REPORT,
        _load_source_control_wav_path(),
        frequency_hz=180.0,
        window_sec=0.2,
    )

    candidate = report["direct_anti_tone_candidate"]
    source_score = report["source_control_score"]

    assert candidate["frequency_hz"] == 180.0
    assert 0.0 <= candidate["amplitude"] <= 0.18
    assert 0.0 <= candidate["phase_deg"] < 360.0
    assert np.isfinite(candidate["amplitude"])
    assert np.isfinite(candidate["phase_deg"])
    assert np.isfinite(source_score["tone_mag_dbfs"])
    assert np.isfinite(report["best_estimator"]["predicted_residual_tone_mag_dbfs"])
    assert np.isfinite(report["best_estimator"]["predicted_reduction_db"])


def test_phase_normalization_helpers_wrap_and_compare_phases() -> None:
    assert normalize_phase_deg(-15.0) == 345.0
    assert normalize_phase_deg(375.0) == 15.0
    assert signed_phase_delta_deg(350.0, 10.0) == 20.0
    assert signed_phase_delta_deg(10.0, 350.0) == -20.0
