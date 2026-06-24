#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


MIN_CANONICAL_DELTA_DB = 0.5


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Audit saved LG 180 Hz promotion summaries with the hardware-calibrated gate"
    )
    p.add_argument("summary_json", nargs="+", type=Path)
    return p.parse_args()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def stat_mean(payload: dict[str, Any], key: str) -> float | None:
    value = payload.get(key)
    if isinstance(value, dict):
        mean = value.get("mean")
        if isinstance(mean, (int, float)) and not isinstance(mean, bool):
            return float(mean)
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def artifact_label(path: Path) -> str:
    try:
        return path.parents[1].name
    except IndexError:
        return path.stem


def summarize_artifact(path: Path) -> dict[str, Any]:
    summary = read_json(path)
    candidate_mean = stat_mean(summary, "candidate_final_hold_reduction_mean_db")
    canonical_mean = stat_mean(summary, "canonical_final_hold_reduction_mean_db")
    delta_mean = stat_mean(summary, "candidate_minus_canonical_final_hold_reduction_mean_db")
    passes_benchmark = summary.get("passes_benchmark")

    reject_reasons: list[str] = []
    if candidate_mean is None or canonical_mean is None:
        reject_reasons.append("missing final-hold mean")
    elif delta_mean is None:
        reject_reasons.append("missing canonical delta")
    elif delta_mean < MIN_CANONICAL_DELTA_DB:
        reject_reasons.append(
            f"candidate-minus-canonical delta below {MIN_CANONICAL_DELTA_DB:.1f} dB"
        )
    if passes_benchmark is False:
        reject_reasons.append("offline benchmark failed")

    return {
        "label": artifact_label(path),
        "summary_json": str(path),
        "candidate_final_hold_reduction_mean_db": candidate_mean,
        "canonical_final_hold_reduction_mean_db": canonical_mean,
        "candidate_minus_canonical_final_hold_reduction_mean_db": delta_mean,
        "gate_min_candidate_minus_canonical_delta_db": MIN_CANONICAL_DELTA_DB,
        "passes_benchmark": passes_benchmark,
        "reject_reasons": reject_reasons,
    }


def main() -> int:
    args = parse_args()
    artifacts = [summarize_artifact(path) for path in args.summary_json]
    promotable = [artifact for artifact in artifacts if not artifact["reject_reasons"]]
    payload = {
        "verdict": "pass" if not promotable else "fail",
        "passes": not promotable,
        "gate_min_candidate_minus_canonical_delta_db": MIN_CANONICAL_DELTA_DB,
        "artifact_count": len(artifacts),
        "promotable_count": len(promotable),
        "artifacts": artifacts,
        "reject_reasons": [
            {"label": artifact["label"], "reject_reasons": artifact["reject_reasons"]}
            for artifact in artifacts
            if artifact["reject_reasons"]
        ],
    }
    print(json.dumps(payload, indent=2))
    return 0 if not promotable else 2


if __name__ == "__main__":
    raise SystemExit(main())
