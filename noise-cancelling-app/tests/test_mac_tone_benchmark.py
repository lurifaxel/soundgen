from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_mac_tone_benchmark.py"

spec = importlib.util.spec_from_file_location("run_mac_tone_benchmark", SCRIPT)
assert spec is not None and spec.loader is not None
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


def _trial(reduction: float, amplified: bool = False) -> dict:
    return {
        "run_dir": "run",
        "summary_svg": "tone_summary.svg",
        "report_json": "report.json",
        "before_tone_mag_db": 40.0,
        "after_tone_mag_db": 40.0 - reduction,
        "estimated_reduction_db": reduction,
        "wideband_rms_before_db": -40.0,
        "wideband_rms_after_db": -42.0,
        "amplified": amplified,
        "tone_path_aware": {"enabled": True},
    }


def test_summarize_trial_contains_report_fields() -> None:
    summary = bench.summarize_trial(
        {
            "report": {
                "before": {"tone_mag_db": 42.0, "wideband_rms_db": -40.0},
                "after": {"tone_mag_db": 37.0, "wideband_rms_db": -42.0},
                "estimated_reduction_db": 5.0,
                "tone_path_aware": {"enabled": True},
            },
            "summary_svg": "tone_summary.svg",
        },
        Path("/tmp/run"),
    )

    assert summary["summary_svg"] == "tone_summary.svg"
    assert summary["report_json"] == "report.json"
    assert summary["before_tone_mag_db"] == 42.0
    assert summary["after_tone_mag_db"] == 37.0
    assert summary["estimated_reduction_db"] == 5.0
    assert summary["amplified"] is False


def test_summarize_round_and_benchmark_schema() -> None:
    round_info = bench.summarize_round(
        1,
        {"run_dir": "probe", "summary_svg": "secondary_path_summary.svg", "report_json": "report.json", "secondary_path": {}},
        {
            "no_cancel": _trial(0.0),
            "hillclimb": _trial(7.0),
            "path_aware": _trial(8.0),
        },
    )

    assert round_info["round"] == 1
    assert round_info["comparison"]["path_aware_beats_hillclimb"] is True
    assert round_info["comparison"]["path_aware_safe"] is True

    summary = bench.summarize_benchmark([round_info])
    assert summary["round_count"] == 1
    assert summary["path_aware_beats_hillclimb"] is True
    assert summary["path_aware_safe"] is True
    assert summary["passes_target"] is True
    assert "trial_stats" in summary
    assert "path_aware_vs_hillclimb_db" in summary


def test_safety_gate_rejects_amplifying_path_aware_trial() -> None:
    round_info = bench.summarize_round(
        1,
        {"run_dir": "probe", "summary_svg": "secondary_path_summary.svg", "report_json": "report.json", "secondary_path": {}},
        {
            "no_cancel": _trial(0.0),
            "hillclimb": _trial(6.5),
            "path_aware": _trial(-2.0, amplified=True),
        },
    )

    summary = bench.summarize_benchmark([round_info])
    assert summary["path_aware_safe"] is False
    assert summary["path_aware_beats_hillclimb"] is False
    assert summary["passes_target"] is False
