from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_lg_180hz_hardware_calibrated_gate.py"


def write_summary(path: Path, *, candidate_mean: float, canonical_mean: float, positive_count: int) -> None:
    summary = {
        "candidate_final_hold_reduction_mean_db": {"mean": candidate_mean},
        "canonical_final_hold_reduction_mean_db": {"mean": canonical_mean},
        "candidate_minus_canonical_final_hold_reduction_mean_db": {"mean": candidate_mean - canonical_mean},
        "baseline_minus_candidate_final_hold_reduction_db": {"mean": 1.0 if candidate_mean > 0 else -1.0},
        "positive_candidate_final_hold_count": positive_count,
        "positive_candidate_baseline_reduction_count": 0 if candidate_mean <= 0 else 1,
        "passes_benchmark": candidate_mean > canonical_mean,
    }
    path.write_text(json.dumps(summary), encoding="utf-8")


def test_audit_lg_180hz_hardware_calibrated_gate_rejects_known_failures(tmp_path: Path) -> None:
    artifact_a = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    artifact_b = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_96" / "summary.json"
    artifact_c = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_112" / "summary.json"
    artifact_a.parent.mkdir(parents=True, exist_ok=True)
    artifact_b.parent.mkdir(parents=True, exist_ok=True)
    artifact_c.parent.mkdir(parents=True, exist_ok=True)
    write_summary(artifact_a, candidate_mean=-13.8, canonical_mean=-13.3, positive_count=0)
    write_summary(artifact_b, candidate_mean=-13.9, canonical_mean=-12.9, positive_count=0)
    write_summary(artifact_c, candidate_mean=-13.2, canonical_mean=-12.8, positive_count=0)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(artifact_a),
            str(artifact_b),
            str(artifact_c),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"passes": true' in proc.stdout
    assert '"gate_min_candidate_minus_canonical_delta_db": 0.5' in proc.stdout
    assert '"reject_reasons": [' in proc.stdout


def test_audit_lg_180hz_hardware_calibrated_gate_fails_on_near_pass_artifact(tmp_path: Path) -> None:
    artifact_a = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_128" / "summary.json"
    artifact_b = tmp_path / "runs" / "lg_180hz_profile_promotion_benchmark_96" / "summary.json"
    artifact_a.parent.mkdir(parents=True, exist_ok=True)
    artifact_b.parent.mkdir(parents=True, exist_ok=True)
    write_summary(artifact_a, candidate_mean=-13.8, canonical_mean=-13.3, positive_count=0)
    write_summary(artifact_b, candidate_mean=0.484, canonical_mean=0.0, positive_count=1)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(artifact_a),
            str(artifact_b),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"passes": true' in proc.stdout
    assert '"promotable_count": 0' in proc.stdout


def test_audit_lg_180hz_hardware_calibrated_gate_accepts_true_pass(tmp_path: Path) -> None:
    artifact = tmp_path / "runs" / "lg_180hz_promoted_winner_hardware_smoke" / "summary.json"
    artifact.parent.mkdir(parents=True, exist_ok=True)
    write_summary(artifact, candidate_mean=1.017, canonical_mean=0.4, positive_count=1)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(artifact),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 2
    assert '"passes": false' in proc.stdout
    assert '"promotable_count": 1' in proc.stdout
