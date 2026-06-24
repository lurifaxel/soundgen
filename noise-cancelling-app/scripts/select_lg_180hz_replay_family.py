#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Select the strongest LG 180 Hz replay family from saved replay reports"
    )
    p.add_argument("replay_report", nargs="+", type=Path)
    return p.parse_args()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def selected_family_cell(replay_report: dict[str, Any]) -> dict[str, Any] | None:
    cell = replay_report.get("selected_durability_matrix_cell")
    if not isinstance(cell, dict):
        cell = replay_report.get("selected_matrix_cell")
    if not isinstance(cell, dict):
        return None
    settings = cell.get("settings")
    if not isinstance(settings, dict):
        return None
    durability_score = cell.get("durability_score")
    if not isinstance(durability_score, (int, float)):
        durability_score = None
    return {
        "settings": settings,
        "durability_score": float(durability_score) if durability_score is not None else None,
        "windowed_failure_mode": cell.get("windowed_failure_mode"),
        "raw_capture_failure_mode": cell.get("raw_capture_failure_mode"),
        "tracker_summary": cell.get("tracker_summary"),
        "best_control_law_variant": cell.get("best_control_law_variant"),
    }


def summarize_report(path: Path) -> dict[str, Any]:
    replay_report = read_json(path)
    selected = selected_family_cell(replay_report)
    return {
        "replay_report": str(path),
        "run_dir": replay_report.get("run_dir"),
        "selected": selected,
        "selected_durability_score": selected.get("durability_score") if isinstance(selected, dict) else None,
    }


def main() -> int:
    args = parse_args()
    reports = [summarize_report(path) for path in args.replay_report]
    scored = [report for report in reports if isinstance(report.get("selected_durability_score"), (int, float))]
    scored.sort(key=lambda report: float(report["selected_durability_score"]), reverse=True)
    selected = scored[0] if scored else None
    payload = {
        "report_count": len(reports),
        "scored_report_count": len(scored),
        "selected": selected,
        "reports": reports,
    }
    print(json.dumps(payload, indent=2))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
