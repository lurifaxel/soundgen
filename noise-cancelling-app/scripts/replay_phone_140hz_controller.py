#!/usr/bin/env python3
"""Replay the 140 Hz predictive controller offline from saved telemetry."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import Candidate, ContinuousPredictiveTracker, candidate_key


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, help="Existing run directory containing report.json and phone_mic_samples.jsonl.")
    parser.add_argument("--phase", default="final_hold_predictive", help="Sample phase to replay.")
    parser.add_argument("--output-dir", default=None, help="Where to write replay artifacts. Defaults to <run-dir>/replay.")
    parser.add_argument("--min-confidence-db", type=float, default=5.0)
    parser.add_argument("--min-stability-score", type=float, default=0.5)
    parser.add_argument("--summary-file", default=None)
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_samples(path: Path) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            sample = json.loads(line)
            if isinstance(sample, dict):
                samples.append(sample)
    return samples


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    output_dir = Path(args.output_dir) if args.output_dir else run_dir / "replay"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = run_dir / "report.json"
    samples_path = run_dir / "phone_mic_samples.jsonl"
    if not report_path.exists():
        raise FileNotFoundError(f"missing run report: {report_path}")
    if not samples_path.exists():
        raise FileNotFoundError(f"missing sample log: {samples_path}")

    run_report = load_json(report_path)
    samples = load_samples(samples_path)
    phase_samples = [sample for sample in samples if str(sample.get("phase")) == args.phase]
    if not phase_samples:
        raise SystemExit(f"no samples found for phase {args.phase!r} in {samples_path}")

    first_candidate_payload = phase_samples[0].get("candidate")
    if not isinstance(first_candidate_payload, dict):
        raise SystemExit("first replay sample is missing candidate state")
    initial_candidate = Candidate(
        frequency_hz=float(first_candidate_payload.get("frequency_hz", run_report.get("config", {}).get("source_fixture_frequency_hz", 140.0))),
        amplitude=float(first_candidate_payload.get("amplitude", 0.0)),
        phase_deg=float(first_candidate_payload.get("phase_deg", 0.0)),
    )

    config = run_report.get("config") if isinstance(run_report.get("config"), dict) else {}
    tracker = ContinuousPredictiveTracker(
        initial_candidate=initial_candidate,
        horizon_sec=float(config.get("final_hold_predictive_horizon_sec", 0.15)),
        amplitude_step=float(config.get("final_hold_predictive_amplitude_step", 0.0025)),
        min_amplitude=float(config.get("min_search_amplitude", 0.0)),
        max_amplitude=float(config.get("max_search_amplitude", 0.18)),
        source_frequency_hz=float(config.get("source_fixture_frequency_hz", initial_candidate.frequency_hz)),
        min_confidence_db=float(args.min_confidence_db),
        min_stability_score=float(args.min_stability_score),
    )

    replay_events: list[dict[str, Any]] = []
    for sample in phase_samples:
        elapsed_sec = float(sample.get("elapsed_sec", 0.0))
        before_key = candidate_key(tracker.current_candidate)
        updated_candidate = tracker.update(sample, elapsed_sec, tracker.current_candidate)
        after_key = candidate_key(tracker.current_candidate)
        recorded_update = sample.get("updated_candidate") if isinstance(sample.get("updated_candidate"), dict) else None
        replay_events.append(
            {
                "elapsed_sec": elapsed_sec,
                "before_candidate": {
                    "frequency_hz": before_key[0],
                    "amplitude": before_key[1],
                    "phase_deg": before_key[2],
                },
                "after_candidate": tracker.current_candidate.__dict__,
                "returned_candidate": updated_candidate.__dict__ if updated_candidate is not None else None,
                "recorded_update_candidate": recorded_update,
                "match": (
                    candidate_key(Candidate(**recorded_update)) == after_key
                    if isinstance(recorded_update, dict)
                    else updated_candidate is None
                ),
            }
        )

    recorded_updates = [sample["updated_candidate"] for sample in phase_samples if isinstance(sample.get("updated_candidate"), dict)]
    replayed_updates = [event["after_candidate"] for event in replay_events if event["returned_candidate"] is not None]
    update_mismatch_count = sum(
        1
        for event in replay_events
        if event["recorded_update_candidate"] is not None and not event["match"]
    )

    replay_report = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "phase": args.phase,
        "sample_count": len(phase_samples),
        "initial_candidate": initial_candidate.__dict__,
        "recorded_update_count": len(recorded_updates),
        "replayed_update_count": len(replayed_updates),
        "update_mismatch_count": update_mismatch_count,
        "final_candidate": tracker.current_candidate.__dict__,
        "tracker_summary": tracker.summary(),
        "events": replay_events,
        "artifacts": {
            "run_report": str(report_path),
            "samples": str(samples_path),
            "replay_report": str(output_dir / "replay_report.json"),
        },
    }
    (output_dir / "replay_report.json").write_text(json.dumps(replay_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(replay_report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
