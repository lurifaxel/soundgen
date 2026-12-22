from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "select_lg_180hz_gate_shortlist.py"


def write_summary(path: Path, *, source_only_mean: float, delta: float) -> None:
    canonical_mean = -14.0
    candidate_mean = canonical_mean + delta
    summary = {
        "summary": {
            "baseline_minus_candidate_final_hold_reduction_db": {"mean": source_only_mean},
            "candidate_final_hold_reduction_mean_db": {"mean": candidate_mean},
            "canonical_final_hold_reduction_mean_db": {"mean": canonical_mean},
            "candidate_minus_canonical_final_hold_reduction_mean_db": {"mean": delta},
            "passes_benchmark": delta >= 0.5,
        }
    }
    path.write_text(json.dumps(summary), encoding="utf-8")


def test_shortlist_selects_exactly_one_promotable_summary(tmp_path: Path) -> None:
    failed_a = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    failed_b = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_96" / "summary.json"
    winner = tmp_path / "runs" / "lg_180hz_promoted_winner_hardware_smoke" / "summary.json"
    for path, source_only_mean, delta in (
        (failed_a, -22.0, -0.5),
        (failed_b, -21.0, -0.2),
        (winner, 1.017, 0.5176402864759311),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        write_summary(path, source_only_mean=source_only_mean, delta=delta)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(failed_a),
            str(failed_b),
            str(winner),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"promotable_count": 1' in proc.stdout
    assert '"selected": {' in proc.stdout
    assert str(winner) in proc.stdout


def test_shortlist_rejects_when_no_summary_passes(tmp_path: Path) -> None:
    failed_a = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    failed_b = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_96" / "summary.json"
    for path, source_only_mean, delta in ((failed_a, -22.0, -0.5), (failed_b, 0.484, -0.1)):
        path.parent.mkdir(parents=True, exist_ok=True)
        write_summary(path, source_only_mean=source_only_mean, delta=delta)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(failed_a),
            str(failed_b),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 2
    assert '"promotable_count": 0' in proc.stdout
    assert '"selected": null' in proc.stdout
