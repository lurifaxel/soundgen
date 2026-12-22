#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Audit a Mac tone repeatability summary.json")
    p.add_argument("summary_json", type=Path)
    p.add_argument("--target-reduction-db", type=float, default=6.0)
    p.add_argument("--max-std-db", type=float, default=2.0)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    with open(args.summary_json, "r", encoding="utf-8") as f:
        summary = json.load(f)

    reductions = [float(run["estimated_reduction_db"]) for run in summary.get("runs", [])]
    if not reductions:
        print(json.dumps({"verdict": "no_runs", "passes": False}, indent=2))
        return 1

    target = float(args.target_reduction_db)
    max_std = float(args.max_std_db)
    mean = sum(reductions) / len(reductions)
    variance = sum((value - mean) ** 2 for value in reductions) / len(reductions)
    std = variance ** 0.5
    passes = all(value >= target for value in reductions) and std <= max_std
    verdict = "pass" if passes else "fail"
    payload = {
        "verdict": verdict,
        "passes": passes,
        "target_reduction_db": target,
        "max_std_db": max_std,
        "mean_reduction_db": mean,
        "std_reduction_db": std,
        "min_reduction_db": min(reductions),
        "max_reduction_db": max(reductions),
        "attempt_count": len(reductions),
    }
    print(json.dumps(payload, indent=2))
    return 0 if passes else 2


if __name__ == "__main__":
    raise SystemExit(main())
