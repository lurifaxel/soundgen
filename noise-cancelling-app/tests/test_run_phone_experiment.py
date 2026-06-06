from __future__ import annotations

import importlib.util
import sys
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
