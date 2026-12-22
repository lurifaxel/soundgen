from __future__ import annotations

import importlib.util
import sys
import json
from types import SimpleNamespace
from pathlib import Path
import pytest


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


def write_report(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.mark.recordings(
    "runs/phone_secondary_path_calibration_test/report.json",
)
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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
    assert "--skip-source-calibration" not in cmd
    assert cmd[cmd.index("--final-control-sec") + 1] == "30"
    assert cmd[cmd.index("--final-hold-segment-sec") + 1] == "5"
    assert cmd[cmd.index("--target-reduction-db") + 1] == "5.0"
    assert cmd[cmd.index("--required-success-sec") + 1] == "5.0"
    assert cmd[cmd.index("--final-hold-predictive-min-confidence-db") + 1] == "0.25"
    assert cmd[cmd.index("--final-hold-predictive-min-stability-score") + 1] == "0"
    assert cmd[cmd.index("--final-hold-predictive-complex-gain") + 1] == "0.75"
    assert cmd[cmd.index("--final-hold-anti-floor") + 1] == "0.018"


@pytest.mark.recordings(
    "runs/phone_secondary_path_calibration_test/report.json",
)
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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


@pytest.mark.recordings(
    "runs/phone_secondary_path_calibration_test/report.json",
)
def test_predictive_wrapper_clamps_hold_seed_to_health_anti_floor(monkeypatch) -> None:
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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

    monkeypatch.setattr(predictive, "discover_latest_authority_report", lambda *_args, **_kwargs: None)
    cmd = predictive.build_experiment_wrapper_command(args)

    assert cmd[cmd.index("--seed-amplitude") + 1] == "0.018"
    assert cmd[cmd.index("--search-amplitudes") + 1] == "0.018"


@pytest.mark.recordings(
    "runs/phone_secondary_path_calibration_test/report.json",
)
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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

    monkeypatch.setattr(predictive, "discover_latest_authority_report", lambda *_args, **_kwargs: None)
    cmd = predictive.build_experiment_wrapper_command(args)

    report = json.loads(Path(args.seed_report).read_text(encoding="utf-8"))
    candidate = report["direct_anti_tone_candidate"]

    assert "--seed-frequency-hz" in cmd
    assert "--seed-amplitude" in cmd
    assert "--seed-phase-deg" in cmd
    assert "--skip-authority-seed" in cmd
    assert f"{candidate['frequency_hz']:g}" in cmd
    assert "0.018" in cmd
    assert f"{candidate['phase_deg']:g}" in cmd
    assert cmd[cmd.index("--search-amplitudes") + 1] == "0.018"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{candidate['phase_deg']:g}"


@pytest.mark.recordings(
    "runs/phone_source_authority/20260605-064636_phone_source_authority/report.json",
)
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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
    assert cmd[cmd.index("--search-amplitudes") + 1] == f"{max(expected_seed.amplitude, args.health_anti_amplitude):g}"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{expected_seed.phase_deg:g}"


def test_authority_seed_candidate_can_use_wider_amplitude_ceiling() -> None:
    report = {
        "config": {
            "source_amplitude": 0.04,
            "source_output_device_spec": "JBL Flip 6",
            "source_output_device_name": "Huset JBL Flip 6",
        },
        "frequencies": [
            {
                "frequency_hz": 180.0,
                "source_tone_mag_dbfs": -10.0,
                "source_tone_phase_deg": 25.0,
                "best_anti_tone_mag_dbfs": -50.0,
                "best_anti_tone_phase_deg": 110.0,
                "best_anti_amplitude": 0.5,
            }
        ],
    }

    candidate, calibration = quiet_spot.build_authority_seed_candidate_from_report(
        SimpleNamespace(
            source_frequency_hz=180.0,
            source_amplitude=0.04,
            min_search_amplitude=0.0,
            max_search_amplitude=0.30,
        ),
        report,
        authority_report_path="report.json",
    )

    assert candidate is not None
    assert calibration is not None
    assert candidate.amplitude == 0.30


def test_predictive_wrapper_auto_discovers_fresh_authority_report(monkeypatch, tmp_path) -> None:
    fresh_root = tmp_path / "fresh"
    legacy_root = tmp_path / "legacy"
    authority_report = fresh_root / "20260605-144318_phone_source_authority" / "report.json"
    health_report = fresh_root / "20260606-075319_phone_health_diagnostic" / "report.json"
    write_report(
        health_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "source_visible": True,
            "anti_visible": True,
        },
    )
    write_report(
        authority_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
                "source_amplitude": 0.04,
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -7.0,
                    "source_tone_phase_deg": 25.0,
                    "best_anti_tone_mag_dbfs": -5.5,
                    "best_anti_tone_phase_deg": 110.0,
                    "best_anti_amplitude": 0.05,
                }
            ],
        },
    )
    monkeypatch.setattr(predictive, "AUTHORITY_FRESH_RUN_ROOT", fresh_root)
    monkeypatch.setattr(predictive, "AUTHORITY_RUN_ROOT", legacy_root)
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
        final_hold_predictive_min_stability_score=0.0,
        final_hold_predictive_complex_gain=0.75,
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
    assert cmd[cmd.index("--search-amplitudes") + 1] == f"{max(expected_seed.amplitude, args.health_anti_amplitude):g}"
    assert cmd[cmd.index("--search-phases-deg") + 1] == f"{expected_seed.phase_deg:g}"
    assert predictive.discover_latest_authority_report("JBL Flip 6") == str(authority_report)


def test_load_report_pointer_returns_cached_setup_report(tmp_path) -> None:
    base_dir = tmp_path / "runs"
    report_path = base_dir / "20260606-120000_phone_testbed_setup" / "setup_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_setup_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = predictive.load_report_pointer(base_dir, "latest_setup_report.json")

    assert selected == report_path


def test_load_report_pointer_returns_cached_experiment_report(tmp_path) -> None:
    base_dir = tmp_path / "runs"
    report_path = base_dir / "20260606-120000_phone_predictive_180hz" / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = predictive.load_report_pointer(base_dir, "latest_report.json")

    assert selected == report_path


def test_discover_latest_authority_seed_prefers_pointer(monkeypatch, tmp_path) -> None:
    fresh_root = tmp_path / "fresh"
    legacy_root = tmp_path / "legacy"
    monkeypatch.setattr(predictive, "AUTHORITY_FRESH_RUN_ROOT", fresh_root)
    monkeypatch.setattr(predictive, "AUTHORITY_RUN_ROOT", legacy_root)

    seed_pointer = fresh_root / "latest_seed.json"
    seed_pointer.parent.mkdir(parents=True, exist_ok=True)
    seed_pointer.write_text(
        json.dumps(
            {
                "report_path": str(fresh_root / "20260606-120000_phone_source_authority" / "report.json"),
                "seed_source": "authority_report",
                "seed_candidate": {
                    "frequency_hz": 180.0,
                    "amplitude": 0.05,
                    "phase_deg": 120.0,
                },
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            }
        ),
        encoding="utf-8",
    )

    candidate, metadata = predictive.discover_latest_authority_seed("JBL Flip 6")

    assert candidate == {"frequency_hz": 180.0, "amplitude": 0.05, "phase_deg": 120.0}
    assert metadata is not None
    assert metadata["seed_source"] == "authority_report"


def test_discover_latest_authority_report_skips_health_diagnostics(monkeypatch, tmp_path) -> None:
    fresh_root = tmp_path / "fresh"
    legacy_root = tmp_path / "legacy"
    monkeypatch.setattr(predictive, "AUTHORITY_FRESH_RUN_ROOT", fresh_root)
    monkeypatch.setattr(predictive, "AUTHORITY_RUN_ROOT", legacy_root)

    health_report = fresh_root / "20260606-075319_phone_health_diagnostic" / "report.json"
    usable_report = fresh_root / "20260605-144318_phone_source_authority" / "report.json"
    write_report(
        health_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "source_visible": True,
            "anti_visible": True,
        },
    )
    write_report(
        usable_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -8.0,
                    "source_tone_phase_deg": 30.0,
                    "best_anti_tone_mag_dbfs": -6.0,
                    "best_anti_tone_phase_deg": 120.0,
                    "best_anti_amplitude": 0.04,
                }
            ],
        },
    )

    selected = predictive.discover_latest_authority_report("JBL Flip 6")

    assert selected == str(usable_report)


def test_discover_latest_authority_report_skips_mismatched_source_device(monkeypatch, tmp_path) -> None:
    fresh_root = tmp_path / "fresh"
    legacy_root = tmp_path / "legacy"
    monkeypatch.setattr(predictive, "AUTHORITY_FRESH_RUN_ROOT", fresh_root)
    monkeypatch.setattr(predictive, "AUTHORITY_RUN_ROOT", legacy_root)

    wrong_report = fresh_root / "20260605-144318_phone_source_authority" / "report.json"
    right_report = legacy_root / "20260605-144319_phone_source_authority" / "report.json"
    write_report(
        wrong_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 5",
                "source_output_device_name": "JBL Flip 5",
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -8.0,
                    "source_tone_phase_deg": 30.0,
                    "best_anti_tone_mag_dbfs": -6.0,
                    "best_anti_tone_phase_deg": 120.0,
                    "best_anti_amplitude": 0.04,
                }
            ],
        },
    )
    write_report(
        right_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -7.0,
                    "source_tone_phase_deg": 25.0,
                    "best_anti_tone_mag_dbfs": -5.5,
                    "best_anti_tone_phase_deg": 110.0,
                    "best_anti_amplitude": 0.05,
                }
            ],
        },
    )

    selected = predictive.discover_latest_authority_report("JBL Flip 6")

    assert selected == str(right_report)


def test_discover_latest_authority_report_prefers_pointer(monkeypatch, tmp_path) -> None:
    fresh_root = tmp_path / "fresh"
    legacy_root = tmp_path / "legacy"
    monkeypatch.setattr(predictive, "AUTHORITY_FRESH_RUN_ROOT", fresh_root)
    monkeypatch.setattr(predictive, "AUTHORITY_RUN_ROOT", legacy_root)

    pointed_report = fresh_root / "20260606-120000_phone_source_authority" / "report.json"
    older_report = fresh_root / "20260606-115000_phone_source_authority" / "report.json"
    write_report(
        pointed_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -7.0,
                    "source_tone_phase_deg": 25.0,
                    "best_anti_tone_mag_dbfs": -5.5,
                    "best_anti_tone_phase_deg": 110.0,
                    "best_anti_amplitude": 0.05,
                }
            ],
        },
    )
    write_report(
        older_report,
        {
            "config": {
                "source_output_device_spec": "JBL Flip 6",
                "source_output_device_name": "Huset JBL Flip 6",
            },
            "frequencies": [
                {
                    "frequency_hz": 180,
                    "source_tone_mag_dbfs": -8.0,
                    "source_tone_phase_deg": 20.0,
                    "best_anti_tone_mag_dbfs": -6.5,
                    "best_anti_tone_phase_deg": 105.0,
                    "best_anti_amplitude": 0.04,
                }
            ],
        },
    )
    pointer = fresh_root / "latest_report.json"
    pointer.write_text(json.dumps({"report_path": str(pointed_report)}), encoding="utf-8")

    selected = predictive.discover_latest_authority_report("JBL Flip 6")

    assert selected == str(pointed_report)


def test_load_report_pointer_returns_cached_setup_report(tmp_path) -> None:
    base_dir = tmp_path / "runs"
    report_path = base_dir / "20260606-120000_phone_testbed_setup" / "setup_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_setup_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = predictive.load_report_pointer(base_dir, "latest_setup_report.json")

    assert selected == report_path


def test_main_can_skip_prepare(monkeypatch, tmp_path, capsys) -> None:
    run_root = tmp_path / "runs" / "phone_predictive_180hz"
    run_dir = run_root / "20260606-120000_phone_predictive_180hz"
    report_path = run_dir / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(
            {
                "success_gate": {"ok": True},
                "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0},
            }
        ),
        encoding="utf-8",
    )

    calls: list[str] = []

    def fake_run_command(cmd, *, label, verbose=False):  # noqa: ANN001, ANN201
        calls.append(label)
        return None

    monkeypatch.setattr(predictive, "run_command", fake_run_command)
    monkeypatch.setattr(predictive, "latest_run_dir", lambda _path, **_kwargs: run_dir)
    monkeypatch.setattr(predictive, "load_json", lambda _path: {"success_gate": {"ok": True}, "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0}})
    monkeypatch.setattr(predictive, "build_experiment_wrapper_command", lambda _args: [sys.executable, "-c", "print('ok')"])
    monkeypatch.setattr(
        predictive,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 6",
            anti_output_device="MacBook Pro Speakers",
            server_url="http://127.0.0.1:8765",
            experiment_run_root=str(run_root),
            summary_file=None,
            verbose=False,
            source_amplitude=0.04,
            health_anti_amplitude=0.018,
            health_settle_sec=0.1,
            health_segment_sec=0.75,
            health_gap_sec=0.75,
            health_retries=1,
            run_health_diagnostic=False,
            skip_prepare=True,
            seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
            authority_report=None,
            source_frequency_hz=180.0,
            spsa_rounds=0,
            baseline_sec=1.0,
            score_sec=1.0,
            confirmation_candidates=1,
            confirmation_repeats=1,
            confirmation_score_sec=1.0,
            final_hold_sec=5.0,
            final_hold_segment_sec=5.0,
            final_hold_predictive_horizon_sec=0.2,
            final_hold_predictive_amplitude_step=0.003,
        ),
    )

    assert predictive.main() == 0
    assert calls == ["experiment"]
    output = capsys.readouterr().out
    assert "\"prep_report\": null" in output


def test_parse_args_uses_shorter_predictive_amplitude_step(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["run_phone_predictive_180hz.py"])

    args = predictive.parse_args()

    assert args.final_hold_predictive_amplitude_step == 0.004


def test_parse_args_uses_shorter_predictive_hold_segments(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["run_phone_predictive_180hz.py"])

    args = predictive.parse_args()

    assert args.final_hold_segment_sec == 1.0


def test_parse_args_uses_louder_health_anti_amplitude(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["run_phone_predictive_180hz.py"])

    args = predictive.parse_args()

    assert args.health_anti_amplitude == 0.03


def test_main_can_skip_prepare_even_with_health_diagnostic(monkeypatch, tmp_path) -> None:
    run_root = tmp_path / "runs" / "phone_predictive_180hz"
    run_dir = run_root / "20260606-120000_phone_predictive_180hz"
    report_path = run_dir / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(
            {
                "success_gate": {"ok": True},
                "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0},
            }
        ),
        encoding="utf-8",
    )
    diag_report_path = tmp_path / "authority" / "20260606-120100_phone_source_authority" / "report.json"
    diag_report_path.parent.mkdir(parents=True, exist_ok=True)
    diag_report_path.write_text(
        json.dumps(
            {
                "mode": "health_diagnostic",
                "source_visible": True,
                "all_have_authority": True,
            }
        ),
        encoding="utf-8",
    )

    calls: list[str] = []

    def fake_run_command(cmd, *, label, verbose=False):  # noqa: ANN001, ANN201
        calls.append(label)
        return None

    monkeypatch.setattr(predictive, "run_command", fake_run_command)
    monkeypatch.setattr(predictive, "latest_run_dir", lambda base_dir: diag_report_path.parent if "source_authority" in str(base_dir) else run_dir)
    monkeypatch.setattr(predictive, "load_report_pointer", lambda base_dir, pointer_name: diag_report_path if "source_authority" in str(base_dir) else report_path)
    monkeypatch.setattr(predictive, "load_json", lambda _path: {"mode": "health_diagnostic", "source_visible": True, "all_have_authority": True} if "authority" in str(_path) else {"success_gate": {"ok": True}, "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0}})
    monkeypatch.setattr(predictive, "run_source_visibility_self_calibration", lambda *, args: (0.08, {"selected_source_amplitude": 0.08}))
    monkeypatch.setattr(predictive, "build_experiment_wrapper_command", lambda _args: [sys.executable, "-c", "print('ok')"])
    monkeypatch.setattr(
        predictive,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 6",
            anti_output_device="MacBook Pro Speakers",
            server_url="http://127.0.0.1:8765",
            experiment_run_root=str(run_root),
            summary_file=None,
            verbose=False,
            source_amplitude=0.04,
            health_source_amplitude=0.06,
            health_source_amplitude_fallback=0.10,
            health_anti_amplitude=0.018,
            health_settle_sec=0.1,
            health_segment_sec=0.75,
            health_gap_sec=0.75,
            health_retries=0,
            run_health_diagnostic=True,
            skip_prepare=True,
            seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
            authority_report=None,
            source_frequency_hz=180.0,
            spsa_rounds=0,
            baseline_sec=1.0,
            score_sec=1.0,
            confirmation_candidates=1,
            confirmation_repeats=1,
            confirmation_score_sec=1.0,
            final_hold_sec=5.0,
            final_hold_segment_sec=5.0,
            final_hold_predictive_horizon_sec=0.2,
            final_hold_predictive_amplitude_step=0.003,
        ),
    )

    assert predictive.main() == 0
    assert calls == ["diagnostic[1]", "experiment"]


def test_main_self_calibrates_health_source_amplitude_before_diagnostic(monkeypatch, tmp_path) -> None:
    run_root = tmp_path / "runs" / "phone_predictive_180hz"
    run_dir = run_root / "20260606-120000_phone_predictive_180hz"
    report_path = run_dir / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(
            {
                "success_gate": {"ok": True},
                "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0},
            }
        ),
        encoding="utf-8",
    )
    diag_report_path = tmp_path / "authority" / "20260606-120100_phone_source_authority" / "report.json"
    diag_report_path.parent.mkdir(parents=True, exist_ok=True)
    diag_report_path.write_text(
        json.dumps(
            {
                "mode": "health_diagnostic",
                "source_visible": True,
                "all_have_authority": True,
            }
        ),
        encoding="utf-8",
    )

    calls: list[tuple[str, list[str]]] = []

    def fake_run_command(cmd, *, label, verbose=False):  # noqa: ANN001, ANN201
        calls.append((label, cmd))
        return None

    monkeypatch.setattr(predictive, "run_command", fake_run_command)
    monkeypatch.setattr(predictive, "load_report_pointer", lambda base_dir, pointer_name: diag_report_path if "source_authority" in str(base_dir) else report_path)
    monkeypatch.setattr(predictive, "load_json", lambda _path: {"mode": "health_diagnostic", "source_visible": True, "all_have_authority": True} if "authority" in str(_path) else {"success_gate": {"ok": True}, "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0}})
    monkeypatch.setattr(predictive, "run_source_visibility_self_calibration", lambda *, args: (0.08, {"selected_source_amplitude": 0.08}))
    monkeypatch.setattr(predictive, "build_experiment_wrapper_command", lambda _args: [sys.executable, "-c", "print('ok')"])
    monkeypatch.setattr(
        predictive,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 6",
            anti_output_device="MacBook Pro Speakers",
            server_url="http://127.0.0.1:8765",
            experiment_run_root=str(run_root),
            summary_file=None,
            verbose=False,
            source_amplitude=0.04,
            health_source_amplitude=0.06,
            health_source_amplitude_fallback=0.10,
            health_anti_amplitude=0.018,
            health_settle_sec=0.1,
            health_segment_sec=0.75,
            health_gap_sec=0.75,
            health_retries=0,
            run_health_diagnostic=True,
            skip_prepare=True,
            seed_report=str(ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"),
            authority_report=None,
            source_frequency_hz=180.0,
            spsa_rounds=0,
            baseline_sec=1.0,
            score_sec=1.0,
            confirmation_candidates=1,
            confirmation_repeats=1,
            confirmation_score_sec=1.0,
            final_hold_sec=5.0,
            final_hold_segment_sec=5.0,
            final_hold_predictive_horizon_sec=0.2,
            final_hold_predictive_amplitude_step=0.003,
        ),
    )

    assert predictive.main() == 0
    diagnostic_cmd = next(cmd for label, cmd in calls if label == "diagnostic[1]")
    assert diagnostic_cmd[diagnostic_cmd.index("--source-amplitude") + 1] == "0.08"


def test_source_visibility_self_calibration_selects_visible_amplitude(monkeypatch, tmp_path) -> None:
    run_root = tmp_path / "runs" / "phone_predictive_180hz"
    calibration_run_dir = run_root / "source_visibility_calibration" / "20260607-133900_phone_source_visibility"
    calibration_run_dir.mkdir(parents=True, exist_ok=True)
    (calibration_run_dir / "report.json").write_text(
        json.dumps(
            {
                "config": {
                    "source_output_device_spec": "JBL Flip 6",
                    "source_output_device_name": "Huset JBL Flip 6",
                },
                "visible_amplitudes": [0.04, 0.08],
                "results": [],
            }
        ),
        encoding="utf-8",
    )

    def fail_if_called(*_args, **_kwargs):  # noqa: ANN001, ANN201
        raise AssertionError("source visibility calibration should use the cached report")

    monkeypatch.setattr(predictive.subprocess, "run", fail_if_called)

    candidate, calibration = predictive.run_source_visibility_self_calibration(
        args=SimpleNamespace(
            experiment_run_root=str(run_root),
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 6",
            source_frequency_hz=180.0,
        )
    )

    assert candidate == 0.04
    assert calibration is not None
    assert calibration["seed_source"] == "cached_source_visibility"
