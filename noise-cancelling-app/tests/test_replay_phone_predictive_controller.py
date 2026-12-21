from __future__ import annotations

import argparse
import json
import importlib.util
import sys
from pathlib import Path
import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "replay_phone_140hz_controller.py"

spec = importlib.util.spec_from_file_location("replay_phone_140hz_controller", SCRIPT)
assert spec is not None and spec.loader is not None
replay = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = replay
spec.loader.exec_module(replay)


def test_chunk_phase_samples_groups_by_window() -> None:
    samples = [
        {"elapsed_sec": 0.0, "tone_mag_dbfs": -40.0},
        {"elapsed_sec": 0.3, "tone_mag_dbfs": -39.0},
        {"elapsed_sec": 1.1, "tone_mag_dbfs": -38.0},
        {"elapsed_sec": 1.4, "tone_mag_dbfs": -37.0},
    ]

    chunks = replay.chunk_phase_samples(samples, 1.0)

    assert len(chunks) == 2
    assert [len(chunk) for chunk in chunks] == [2, 2]


def test_summarize_phase_window_preserves_single_sample_target_band() -> None:
    sample = {
        "elapsed_sec": 0.1,
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.004, "phase_deg": 30.0},
        "tone_mag_dbfs": -56.0,
        "tone_confidence_db": 0.5,
        "tone_phase_deg": 304.0,
        "raw_low_frequency_telemetry": {
            "frequency_hz": 190.0,
            "magnitude_dbfs": -56.0,
            "phase_deg": 304.0,
            "band_levels": [
                {"frequency_hz": 180.0, "magnitude_dbfs": -70.0, "phase_deg": 41.0},
                {"frequency_hz": 190.0, "magnitude_dbfs": -56.0, "phase_deg": 304.0},
            ],
        },
        "target_tone_telemetry": None,
    }

    window = replay.summarize_phase_window([sample], phase="final_hold_predictive", window_index=0, window_sec=0.0)

    assert window["raw_low_frequency_telemetry"]["band_levels"][0]["frequency_hz"] == 180.0
    assert window["low_frequency_telemetry"]["band_levels"][0]["phase_deg"] == 41.0


def test_pair_window_scores_computes_reduction() -> None:
    control_windows = [
        {"rms_mean_dbfs": -50.0, "tone_mag_mean_dbfs": -35.0, "window_sec": 1.0},
        {"rms_mean_dbfs": -49.0, "tone_mag_mean_dbfs": -34.0, "window_sec": 1.0},
    ]
    candidate_windows = [
        {"rms_mean_dbfs": -52.0, "tone_mag_mean_dbfs": -37.0, "window_sec": 1.0},
        {"rms_mean_dbfs": -48.5, "tone_mag_mean_dbfs": -33.5, "window_sec": 1.0},
    ]

    paired = replay.pair_window_scores(control_windows, candidate_windows)

    assert len(paired) == 2
    assert paired[0]["rms_reduction_db"] == 2.0
    assert paired[0]["tone_reduction_db"] == 2.0
    assert paired[1]["rms_reduction_db"] == -0.5
    assert paired[1]["tone_reduction_db"] == -0.5


@pytest.mark.recordings(
    "runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/report.json",
)
def test_summarize_raw_capture_window_uses_real_audio_artifacts() -> None:
    report_path = ROOT / "runs" / "phone_sine_null_sweep" / "20260604-133022_phone_sine_null_sweep" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    frequencies = report["frequencies"]
    assert isinstance(frequencies, list) and len(frequencies) >= 2
    entry_180hz = next(entry for entry in frequencies if isinstance(entry, dict) and float(entry.get("frequency_hz", 0.0)) == 180.0)
    baseline_raw_capture = entry_180hz["baseline_trials"][0]["raw_capture"]
    authority_raw_capture = entry_180hz["authority_trials"][2]["raw_capture"]

    control_window = replay.summarize_raw_capture_window(
        baseline_raw_capture,
        phase="control_raw_audio",
        window_index=0,
        frequency_hz=180.0,
        window_sec=0.2,
    )
    candidate_window = replay.summarize_raw_capture_window(
        authority_raw_capture,
        phase="candidate_raw_audio",
        window_index=0,
        frequency_hz=180.0,
        window_sec=0.2,
    )
    paired = replay.pair_window_scores([control_window], [candidate_window])

    assert paired[0]["rms_reduction_db"] is not None
    assert paired[0]["tone_reduction_db"] is not None
    assert paired[0]["rms_reduction_db"] != 0.0
    assert paired[0]["tone_reduction_db"] != 0.0
    assert control_window["raw_audio_score"]["window_duration_sec"] is not None
    assert 0.19 <= float(control_window["raw_audio_score"]["window_duration_sec"]) <= 0.21
    assert candidate_window["raw_audio_score"]["tone_complex_phase_deg"] is not None
    assert control_window["tone_phase_mean_deg"] is not None


@pytest.mark.recordings(
    "runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/report.json",
)
def test_collect_report_raw_capture_pairs_uses_saved_run_report() -> None:
    report_path = ROOT / "runs" / "phone_sine_null_sweep" / "20260604-133022_phone_sine_null_sweep" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    pairs = replay._collect_report_raw_capture_pairs(report, frequency_hz=180.0)

    assert len(pairs) == 1
    pair = pairs[0]
    assert pair["paired"] is not None
    assert pair["raw_capture_identical"] is False
    assert pair["paired"]["rms_reduction_db"] != 0.0
    assert pair["paired"]["tone_reduction_db"] != 0.0


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_collect_report_raw_capture_pairs_uses_final_hold_raw_captures() -> None:
    report_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    pairs = replay._collect_report_raw_capture_pairs(report, frequency_hz=180.0, window_sec=0.2)

    assert len(pairs) == 1
    pair = pairs[0]
    assert pair["paired"] is not None
    assert pair["raw_capture_identical"] is False
    assert pair["control_candidate_identical"] is False
    assert pair["paired"]["tone_reduction_db"] != 0.0
    assert pair["control_window"]["tone_phase_mean_deg"] is not None
    assert 0.19 <= float(pair["control_window"]["raw_audio_score"]["window_duration_sec"]) <= 0.21


def test_collect_report_raw_capture_pairs_falls_back_to_saved_raw_audio_scores() -> None:
    report = {
        "final_score": {
            "raw_capture": {
                "artifacts": {"wav_path": "runs/missing_candidate.wav"},
            },
            "sample_count": 9600,
            "duration_sec": 0.2,
            "rms_mean_dbfs": -30.0,
            "tone_mag_mean_dbfs": -40.0,
            "tone_phase_mean_deg": -63.43494882292201,
            "local_control_score": {
                "raw_capture": {
                    "artifacts": {"wav_path": "runs/missing_control.wav"},
                },
                "sample_count": 9600,
                "duration_sec": 0.2,
                "rms_mean_dbfs": -20.0,
                "tone_mag_mean_dbfs": -30.0,
                "tone_phase_mean_deg": 26.56505117707799,
            },
        },
    }

    pairs = replay._collect_report_raw_capture_pairs(report, frequency_hz=180.0, window_sec=0.2)

    assert len(pairs) == 1
    pair = pairs[0]
    assert pair["paired"] is not None
    assert pair["paired"]["tone_reduction_db"] == 10.0
    assert pair["control_window"]["raw_audio_score"]["tone_mag_dbfs"] == -30.0
    assert pair["candidate_window"]["raw_audio_score"]["tone_mag_dbfs"] == -40.0
    assert pair["control_window"]["raw_audio_score"]["band_source"] == "report_score"


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_complex_tone_error_update_reduces_predicted_residual_on_real_180hz_capture() -> None:
    report_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    pairs = replay._collect_report_raw_capture_pairs(report, frequency_hz=180.0, window_sec=0.2)
    assert len(pairs) == 1
    pair = pairs[0]
    update = replay._collect_complex_tone_updates(report, gain=0.25, raw_capture_pairs=pairs)[0]

    assert update["alignment"] < 0.0
    assert update["predicted_residual_tone_mag_dbfs"] < float(pair["candidate_window"]["raw_audio_score"]["tone_mag_dbfs"])
    assert 0.0 <= float(update["next_candidate"]["amplitude"]) <= 0.18
    assert 0.0 <= float(update["next_candidate"]["phase_deg"]) < 360.0
    assert float(update["correction_complex_magnitude"]) > 0.0


def test_collect_complex_tone_updates_skips_scores_without_complex_coefficients() -> None:
    report = {
        "final_score": {
            "candidate": {"frequency_hz": 180.0, "amplitude": 0.01, "phase_deg": 30.0},
            "raw_audio_score": {"tone_mag_dbfs": -60.0},
        },
    }

    updates = replay._collect_complex_tone_updates(report, gain=0.25)

    assert updates == []


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_collect_control_law_variants_returns_ten_named_passes() -> None:
    report_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    variants = replay.collect_control_law_variants(report, gain=0.25, raw_window_sec=0.2)
    best_variant = min(variants, key=lambda variant: float(variant["predicted_residual_tone_mag_dbfs"]))

    assert len(variants) == 10
    assert [variant["name"] for variant in variants] == [
        "phase-step rule",
        "amplitude-step rule",
        "update clipping",
        "confidence gating",
        "phase unwrap handling",
        "error-window length",
        "stale-sample rejection",
        "update cadence",
        "complex-step normalization",
        "fallback/relock logic",
    ]
    assert all("predicted_residual_tone_mag_dbfs" in variant for variant in variants)
    assert any(variant["improves_baseline"] for variant in variants)
    assert best_variant["name"] == "update clipping"
    assert float(best_variant["predicted_residual_tone_mag_dbfs"]) == min(
        float(variant["predicted_residual_tone_mag_dbfs"]) for variant in variants
    )


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/report.json",
)
def test_collect_replay_perturbation_matrix_returns_parameter_grid() -> None:
    run_dir = ROOT / "runs" / "phone_predictive_180hz" / "20260618-094540_phone_quiet_spot_search"
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    samples = list(replay.load_samples(run_dir / "phone_mic_samples.jsonl"))
    phase_samples = replay.select_phase_samples(samples, "final_hold_predictive")
    control_samples = replay.select_phase_samples(samples, "final_control_predictive")
    initial_candidate = replay.Candidate(
        frequency_hz=float(phase_samples[0]["candidate"]["frequency_hz"]),
        amplitude=float(phase_samples[0]["candidate"]["amplitude"]),
        phase_deg=float(phase_samples[0]["candidate"]["phase_deg"]),
    )

    matrix = replay.collect_replay_perturbation_matrix(
        run_report=report,
        phase_samples=phase_samples,
        control_samples=control_samples,
        initial_candidate=initial_candidate,
        source_frequency_hz=180.0,
        phase="final_hold_predictive",
        control_phase="final_control_predictive",
        window_sec=0.0,
        raw_window_secs=[0.1, 0.2],
        min_confidence_dbs=[3.0, 5.0],
        min_stability_scores=[0.0, 0.5],
        complex_gains=[0.25, 0.5],
        stale_telemetry_repeat_limits=[1, 2],
    )

    assert len(matrix) == 32
    assert {cell["settings"]["raw_window_sec"] for cell in matrix} == {0.1, 0.2}
    assert {cell["settings"]["min_confidence_db"] for cell in matrix} == {3.0, 5.0}
    assert {cell["settings"]["stale_telemetry_repeat_limit"] for cell in matrix} == {1, 2}
    assert any(cell["best_control_law_variant"]["name"] == "update clipping" for cell in matrix)


def test_build_replay_search_grid_includes_durable_target_band() -> None:
    grid = replay.build_replay_search_grid(
        argparse.Namespace(
            raw_window_sec=0.2,
            min_confidence_db=0.25,
            min_stability_score=0.0,
            complex_gain=0.75,
            stale_telemetry_repeat_limit=1,
        )
    )

    assert grid["raw_window_secs"] == [0.1, 0.15, 0.2, 0.3]
    assert grid["min_confidence_dbs"] == [0.0, 0.25, 1.0, 3.0, 5.0]
    assert grid["min_stability_scores"] == [0.0, 0.25, 0.5]
    assert grid["complex_gains"] == [0.375, 0.5625, 0.75, 1.0]
    assert grid["stale_telemetry_repeat_limits"] == [1, 2]


def test_score_replay_matrix_cell_prefers_stronger_and_cleaner_cells() -> None:
    weaker = {
        "settings": {"raw_window_sec": 0.1, "min_confidence_db": 5.0, "min_stability_score": 0.5, "complex_gain": 0.75},
        "replayed_update_count": 2,
        "update_mismatch_count": 2,
        "raw_capture_identical": False,
        "windowed_failure_mode": None,
        "raw_capture_rms_reduction_db": 1.0,
        "raw_capture_tone_reduction_db": 0.5,
        "best_control_law_variant": {"improvement_db": 10.0},
        "tracker_summary": {"fallback_count": 17, "stale_sample_count": 7, "freeze_reason": "stale_telemetry"},
    }
    stronger = {
        "settings": {"raw_window_sec": 0.2, "min_confidence_db": 5.0, "min_stability_score": 0.5, "complex_gain": 0.75},
        "replayed_update_count": 2,
        "update_mismatch_count": 2,
        "raw_capture_identical": False,
        "windowed_failure_mode": None,
        "raw_capture_rms_reduction_db": 6.0,
        "raw_capture_tone_reduction_db": 3.0,
        "best_control_law_variant": {"improvement_db": 9.0},
        "tracker_summary": {"fallback_count": 17, "stale_sample_count": 7, "freeze_reason": "stale_telemetry"},
    }

    assert replay.score_replay_matrix_cell(stronger) > replay.score_replay_matrix_cell(weaker)


def test_score_replay_durability_cell_penalizes_synthetic_telemetry() -> None:
    stronger = {
        "settings": {"raw_window_sec": 0.2, "min_confidence_db": 3.0, "min_stability_score": 0.25, "complex_gain": 0.5625},
        "replayed_update_count": 3,
        "update_mismatch_count": 1,
        "raw_capture_identical": False,
        "windowed_failure_mode": None,
        "best_control_law_variant": {"improvement_db": 21.45758557401072},
        "tracker_summary": {"fallback_count": 2, "stale_sample_count": 0, "freeze_reason": None},
    }
    weaker = {
        "settings": {"raw_window_sec": 0.1, "min_confidence_db": 5.0, "min_stability_score": 0.5, "complex_gain": 0.75},
        "replayed_update_count": 1,
        "update_mismatch_count": 2,
        "raw_capture_identical": False,
        "windowed_failure_mode": "no replay window improves tone reduction over control",
        "best_control_law_variant": {"improvement_db": 4.267161154345324},
        "tracker_summary": {"fallback_count": 5, "stale_sample_count": 3, "freeze_reason": "stale_telemetry"},
    }

    stronger_durability = replay.score_replay_durability_cell(stronger)
    weaker_durability = replay.score_replay_durability_cell(weaker)

    assert set(stronger_durability["durability_mode_scores"]) == {
        "baseline",
        "stale_telemetry",
        "missing_telemetry",
        "low_confidence",
    }
    assert stronger_durability["durability_mode_scores"]["stale_telemetry"] < stronger_durability["durability_mode_scores"]["baseline"]
    assert stronger_durability["durability_score"] > weaker_durability["durability_score"]
    assert stronger_durability["durability_score"] > replay.score_replay_durability_cell(
        {
            "settings": {"raw_window_sec": 0.2, "min_confidence_db": 1.0, "min_stability_score": 0.0, "complex_gain": 0.5625},
            "replayed_update_count": 2,
            "update_mismatch_count": 2,
            "raw_capture_identical": False,
            "windowed_failure_mode": None,
            "best_control_law_variant": {"improvement_db": 21.45758557401072},
            "tracker_summary": {"fallback_count": 17, "stale_sample_count": 7, "freeze_reason": "stale_telemetry"},
        }
    )["durability_score"]


def test_collect_replay_durability_matrix_ranks_the_more_durable_cell_first() -> None:
    stronger = {
        "settings": {"raw_window_sec": 0.2, "min_confidence_db": 3.0, "min_stability_score": 0.25, "complex_gain": 0.5625},
        "replayed_update_count": 3,
        "update_mismatch_count": 1,
        "raw_capture_identical": False,
        "windowed_failure_mode": None,
        "best_control_law_variant": {"improvement_db": 13.127962500872684},
        "tracker_summary": {"fallback_count": 2, "stale_sample_count": 0, "freeze_reason": None},
    }
    weaker = {
        "settings": {"raw_window_sec": 0.1, "min_confidence_db": 5.0, "min_stability_score": 0.5, "complex_gain": 0.75},
        "replayed_update_count": 1,
        "update_mismatch_count": 2,
        "raw_capture_identical": False,
        "windowed_failure_mode": "no replay window improves tone reduction over control",
        "best_control_law_variant": {"improvement_db": 4.267161154345324},
        "tracker_summary": {"fallback_count": 5, "stale_sample_count": 3, "freeze_reason": "stale_telemetry"},
    }

    ranked = replay.collect_replay_durability_matrix([weaker, stronger])

    assert ranked[0]["settings"]["raw_window_sec"] == 0.2
    assert ranked[0]["durability_score"] > ranked[1]["durability_score"]


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/report.json",
)
def test_collect_replay_perturbation_matrix_selected_durability_cell_tracks_hardware_valid_band() -> None:
    run_dir = ROOT / "runs" / "phone_predictive_180hz" / "20260618-094540_phone_quiet_spot_search"
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    samples = list(replay.load_samples(run_dir / "phone_mic_samples.jsonl"))
    phase_samples = replay.select_phase_samples(samples, "final_hold_predictive")
    control_samples = replay.select_phase_samples(samples, "final_control_predictive")
    initial_candidate = replay.Candidate(
        frequency_hz=float(phase_samples[0]["candidate"]["frequency_hz"]),
        amplitude=float(phase_samples[0]["candidate"]["amplitude"]),
        phase_deg=float(phase_samples[0]["candidate"]["phase_deg"]),
    )

    matrix = replay.collect_replay_perturbation_matrix(
        run_report=report,
        phase_samples=phase_samples,
        control_samples=control_samples,
        initial_candidate=initial_candidate,
        source_frequency_hz=180.0,
        phase="final_hold_predictive",
        control_phase="final_control_predictive",
        window_sec=0.0,
        raw_window_secs=[0.1, 0.2],
        min_confidence_dbs=[1.0, 3.0],
        min_stability_scores=[0.0, 0.25],
        complex_gains=[0.5625],
        stale_telemetry_repeat_limits=[1, 2],
    )

    selected = replay.collect_replay_durability_matrix(matrix)[0]

    assert selected["settings"]["raw_window_sec"] == 0.2
    assert selected["settings"]["min_confidence_db"] == 3.0
    assert selected["settings"]["min_stability_score"] == 0.25
    assert selected["settings"]["complex_gain"] == 0.5625
