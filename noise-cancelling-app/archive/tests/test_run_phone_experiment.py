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
        diagnostic_probe_repeats=1,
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
    assert diagnostic_cmd[diagnostic_cmd.index("--health-probe-repeats") + 1] == "1"
    assert diagnostic_cmd[diagnostic_cmd.index("--health-round-gap-sec") + 1] == "0.25"


def test_normalize_experiment_command_keeps_source_calibration_enabled() -> None:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_quiet_spot_search.py"),
    ]

    normalized = experiment.normalize_experiment_command(command, source_amplitude=0.04)

    assert "--skip-source-calibration" not in normalized
    assert normalized[normalized.index("--source-amplitude") + 1] == "0.04"


def test_infer_wrapper_root_prefers_predictive_default_root() -> None:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_predictive_180hz.py"),
    ]

    assert experiment.infer_wrapper_root(command) == ROOT / "runs" / "phone_predictive_180hz"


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


def test_adjust_diagnostic_amplitudes_raises_both_faint_source_and_anti() -> None:
    source_next, anti_next = experiment.adjust_diagnostic_amplitudes(
        diag_summary={
            "source_delta_db": -6.306632840019937,
            "anti_delta_db": 17.331134109335988,
            "source_tone_delta_db": -6.306632840019937,
            "anti_tone_delta_db": 7.305622171181973,
        },
        source_amplitude=0.06,
        anti_amplitude=0.018,
    )

    assert round(source_next, 3) == 0.124
    assert round(anti_next, 3) == 0.018


def test_source_visibility_self_calibration_uses_cached_report(monkeypatch, tmp_path) -> None:
    cache_root = tmp_path / "runs" / "phone_source_visibility"
    report_path = cache_root / "20260607-130000_phone_source_visibility" / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(
            {
                "config": {
                    "source_output_device_spec": "JBL Flip 6",
                    "source_output_device_name": "Huset JBL Flip 6",
                    "source_amplitudes": [0.04, 0.08],
                },
                "visible_amplitudes": [0.08, 0.04],
                "results": [],
            }
        ),
        encoding="utf-8",
    )

    def fail_if_called(*_args, **_kwargs):  # noqa: ANN001, ANN201
        raise AssertionError("source visibility calibration should use the cached report")

    monkeypatch.setattr(experiment.subprocess, "run", fail_if_called)

    selected, calibration = experiment.run_source_visibility_self_calibration(
        source_output_device="JBL Flip 6",
        server_url="http://127.0.0.1:8765",
        source_frequency_hz=180.0,
        experiment_run_root=str(tmp_path / "runs" / "phone_predictive_180hz"),
        verbose=False,
    )

    assert selected == 0.04
    assert calibration is not None
    assert calibration["seed_source"] == "cached_source_visibility"
    assert calibration["calibration_report"] == str(report_path)


def test_main_self_calibrates_source_amplitude_before_diagnostic(monkeypatch, tmp_path) -> None:
    run_root = tmp_path / "runs" / "phone_predictive_180hz"
    run_dir = run_root / "20260606-120000_phone_predictive_180hz"
    report_path = run_dir / "report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("{}", encoding="utf-8")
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

    monkeypatch.setattr(experiment, "run_command", fake_run_command)
    monkeypatch.setattr(experiment, "resolve_sounddevice_output_device_spec", lambda device_spec, role: (1 if role == "source" else 2, f"{device_spec}"))
    monkeypatch.setattr(experiment, "run_source_visibility_self_calibration", lambda *, source_output_device, server_url, source_frequency_hz, experiment_run_root, verbose=False: (0.08, {"selected_source_amplitude": 0.08}))
    monkeypatch.setattr(experiment, "load_report_pointer", lambda base_dir, pointer_name: diag_report_path if "source_authority" in str(base_dir) else report_path)
    monkeypatch.setattr(
        experiment,
        "load_json",
        lambda _path: {
            "mode": "health_diagnostic",
            "source_visible": True,
            "anti_visible": True,
            "source_delta_db": 0.5,
            "anti_delta_db": 0.5,
            "all_have_authority": True,
        }
        if "authority" in str(_path)
        else {"success_gate": {"ok": True}, "final_score": {"reduction_db": 6.0, "tone_reduction_db": 6.0}},
    )
    monkeypatch.setattr(
        experiment,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 6",
            anti_output_device="MacBook Pro Speakers",
            server_url="http://127.0.0.1:8765",
            experiment_run_root=str(run_root),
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
            skip_prepare=True,
            skip_diagnostic=False,
            verbose=False,
            summary_file=None,
            command=["--", sys.executable, str(ROOT / "scripts" / "run_phone_predictive_180hz.py")],
        ),
    )

    assert experiment.main() == 0
    diagnostic_cmd = next(cmd for label, cmd in calls if label == "diagnostic[1]")
    assert diagnostic_cmd[diagnostic_cmd.index("--source-amplitude") + 1] == "0.08"
