from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_source_cancellation_baseline.py"
QUIET_SPOT_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"

spec = importlib.util.spec_from_file_location("run_lg_default_source_cancellation_baseline", SCRIPT)
assert spec is not None and spec.loader is not None
baseline = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = baseline
spec.loader.exec_module(baseline)

quiet_spot_spec = importlib.util.spec_from_file_location("run_phone_quiet_spot_search", QUIET_SPOT_SCRIPT)
assert quiet_spot_spec is not None and quiet_spot_spec.loader is not None
quiet_spot = importlib.util.module_from_spec(quiet_spot_spec)
sys.modules[quiet_spot_spec.name] = quiet_spot
quiet_spot_spec.loader.exec_module(quiet_spot)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 18, 10, 15, tzinfo=timezone.utc)


def test_main_runs_continuous_quiet_spot_search(tmp_path: Path, monkeypatch) -> None:
    run_root = tmp_path / "runs"

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        if label == "prepare":
            prep_dir = Path(cmd[cmd.index("--run-dir") + 1])
            prep_run_dir = prep_dir / "20260618-101400_phone_testbed_setup"
            prep_run_dir.mkdir(parents=True, exist_ok=True)
            (prep_run_dir / "setup_report.json").write_text(json.dumps({"ok": True}) + "\n", encoding="utf-8")
            return
        if label == "quiet-spot":
            assert cmd[cmd.index("--final-hold-sec") + 1] == "10"
            assert cmd[cmd.index("--final-control-sec") + 1] == "10.0"
            assert cmd[cmd.index("--final-hold-segment-sec") + 1] == "10.0"
            assert "--interleave-control" not in cmd
            assert cmd[cmd.index("--final-hold-relock-rounds") + 1] == "1"
            assert cmd[cmd.index("--final-hold-lock-amplitude-step") + 1] == "0.003"
            assert cmd[cmd.index("--final-hold-lock-phase-step-deg") + 1] == "3.0"
            output_dir = Path(cmd[cmd.index("--output-dir") + 1])
            output_dir.mkdir(parents=True, exist_ok=True)
            quiet_run_dir = output_dir / "20260618-101500_phone_quiet_spot_search"
            quiet_run_dir.mkdir(parents=True, exist_ok=True)
            report = {
                "baseline_score": {"rms_mean_dbfs": -43.0, "tone_mag_mean_dbfs": -78.0},
                "best_score": {"candidate": {"frequency_hz": 180.0, "amplitude": 0.025, "phase_deg": 345.0}, "reduction_db": 4.0, "tone_reduction_db": 2.0},
                "confirmed_best_summary": {
                    "candidate": {"frequency_hz": 180.0, "amplitude": 0.025, "phase_deg": 345.0},
                    "repeat_count": 3,
                    "reduction_mean_db": 3.2,
                    "reduction_min_db": 2.3,
                    "reduction_max_db": 4.6,
                    "rms_mean_dbfs": -39.9,
                    "scores": [
                        {"reduction_db": 2.3, "tone_reduction_db": 1.0},
                        {"reduction_db": 3.2, "tone_reduction_db": 2.0},
                        {"reduction_db": 4.6, "tone_reduction_db": 3.0},
                    ],
                },
                "final_score": {
                    "candidate": {"frequency_hz": 180.0, "amplitude": 0.025, "phase_deg": 351.0},
                    "rms_mean_dbfs": -39.0,
                    "reduction_db": 4.0,
                    "tone_reduction_db": 3.0,
                    "segment_summary": [
                        {
                            "candidate": {"rms_mean_dbfs": -39.0, "tone_mag_mean_dbfs": -80.0},
                            "control": {"rms_mean_dbfs": -43.0, "tone_mag_mean_dbfs": -83.0},
                        },
                        {
                            "candidate": {"rms_mean_dbfs": -40.0, "tone_mag_mean_dbfs": -81.0},
                            "control": {"rms_mean_dbfs": -42.0, "tone_mag_mean_dbfs": -82.0},
                        },
                    ],
                },
                "success_gate": {"ok": False, "failed_checks": ["control_capture"], "reason": "missing final control capture"},
            }
            (quiet_run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            return
        raise AssertionError(f"unexpected label: {label}")

    monkeypatch.setattr(baseline, "run_command", fake_run_command)
    monkeypatch.setattr(baseline, "datetime", _FixedDatetime)
    monkeypatch.setattr(
        baseline,
        "parse_args",
        lambda: SimpleNamespace(
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            anti_output_device="MacBook Pro Speakers",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=70,
            final_hold_relock_rounds=1,
            final_hold_lock_amplitude_step=0.003,
            final_hold_lock_phase_step_deg=3.0,
            final_hold_predictive_track=False,
            final_hold_predictive_horizon_sec=0.2,
            final_hold_predictive_amplitude_step=0.004,
            final_hold_predictive_min_confidence_db=0.25,
            final_hold_predictive_min_stability_score=0.0,
            final_hold_predictive_complex_gain=0.75,
            final_hold_anti_floor=0.018,
            final_control_sec=10.0,
            final_hold_segment_sec=10.0,
            output_dir=str(run_root),
        ),
    )

    exit_code = baseline.main()

    run_dir = run_root / "20260618-101500_lg_default_source_cancellation_baseline"
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary["summary"]["confirmation_count"] == 3
    assert summary["summary"]["confirmation_reduction_mean_db"] == 3.2
    assert summary["summary"]["confirmation_reduction_std_db"] is not None
    assert summary["summary"]["final_hold_reduction_mean_db"] == 4.0
    assert summary["summary"]["final_hold_reduction_std_db"] is not None
    assert summary["summary"]["best_candidate"]["amplitude"] == 0.025
    assert report["summary"]["baseline_rms_dbfs"] == -43.0


def test_attach_separate_final_control_score_recomputes_reduction() -> None:
    final_score = {
        "phase": "final_hold",
        "rms_mean_dbfs": -43.0,
        "tone_mag_mean_dbfs": -83.0,
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.025, "phase_deg": 345.0},
    }
    control_score = {
        "phase": "final_control",
        "sample_count": 4,
        "rms_mean_dbfs": -39.0,
        "tone_mag_mean_dbfs": -80.0,
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.0, "phase_deg": 345.0},
    }

    updated = quiet_spot.attach_separate_final_control_score(final_score, control_score)

    assert updated["local_control_score"] == control_score
    assert updated["reduction_db"] == 4.0
    assert updated["tone_reduction_db"] == 3.0
    assert updated["priority_score"] == 3.0
