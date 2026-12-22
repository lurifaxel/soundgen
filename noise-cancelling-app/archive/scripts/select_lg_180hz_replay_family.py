#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lg_180hz_replay_family import summarize_report  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Select the strongest LG 180 Hz replay family from saved replay reports"
    )
    p.add_argument("replay_report", nargs="+", type=Path)
    return p.parse_args()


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
