from __future__ import annotations

import importlib.util
import sys
import json
from types import SimpleNamespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_predictive_180hz.py"

spec = importlib.util.spec_from_file_location("run_phone_predictive_180hz", SCRIPT)
assert spec is not None and spec.loader is not None
predictive = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = predictive
spec.loader.exec_module(predictive)

QUIET_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"
quiet_spec = importlib.util.spec_from_file_location("run_phone_quiet_spot_search", QUIET_SCRIPT)
assert quiet_spec is not None and quiet_spec.loader is not None
quiet_spot = importlib.util.module_from_spec(quiet_spec)
sys.modules[quiet_spec.name] = quiet_spot
quiet_spec.loader.exec_module(quiet_spot)


def test_predictive_wrapper_includes_final_hold_raw_capture_flag() -> None:
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        summary_file=None,
        verbose=False,
        source_amplitude=0.04,
        health_anti_amplitude=0.018,
        final_hold_sec=30.0,
        final_hold_segment_sec=5.0,
        final_hold_predictive_horizon_sec=0.2,
        final_hold_predictive_amplitude_step=0.003,
        search_amplitudes="0.03",
        search_phases_deg="180",
        spsa_rounds=0,
        baseline_sec=1.0,
        score_sec=1.0,
        confirmation_candidates=1,
        confirmation_repeats=1,
        confirmation_score_sec=1.0,
        source_frequency_hz=180.0,
    )

    cmd = predictive.build_experiment_wrapper_command(args)

    assert "--final-hold-raw-capture" in cmd


def test_predictive_wrapper_enables_raw_audio_scoring() -> None:
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        summary_file=None,
        verbose=False,
        source_amplitude=0.04,
        health_anti_amplitude=0.018,
        final_hold_sec=30.0,
        final_hold_segment_sec=5.0,
        final_hold_predictive_horizon_sec=0.2,
        final_hold_predictive_amplitude_step=0.003,
        search_amplitudes="0.03",
        search_phases_deg="180",
        spsa_rounds=0,
        baseline_sec=1.0,
        score_sec=1.0,
        confirmation_candidates=1,
        confirmation_repeats=1,
        confirmation_score_sec=1.0,
        source_frequency_hz=180.0,
    )

    cmd = predictive.build_experiment_wrapper_command(args)

    assert "--score-raw-capture" in cmd


def test_predictive_wrapper_uses_secondary_path_report_seed(monkeypatch) -> None:
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        summary_file=None,
        verbose=False,
        source_amplitude=0.04,
        health_anti_amplitude=0.018,
        final_hold_sec=30.0,
        final_hold_segment_sec=5.0,
        final_hold_predictive_horizon_sec=0.2,
        final_hold_predictive_amplitude_step=0.003,
        search_amplitudes="0.03",
        search_phases_deg="180",
        spsa_rounds=0,
        baseline_sec=1.0,
        score_sec=1.0,
        confirmation_candidates=1,
        confirmation_repeats=1,
        confirmation_score_sec=1.0,
        source_frequency_hz=180.0,
        seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
    )

    monkeypatch.setattr(predictive, "discover_latest_authority_report", lambda: None)
    cmd = predictive.build_experiment_wrapper_command(args)

    report = json.loads(Path(args.seed_report).read_text(encoding="utf-8"))
    candidate = report["direct_anti_tone_candidate"]

    assert "--seed-frequency-hz" in cmd
    assert "--seed-amplitude" in cmd
    assert "--seed-phase-deg" in cmd
    assert "--skip-authority-seed" in cmd
    assert f"{candidate['frequency_hz']:g}" in cmd
    assert f"{candidate['amplitude']:g}" in cmd
    assert f"{candidate['phase_deg']:g}" in cmd
    assert cmd[cmd.index("--search-amplitudes") + 1] == f"{candidate['amplitude']:g}"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{candidate['phase_deg']:g}"


def test_predictive_wrapper_prefers_authority_report_seed_when_available() -> None:
    authority_report = ROOT / "runs" / "phone_source_authority" / "20260605-064636_phone_source_authority" / "report.json"
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        summary_file=None,
        verbose=False,
        source_amplitude=0.04,
        health_anti_amplitude=0.018,
        final_hold_sec=30.0,
        final_hold_segment_sec=5.0,
        final_hold_predictive_horizon_sec=0.2,
        final_hold_predictive_amplitude_step=0.003,
        search_amplitudes="0.03",
        search_phases_deg="180",
        spsa_rounds=0,
        baseline_sec=1.0,
        score_sec=1.0,
        confirmation_candidates=1,
        confirmation_repeats=1,
        confirmation_score_sec=1.0,
        source_frequency_hz=180.0,
        seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
        authority_report=str(authority_report),
    )

    cmd = predictive.build_experiment_wrapper_command(args)
    expected_seed, _metadata = quiet_spot.build_authority_seed_candidate_from_report(
        SimpleNamespace(
            source_frequency_hz=180.0,
            source_amplitude=0.04,
            min_search_amplitude=0.0,
            max_search_amplitude=0.18,
        ),
        json.loads(authority_report.read_text(encoding="utf-8")),
        authority_report_path=str(authority_report),
    )

    assert "--skip-authority-seed" in cmd
    assert cmd[cmd.index("--search-amplitudes") + 1] == f"{expected_seed.amplitude:g}"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{expected_seed.phase_deg:g}"


def test_predictive_wrapper_auto_discovers_fresh_authority_report() -> None:
    authority_report = ROOT / "runs" / "phone_source_authority_fresh_180" / "20260605-144318_phone_source_authority" / "report.json"
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        summary_file=None,
        verbose=False,
        source_amplitude=0.04,
        health_anti_amplitude=0.018,
        final_hold_sec=30.0,
        final_hold_segment_sec=5.0,
        final_hold_predictive_horizon_sec=0.2,
        final_hold_predictive_amplitude_step=0.003,
        search_amplitudes="0.03",
        search_phases_deg="180",
        spsa_rounds=0,
        baseline_sec=1.0,
        score_sec=1.0,
        confirmation_candidates=1,
        confirmation_repeats=1,
        confirmation_score_sec=1.0,
        source_frequency_hz=180.0,
        seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
        authority_report=None,
    )

    cmd = predictive.build_experiment_wrapper_command(args)
    expected_seed, _metadata = quiet_spot.build_authority_seed_candidate_from_report(
        SimpleNamespace(
            source_frequency_hz=180.0,
            source_amplitude=0.04,
            min_search_amplitude=0.0,
            max_search_amplitude=0.18,
        ),
        json.loads(authority_report.read_text(encoding="utf-8")),
        authority_report_path=str(authority_report),
    )

    assert "--skip-authority-seed" in cmd
    assert cmd[cmd.index("--search-amplitudes") + 1] == f"{expected_seed.amplitude:g}"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{expected_seed.phase_deg:g}"
