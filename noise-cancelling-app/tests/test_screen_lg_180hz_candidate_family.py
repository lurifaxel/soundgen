from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "screen_lg_180hz_candidate_family.py"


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


def test_screen_family_selects_known_positive_summary(tmp_path: Path) -> None:
    family_root = tmp_path / "family"
    failed = family_root / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    winner = family_root / "lg_180hz_promoted_winner_hardware_smoke" / "summary.json"
    failed.parent.mkdir(parents=True, exist_ok=True)
    winner.parent.mkdir(parents=True, exist_ok=True)
    write_summary(failed, source_only_mean=-22.0, delta=-0.5)
    write_summary(winner, source_only_mean=1.017, delta=0.5176402864759311)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--summary-root",
            str(family_root),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"promotable_count": 1' in proc.stdout
    assert str(winner) in proc.stdout


def test_screen_family_rejects_when_family_has_no_pass(tmp_path: Path) -> None:
    family_root = tmp_path / "family"
    failed = family_root / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    failed.parent.mkdir(parents=True, exist_ok=True)
    write_summary(failed, source_only_mean=-22.0, delta=-0.5)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--summary-root",
            str(family_root),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 2
    assert '"promotable_count": 0' in proc.stdout
