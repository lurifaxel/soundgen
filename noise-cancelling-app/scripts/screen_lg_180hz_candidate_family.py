#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lg_180hz_gate import screen_artifacts, select_promotable, summarize_artifact  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Screen a saved LG 180 Hz candidate family using the calibrated gate"
    )
    p.add_argument(
        "--summary-root",
        action="append",
        type=Path,
        help="Directory to search recursively for summary.json files",
    )
    p.add_argument("summary_json", nargs="*", type=Path)
    return p.parse_args()


def collect_summary_paths(args: argparse.Namespace) -> list[Path]:
    paths = list(args.summary_json)
    for root in args.summary_root or []:
        root_summary = root / "summary.json"
        if root_summary.exists():
            paths.append(root_summary)
        else:
            paths.extend(sorted(root.rglob("summary.json")))
    seen: set[Path] = set()
    ordered: list[Path] = []
    for path in paths:
        summary = summarize_artifact(path)
        if summary["candidate_final_hold_reduction_mean_db"] is None:
            continue
        if path not in seen:
            seen.add(path)
            ordered.append(path)
    return ordered


def main() -> int:
    args = parse_args()
    summary_paths = collect_summary_paths(args)
    selected = select_promotable(summary_paths)
    payload = screen_artifacts(summary_paths)
    payload["selected"] = selected
    payload["summary_roots"] = [str(root) for root in args.summary_root or []]
    print(json.dumps(payload, indent=2))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
