from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TESTS = ROOT / "tests"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(TESTS))

from optimize_sim import summarize_reductions  # noqa: E402


def test_summarize_reductions_reports_robust_metrics() -> None:
    summary = summarize_reductions([4.0, 2.0, -1.0, 3.0])
    assert summary["mean_reduction_db"] == 2.0
    assert summary["median_reduction_db"] == 2.5
    assert summary["worst_case_reduction_db"] == -1.0
    assert "robust_score" in summary

