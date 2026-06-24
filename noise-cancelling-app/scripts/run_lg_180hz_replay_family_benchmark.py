#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lg_180hz_replay_family import select_promotable_report  # noqa: E402

BENCHMARK_SCRIPT = ROOT / "scripts" / "run_lg_default_hold_margin_benchmark.py"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Select a replay family and run the LG 180 Hz replay durability benchmark"
    )
    p.add_argument("--replay-root", action="append", type=Path, help="Directory containing replay_report.json")
    p.add_argument("--replay-report", action="append", type=Path, help="Replay report.json path")
    p.add_argument("--source-output-device", required=True)
    p.add_argument("--anti-output-device", required=True)
    p.add_argument("--output-dir", default="runs/lg_180hz_replay_family_benchmark")
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--server-url", default="http://127.0.0.1:8765")
    p.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    p.add_argument("--mac-output", default="MacBook Pro Speakers")
    p.add_argument("--mac-output-volume", type=int, default=70)
    p.add_argument("--candidate-final-hold-relock-rounds", type=int, default=1)
    p.add_argument("--candidate-final-hold-lock-amplitude-step", type=float, default=0.0025)
    p.add_argument("--candidate-final-hold-lock-phase-step-deg", type=float, default=2.0)
    p.add_argument("--candidate-final-hold-predictive-horizon-sec", type=float, default=0.2)
    p.add_argument("--candidate-final-hold-predictive-amplitude-step", type=float, default=0.004)
    p.add_argument("--candidate-final-hold-anti-floor", type=float, default=0.018)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def run_command(cmd: list[str], *, label: str) -> None:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)


def collect_replay_reports(args: argparse.Namespace) -> list[Path]:
    paths = list(args.replay_report or [])
    for root in args.replay_root or []:
        root_report = root / "replay_report.json"
        if root_report.exists():
            paths.append(root_report)
        else:
            paths.extend(sorted(root.rglob("replay_report.json")))
    seen: set[Path] = set()
    ordered: list[Path] = []
    for path in paths:
        if path not in seen:
            seen.add(path)
            ordered.append(path)
    return ordered


def main() -> int:
    args = parse_args()
    reports = collect_replay_reports(args)
    selected = select_promotable_report(reports)
    if selected is None:
        payload = {"report_count": len(reports), "selected": None, "reports": [str(path) for path in reports]}
        print(json.dumps(payload, indent=2))
        return 2

    benchmark_cmd = [
        sys.executable,
        str(BENCHMARK_SCRIPT),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--mac-output",
        args.mac_output,
        "--mac-output-volume",
        str(args.mac_output_volume),
        "--repeats",
        str(args.repeats),
        "--candidate-final-hold-relock-rounds",
        str(args.candidate_final_hold_relock_rounds),
        "--candidate-final-hold-lock-amplitude-step",
        str(args.candidate_final_hold_lock_amplitude_step),
        "--candidate-final-hold-lock-phase-step-deg",
        str(args.candidate_final_hold_lock_phase_step_deg),
        "--candidate-final-hold-predictive-track",
        "--candidate-final-hold-predictive-horizon-sec",
        str(args.candidate_final_hold_predictive_horizon_sec),
        "--candidate-final-hold-predictive-amplitude-step",
        str(args.candidate_final_hold_predictive_amplitude_step),
        "--candidate-final-hold-predictive-min-confidence-db",
        str(float(selected["selected"]["settings"].get("min_confidence_db", 0.25))),
        "--candidate-final-hold-predictive-min-stability-score",
        str(float(selected["selected"]["settings"].get("min_stability_score", 0.0))),
        "--candidate-final-hold-predictive-complex-gain",
        str(float(selected["selected"]["settings"].get("complex_gain", 0.75))),
        "--candidate-final-hold-anti-floor",
        str(args.candidate_final_hold_anti_floor),
        "--output-dir",
        str(args.output_dir),
    ]
    if getattr(args, "dry_run", False):
        payload = {
            "report_count": len(reports),
            "selected": selected,
            "benchmark_command": benchmark_cmd,
            "dry_run": True,
        }
        print(json.dumps(payload, indent=2))
        return 0

    run_command(benchmark_cmd, label="lg-180hz-replay-family-benchmark")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
