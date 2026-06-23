from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_hold_margin_benchmark.py"

spec = importlib.util.spec_from_file_location("run_lg_default_hold_margin_benchmark", SCRIPT)
assert spec is not None and spec.loader is not None
bench = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bench
spec.loader.exec_module(bench)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 18, 11, 20, tzinfo=timezone.utc)


def test_main_compares_candidate_against_canonical_benchmark(tmp_path: Path, monkeypatch) -> None:
    output_root = tmp_path / "runs"
    call_count = {"count": 0}

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        call_count["count"] += 1
        output_dir = Path(cmd[cmd.index("--output-dir") + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = output_dir / f"20260618-1120{call_count['count']:02d}_lg_default_source_cancellation_baseline"
        run_dir.mkdir(parents=True, exist_ok=True)
        is_candidate = label.startswith("candidate_")
        expected_rounds = "2" if is_candidate else "1"
        expected_amp = "0.0025" if is_candidate else "0.003"
        expected_phase = "2.0" if is_candidate else "3.0"
        assert cmd[cmd.index("--final-hold-relock-rounds") + 1] == expected_rounds
        assert cmd[cmd.index("--final-hold-lock-amplitude-step") + 1] == expected_amp
        assert cmd[cmd.index("--final-hold-lock-phase-step-deg") + 1] == expected_phase
        assert cmd[cmd.index("--final-control-sec") + 1] == "10"
        assert cmd[cmd.index("--final-hold-segment-sec") + 1] == "10"
        assert "--interleave-control" not in cmd
        summary = {
            "summary": {
                "baseline_rms_dbfs": -50.0,
                "baseline_tone_mag_dbfs": -80.0,
                "final_candidate_rms_dbfs": -42.0 if is_candidate else -42.7,
                "final_control_rms_dbfs": -43.0 if is_candidate else -43.3,
                "final_control_tone_mag_dbfs": -81.0,
                "confirmation_count": 3,
                "confirmation_reduction_mean_db": 0.9 if is_candidate else 0.4,
                "confirmation_reduction_std_db": 0.1,
                "final_hold_reduction_mean_db": 1.1 if is_candidate else 0.4,
                "final_hold_reduction_std_db": 0.2,
                "success_gate_ok": True,
                "success_gate_failed_checks": [],
                "success_gate_reason": None,
            }
        }
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        (run_dir / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    monkeypatch.setattr(bench, "run_command", fake_run_command)
    monkeypatch.setattr(bench, "datetime", _FixedDatetime)
    monkeypatch.setattr(
        bench,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 5",
            anti_output_device="MacBook Pro Speakers",
            output_dir=str(output_root),
            repeats=2,
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=70,
            candidate_final_hold_relock_rounds=2,
            candidate_final_hold_lock_amplitude_step=0.0025,
            candidate_final_hold_lock_phase_step_deg=2.0,
            candidate_final_hold_predictive_track=False,
            candidate_final_hold_predictive_horizon_sec=0.2,
            candidate_final_hold_predictive_amplitude_step=0.004,
            candidate_final_hold_predictive_min_confidence_db=0.25,
            candidate_final_hold_predictive_min_stability_score=0.0,
            candidate_final_hold_predictive_complex_gain=0.75,
            candidate_final_hold_anti_floor=0.018,
        ),
    )

    exit_code = bench.main()
    benchmark_dir = output_root / "20260618-112000_lg_default_hold_margin_benchmark"
    summary = json.loads((benchmark_dir / "summary.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert call_count["count"] == 4
    assert summary["round_count"] == 2
    assert summary["positive_candidate_final_hold_count"] == 2
    assert summary["positive_candidate_baseline_reduction_count"] == 0
    assert summary["passes_benchmark"] is True
    assert summary["passes_stronger_target"] is False
    assert round(summary["candidate_minus_canonical_final_hold_reduction_mean_db"]["mean"], 1) == 0.7
    assert summary["canonical_final_hold_reduction_mean_db"]["mean"] == 0.4
    assert summary["candidate_final_hold_reduction_mean_db"]["mean"] == 1.1
    assert summary["baseline_minus_candidate_final_hold_reduction_db"]["mean"] == -8.0


def test_main_can_enable_predictive_candidate_path(tmp_path: Path, monkeypatch) -> None:
    output_root = tmp_path / "runs"
    call_count = {"count": 0}

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        call_count["count"] += 1
        output_dir = Path(cmd[cmd.index("--output-dir") + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = output_dir / f"20260618-1125{call_count['count']:02d}_lg_default_source_cancellation_baseline"
        run_dir.mkdir(parents=True, exist_ok=True)
        is_candidate = label.startswith("candidate_")
        if is_candidate:
            assert "--final-hold-predictive-track" in cmd
            assert cmd[cmd.index("--final-hold-relock-rounds") + 1] == "2"
        summary = {
            "summary": {
                "baseline_rms_dbfs": -50.0,
                "baseline_tone_mag_dbfs": -80.0,
                "final_candidate_rms_dbfs": -41.0,
                "final_control_rms_dbfs": -43.0,
                "final_control_tone_mag_dbfs": -81.0,
                "confirmation_count": 3,
                "confirmation_reduction_mean_db": 1.0,
                "confirmation_reduction_std_db": 0.1,
                "final_hold_reduction_mean_db": 2.0,
                "final_hold_reduction_std_db": 0.2,
                "success_gate_ok": True,
                "success_gate_failed_checks": [],
                "success_gate_reason": None,
            }
        }
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        (run_dir / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    monkeypatch.setattr(bench, "run_command", fake_run_command)
    monkeypatch.setattr(bench, "datetime", _FixedDatetime)
    monkeypatch.setattr(
        bench,
        "parse_args",
        lambda: SimpleNamespace(
            source_output_device="JBL Flip 5",
            anti_output_device="MacBook Pro Speakers",
            output_dir=str(output_root),
            repeats=1,
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=70,
            candidate_final_hold_relock_rounds=2,
            candidate_final_hold_lock_amplitude_step=0.0025,
            candidate_final_hold_lock_phase_step_deg=2.0,
            candidate_final_hold_predictive_track=True,
            candidate_final_hold_predictive_horizon_sec=0.2,
            candidate_final_hold_predictive_amplitude_step=0.004,
            candidate_final_hold_predictive_min_confidence_db=0.25,
            candidate_final_hold_predictive_min_stability_score=0.0,
            candidate_final_hold_predictive_complex_gain=0.75,
            candidate_final_hold_anti_floor=0.018,
        ),
    )

    exit_code = bench.main()
    benchmark_dir = output_root / "20260618-112000_lg_default_hold_margin_benchmark"
    summary = json.loads((benchmark_dir / "summary.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert call_count["count"] == 2
    assert summary["candidate_final_hold_predictive_track"] is True
    assert summary["candidate_final_hold_relock_rounds"] == 2
