from __future__ import annotations

import importlib.util
import json
import sys
from types import SimpleNamespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_experiment.py"

spec = importlib.util.spec_from_file_location("run_phone_experiment", SCRIPT)
assert spec is not None and spec.loader is not None
experiment = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = experiment
spec.loader.exec_module(experiment)


def test_summary_uses_output_dir_and_names_missing_control_capture() -> None:
    report = {
        "mode": "quiet_spot_search",
        "success_gate": {
            "ok": False,
            "failed_checks": ["control_capture", "reduction"],
            "reason": "missing final control capture",
        },
        "final_score": {
            "reduction_db": None,
            "tone_reduction_db": None,
            "local_control_score": {
                "sample_count": 0,
            },
        },
        "best_score": {
            "reduction_db": 0.5,
            "tone_reduction_db": 0.25,
            "candidate": {
                "frequency_hz": 180.0,
                "amplitude": 0.000928,
                "phase_deg": 201.983,
            },
        },
    }

    summary = experiment.summarize_report(report, run_dir=ROOT / "runs" / "phone_predictive_180hz" / "demo")

    assert summary["final_tone_reduction_db"] is None
    assert summary["final_tone_reduction_db_reason"] == "missing final control capture"
    assert summary["best_tone_reduction_db"] == 0.25


def test_format_tone_reduction_names_missing_reason() -> None:
    assert experiment.format_tone_reduction(None, "missing final control capture") == "missing(missing final control capture)"
    assert experiment.format_tone_reduction(1.25) == "1.25"


def test_resolve_diagnostic_frequencies_uses_source_frequency_for_default_probe() -> None:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_predictive_180hz.py"),
    ]

    assert experiment.resolve_diagnostic_frequencies(command, "140") == "180"
    assert experiment.resolve_diagnostic_frequencies(command, "140,180") == "140,180"


def test_wrapper_injects_short_two_probe_diagnostic_defaults() -> None:
    args = SimpleNamespace(
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        server_url="http://127.0.0.1:8765",
        experiment_run_root="runs/phone_predictive_180hz",
        report_name="report.json",
        diagnostic_frequencies_hz="140",
        diagnostic_source_amplitude=0.06,
        diagnostic_anti_amplitude=0.018,
        diagnostic_settle_sec=0.2,
        diagnostic_segment_sec=2.0,
        diagnostic_gap_sec=1.0,
        diagnostic_probe_repeats=2,
        diagnostic_round_gap_sec=0.25,
        diagnostic_retries=0,
        skip_prepare=False,
        skip_diagnostic=False,
        verbose=False,
        summary_file=None,
        command=["--", sys.executable, str(ROOT / "scripts" / "run_phone_predictive_180hz.py"), "--source-output-device", "JBL Flip 6", "--anti-output-device", "MacBook Pro Speakers"],
    )

    diagnostic_cmd = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_source_authority.py"),
        "--health-diagnostic",
        "--server-url",
        args.server_url,
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--health-frequency-hz",
        args.diagnostic_frequencies_hz,
        "--source-amplitude",
        str(args.diagnostic_source_amplitude),
        "--anti-amplitude",
        str(args.diagnostic_anti_amplitude),
        "--settle-sec",
        str(args.diagnostic_settle_sec),
        "--health-segment-sec",
        str(args.diagnostic_segment_sec),
        "--health-gap-sec",
        str(args.diagnostic_gap_sec),
        "--health-probe-repeats",
        str(args.diagnostic_probe_repeats),
        "--health-round-gap-sec",
        str(args.diagnostic_round_gap_sec),
    ]

    assert diagnostic_cmd[diagnostic_cmd.index("--health-segment-sec") + 1] == "2.0"
    assert diagnostic_cmd[diagnostic_cmd.index("--health-gap-sec") + 1] == "1.0"
    assert "--health-probe-repeats" in diagnostic_cmd
    assert diagnostic_cmd[diagnostic_cmd.index("--health-probe-repeats") + 1] == "2"
    assert diagnostic_cmd[diagnostic_cmd.index("--health-round-gap-sec") + 1] == "0.25"


def test_normalize_experiment_command_keeps_source_calibration_enabled() -> None:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_quiet_spot_search.py"),
    ]

    normalized = experiment.normalize_experiment_command(command, source_amplitude=0.04)

    assert "--skip-source-calibration" not in normalized
    assert normalized[normalized.index("--source-amplitude") + 1] == "0.04"


def test_load_report_pointer_returns_report_path(tmp_path) -> None:
    base_dir = tmp_path / "runs"
    report_path = base_dir / "20260606-120000_phone_testbed_setup" / "setup_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_setup_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = experiment.load_report_pointer(base_dir, "latest_setup_report.json")

    assert selected == report_path


def test_latest_report_pointer_returns_report_path(tmp_path) -> None:
    base_dir = tmp_path / "runs"
    report_path = base_dir / "20260606-120000_phone_predictive_180hz" / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = experiment.load_report_pointer(base_dir, "latest_report.json")

    assert selected == report_path


def test_cached_diagnostic_report_pointer_returns_report_path(tmp_path) -> None:
    base_dir = tmp_path / "runs" / "phone_source_authority"
    report_path = base_dir / "20260606-120100_phone_source_authority" / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
    pointer_path = base_dir / "latest_report.json"
    pointer_path.write_text(json.dumps({"report_path": str(report_path)}), encoding="utf-8")

    selected = experiment.load_report_pointer(base_dir, "latest_report.json")

    assert selected == report_path
