#!/usr/bin/env python3
"""Estimate the 180 Hz secondary path from saved probe and control artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_secondary_path import collect_secondary_path_estimator_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-report", required=True, help="Path to secondary_path_report.json from the Mac probe.")
    parser.add_argument("--source-report", required=True, help="Path to a phone run report with a source-only control raw capture.")
    parser.add_argument("--frequency-hz", type=float, default=180.0, help="Target tone frequency.")
    parser.add_argument("--window-sec", type=float, default=0.2, help="Centered raw-audio window used for the source control score.")
    parser.add_argument("--output-dir", default=None, help="Where to write the calibration report. Defaults to <source-report>/secondary_path_calibration.")
    return parser.parse_args()


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return payload


def main() -> int:
    args = parse_args()
    source_report_path = Path(args.source_report)
    probe_report_path = Path(args.probe_report)
    source_report = _load_json(source_report_path)
    final_score = source_report.get("final_score")
    if not isinstance(final_score, dict):
        raise ValueError(f"source report missing final_score: {source_report_path}")
    local_control_score = final_score.get("local_control_score")
    if not isinstance(local_control_score, dict):
        raise ValueError(f"source report missing local_control_score: {source_report_path}")
    control_raw_capture = local_control_score.get("raw_capture")
    if not isinstance(control_raw_capture, dict):
        raise ValueError(f"source report missing local_control_score.raw_capture: {source_report_path}")
    control_artifacts = control_raw_capture.get("artifacts")
    if not isinstance(control_artifacts, dict):
        raise ValueError(f"source report missing local_control_score.raw_capture.artifacts: {source_report_path}")
    control_wav_path = control_artifacts.get("wav_path")
    if not isinstance(control_wav_path, str) or not control_wav_path.strip():
        raise ValueError(f"source report missing control raw wav path: {source_report_path}")

    output_dir = Path(args.output_dir) if args.output_dir else source_report_path.parent / "secondary_path_calibration"
    output_dir.mkdir(parents=True, exist_ok=True)
    calibration_report = collect_secondary_path_estimator_report(
        probe_report_path,
        control_wav_path,
        frequency_hz=float(args.frequency_hz),
        window_sec=float(args.window_sec),
    )
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(calibration_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(calibration_report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
