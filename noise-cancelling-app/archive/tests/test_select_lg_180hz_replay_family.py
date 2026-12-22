from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "select_lg_180hz_replay_family.py"


def write_replay_report(path: Path, *, score: float, raw_window_sec: float) -> None:
    payload = {
        "run_dir": str(path.parent),
        "selected_durability_matrix_cell": {
            "settings": {
                "raw_window_sec": raw_window_sec,
                "min_confidence_db": 3.0,
                "min_stability_score": 0.25,
                "complex_gain": 0.5625,
            },
            "durability_score": score,
            "windowed_failure_mode": None,
            "raw_capture_failure_mode": None,
            "tracker_summary": {"freeze_reason": None},
            "best_control_law_variant": {"improvement_db": score},
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_selects_highest_scored_replay_report(tmp_path: Path) -> None:
    family_a = tmp_path / "family_a" / "replay_report.json"
    family_b = tmp_path / "family_b" / "replay_report.json"
    family_a.parent.mkdir(parents=True, exist_ok=True)
    family_b.parent.mkdir(parents=True, exist_ok=True)
    write_replay_report(family_a, score=17.0, raw_window_sec=0.1)
    write_replay_report(family_b, score=18.0, raw_window_sec=0.2)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(family_a),
            str(family_b),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"scored_report_count": 2' in proc.stdout
    assert '"raw_window_sec": 0.2' in proc.stdout


def test_rejects_reports_missing_selected_cell(tmp_path: Path) -> None:
    report = tmp_path / "family" / "replay_report.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({"run_dir": str(report.parent)}), encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(report),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 2
    assert '"scored_report_count": 0' in proc.stdout
