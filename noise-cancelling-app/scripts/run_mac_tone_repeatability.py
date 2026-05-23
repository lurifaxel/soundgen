#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run the Mac tone eval repeatedly and summarize the results")
    p.add_argument("--input-device", type=int, required=True)
    p.add_argument("--output-device", type=int, required=True)
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--freq", type=float, default=120.0)
    p.add_argument("--duration", type=float, default=5.0)
    p.add_argument("--sample-rate", type=int, default=44100)
    p.add_argument("--output-dir", default="runs/mac_tone_repeatability")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--calibrate-tone-phase", action="store_true", default=True)
    p.add_argument("--tone-repeat-final-runs", type=int, default=1)
    p.add_argument("--tone-hillclimb", action="store_true", default=True)
    p.add_argument("--tone-hillclimb-phase-step-deg", type=float, default=20.0)
    p.add_argument("--tone-hillclimb-probe-sec", type=float, default=0.35)
    p.add_argument("--tone-hillclimb-max-iterations", type=int, default=3)
    p.add_argument("--tone-hillclimb-min-phase-step-deg", type=float, default=5.0)
    p.add_argument("--tone-hillclimb-amp-step-frac", type=float, default=0.1)
    p.add_argument("--tone-hillclimb-window-sec", type=float, default=0.5)
    p.add_argument("--tone-hillclimb-window-count", type=int, default=3)
    return p.parse_args()


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [p for p in base_dir.iterdir() if p.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def build_command(args: argparse.Namespace, attempt_dir: Path) -> list[str]:
    script = Path(__file__).resolve().parents[1] / "src" / "noise_canceller.py"
    cmd = [
        sys.executable,
        str(script),
        "--input-device",
        str(args.input_device),
        "--output-device",
        str(args.output_device),
        "--freq",
        str(args.freq),
        "--duration",
        str(args.duration),
        "--sample-rate",
        str(args.sample_rate),
        "--output-dir",
        str(attempt_dir),
        "--tone-repeat-final-runs",
        str(args.tone_repeat_final_runs),
    ]
    if args.calibrate_tone_phase:
        cmd.append("--calibrate-tone-phase")
    if args.tone_hillclimb:
        cmd.append("--tone-hillclimb")
        cmd.extend(
            [
                "--tone-hillclimb-phase-step-deg",
                str(args.tone_hillclimb_phase_step_deg),
                "--tone-hillclimb-probe-sec",
                str(args.tone_hillclimb_probe_sec),
                "--tone-hillclimb-max-iterations",
                str(args.tone_hillclimb_max_iterations),
                "--tone-hillclimb-min-phase-step-deg",
                str(args.tone_hillclimb_min_phase_step_deg),
                "--tone-hillclimb-amp-step-frac",
                str(args.tone_hillclimb_amp_step_frac),
                "--tone-hillclimb-window-sec",
                str(args.tone_hillclimb_window_sec),
                "--tone-hillclimb-window-count",
                str(args.tone_hillclimb_window_count),
            ]
        )
    return cmd


def main() -> int:
    args = parse_args()
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)

    summary = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runs": [],
    }

    for attempt_idx in range(1, max(1, int(args.runs)) + 1):
        attempt_dir = output_root / f"attempt_{attempt_idx:02d}"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        cmd = build_command(args, attempt_dir)
        print(f"[attempt {attempt_idx:02d}] {' '.join(cmd)}")
        if args.dry_run:
            summary["runs"].append(
                {
                    "attempt": attempt_idx,
                    "command": cmd,
                    "dry_run": True,
                }
            )
            continue

        subprocess.run(cmd, check=True)
        run_dir = latest_run_dir(attempt_dir)
        report_path = run_dir / "report.json"
        if not report_path.exists():
            raise FileNotFoundError(f"missing report.json in {run_dir}")
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)
        summary["runs"].append(
            {
                "attempt": attempt_idx,
                "run_dir": str(run_dir),
                "summary_svg": report.get("summary_svg"),
                "estimated_reduction_db": float(report["report"]["estimated_reduction_db"]),
                "report": report,
            }
        )

    if not args.dry_run:
        reductions = [run["estimated_reduction_db"] for run in summary["runs"]]
        summary["reduction_db"] = {
            "mean": float(sum(reductions) / len(reductions)) if reductions else None,
            "min": float(min(reductions)) if reductions else None,
            "max": float(max(reductions)) if reductions else None,
        }
        summary["passes_target"] = bool(reductions and all(value >= 6.0 for value in reductions))

    summary_path = output_root / "summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
    print(f"saved summary in {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
