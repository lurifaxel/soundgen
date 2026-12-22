from __future__ import annotations

import json
from pathlib import Path
from typing import Any


MIN_SOURCE_ONLY_REDUCTION_DB = 0.0
MIN_CANONICAL_DELTA_DB = 0.0


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def effective_summary(payload: dict[str, Any]) -> dict[str, Any]:
    nested = payload.get("summary")
    if isinstance(nested, dict) and "candidate_final_hold_reduction_mean_db" not in payload:
        return nested
    return payload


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
    summary = effective_summary(read_json(path))
    source_only_mean = stat_mean(summary, "baseline_minus_candidate_final_hold_reduction_db")
    candidate_mean = stat_mean(summary, "candidate_final_hold_reduction_mean_db")
    canonical_mean = stat_mean(summary, "canonical_final_hold_reduction_mean_db")
    delta_mean = stat_mean(summary, "candidate_minus_canonical_final_hold_reduction_mean_db")
    passes_benchmark = summary.get("passes_benchmark")

    reject_reasons: list[str] = []
    if source_only_mean is None:
        reject_reasons.append("missing source-only reduction")
    elif source_only_mean < MIN_SOURCE_ONLY_REDUCTION_DB:
        reject_reasons.append(
            f"source-only final-hold reduction below {MIN_SOURCE_ONLY_REDUCTION_DB:.1f} dB"
        )
    if candidate_mean is None or canonical_mean is None:
        reject_reasons.append("missing final-hold mean")
    elif delta_mean is None:
        reject_reasons.append("missing canonical delta")
    elif delta_mean < MIN_CANONICAL_DELTA_DB:
        reject_reasons.append("candidate worse than canonical")
    if passes_benchmark is False:
        reject_reasons.append("offline benchmark failed")

    return {
        "label": artifact_label(path),
        "summary_json": str(path),
        "baseline_minus_candidate_final_hold_reduction_db": source_only_mean,
        "candidate_final_hold_reduction_mean_db": candidate_mean,
        "canonical_final_hold_reduction_mean_db": canonical_mean,
        "candidate_minus_canonical_final_hold_reduction_mean_db": delta_mean,
        "gate_min_source_only_reduction_db": MIN_SOURCE_ONLY_REDUCTION_DB,
        "gate_min_candidate_minus_canonical_delta_db": MIN_CANONICAL_DELTA_DB,
        "passes_benchmark": passes_benchmark,
        "reject_reasons": reject_reasons,
    }


def screen_artifacts(paths: list[Path]) -> dict[str, Any]:
    artifacts = [summarize_artifact(path) for path in paths]
    promotable = [artifact for artifact in artifacts if not artifact["reject_reasons"]]
    return {
        "verdict": "pass" if not promotable else "fail",
        "passes": not promotable,
        "gate_min_source_only_reduction_db": MIN_SOURCE_ONLY_REDUCTION_DB,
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


def select_promotable(paths: list[Path]) -> dict[str, Any] | None:
    artifacts = [summarize_artifact(path) for path in paths]
    promotable = [artifact for artifact in artifacts if not artifact["reject_reasons"]]
    if len(promotable) != 1:
        return None
    return promotable[0]
