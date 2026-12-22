from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime as real_datetime, timezone
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_acceptance_benchmark.py"

spec = importlib.util.spec_from_file_location("run_lg_default_acceptance_benchmark", SCRIPT)
assert spec is not None and spec.loader is not None
bench = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bench
spec.loader.exec_module(bench)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 18, 10, 45, tzinfo=timezone.utc)


def test_main_aggregates_multiple_lg_baseline_runs(tmp_path: Path, monkeypatch) -> None:
    output_root = tmp_path / "runs"
    call_count = {"count": 0}

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        call_count["count"] += 1
        baseline_output_dir = Path(cmd[cmd.index("--output-dir") + 1])
        baseline_output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = baseline_output_dir / f"20260618-1045{call_count['count']:02d}_lg_default_source_cancellation_baseline"
        run_dir.mkdir(parents=True, exist_ok=True)
        summary = {
            "summary": {
                "baseline_rms_dbfs": -50.0 + call_count["count"],
                "baseline_tone_mag_dbfs": -80.0,
                "final_candidate_rms_dbfs": -40.0 + call_count["count"],
                "final_control_rms_dbfs": -41.0 + call_count["count"],
                "final_control_tone_mag_dbfs": -81.0,
                "confirmation_count": 3,
                "confirmation_reduction_mean_db": float(call_count["count"]),
                "confirmation_reduction_std_db": 0.25 * call_count["count"],
                "final_hold_reduction_mean_db": 0.5 * call_count["count"],
                "final_hold_reduction_std_db": 0.1 * call_count["count"],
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
            repeats=3,
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=70,
        ),
    )

    exit_code = bench.main()
    benchmark_dir = output_root / "20260618-104500_lg_default_acceptance_benchmark"
    summary = json.loads((benchmark_dir / "summary.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert call_count["count"] == 3
    assert summary["round_count"] == 3
    assert summary["positive_final_hold_count"] == 3
    assert summary["passes_benchmark"] is True
    assert summary["final_hold_reduction_mean_db"]["mean"] == 1.0
    assert summary["confirmation_reduction_mean_db"]["mean"] == 2.0
    assert summary["source_only_rms_dbfs"]["mean"] == -48.0
    assert summary["cancellation_rms_dbfs"]["mean"] == -38.0
    assert summary["control_rms_dbfs"]["mean"] == -39.0
