from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_audit_mac_tone_repeatability_passes_on_stable_gain(tmp_path: Path) -> None:
    summary = {
        "runs": [
            {"estimated_reduction_db": 6.5},
            {"estimated_reduction_db": 7.0},
            {"estimated_reduction_db": 6.2},
        ]
    }
    summary_path = tmp_path / "summary.json"
    summary_path.write_text(json.dumps(summary), encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            "scripts/audit_mac_tone_repeatability.py",
            str(summary_path),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert '"verdict": "pass"' in proc.stdout


def test_audit_mac_tone_repeatability_fails_on_low_gain(tmp_path: Path) -> None:
    summary = {
        "runs": [
            {"estimated_reduction_db": 6.5},
            {"estimated_reduction_db": 5.0},
            {"estimated_reduction_db": 6.2},
        ]
    }
    summary_path = tmp_path / "summary.json"
    summary_path.write_text(json.dumps(summary), encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            "scripts/audit_mac_tone_repeatability.py",
            str(summary_path),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 2
    assert '"verdict": "fail"' in proc.stdout
