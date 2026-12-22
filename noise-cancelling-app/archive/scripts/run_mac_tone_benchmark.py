#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run the Mac tone benchmark across baseline, hill-climb, and path-aware trials")
    p.add_argument("--input-device", type=int, required=True)
    p.add_argument("--output-device", type=int, required=True)
    p.add_argument("--freq", type=float, default=120.0)
    p.add_argument("--duration", type=float, default=8.0)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--output-dir", default="runs/mac_tone_benchmark")
    p.add_argument("--probe-type", default="chirp", choices=("noise", "chirp"))
    p.add_argument("--probe-duration", type=float, default=1.5)
    p.add_argument("--probe-amplitude", type=float, default=0.08)
    p.add_argument("--calibrate-tone-phase", action="store_true", default=True)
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


def build_base_command(args: argparse.Namespace, output_dir: Path) -> list[str]:
    script = Path(__file__).resolve().parents[1] / "src" / "noise_canceller.py"
    return [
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
        str(output_dir),
    ]


def run_noise_canceller(cmd: list[str]) -> tuple[Path, dict]:
    subprocess.run(cmd, check=True)
    output_dir = Path(cmd[cmd.index("--output-dir") + 1])
    run_dir = latest_run_dir(output_dir)
    report_path = run_dir / "report.json"
    if not report_path.exists():
        raise FileNotFoundError(f"missing report.json in {run_dir}")
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)
    return run_dir, report


def summarize_trial(report: dict, run_dir: Path) -> dict:
    trial_report = report["report"]
    before = trial_report["before"]
    after = trial_report["after"]
    reduction = float(trial_report["estimated_reduction_db"])
    return {
        "run_dir": str(run_dir),
        "summary_svg": report.get("summary_svg"),
        "report_json": "report.json",
        "before_tone_mag_db": float(before["tone_mag_db"]),
        "after_tone_mag_db": float(after["tone_mag_db"]),
        "estimated_reduction_db": reduction,
        "wideband_rms_before_db": float(before["wideband_rms_db"]),
        "wideband_rms_after_db": float(after["wideband_rms_db"]),
        "amplified": bool(reduction < 0.0 or float(after["tone_mag_db"]) > float(before["tone_mag_db"])),
        "tone_path_aware": trial_report.get("tone_path_aware"),
    }


def summarize_round(round_idx: int, probe_run: dict, trials: dict[str, dict]) -> dict:
    hill = trials["hillclimb"]
    path = trials["path_aware"]
    no_cancel = trials["no_cancel"]
    return {
        "round": round_idx,
        "probe": probe_run,
        "trials": trials,
        "comparison": {
            "hillclimb_vs_no_cancel_db": float(hill["estimated_reduction_db"] - no_cancel["estimated_reduction_db"]),
            "path_aware_vs_hillclimb_db": float(path["estimated_reduction_db"] - hill["estimated_reduction_db"]),
            "path_aware_beats_hillclimb": bool(path["estimated_reduction_db"] > hill["estimated_reduction_db"]),
            "path_aware_safe": bool(not path["amplified"]),
        },
    }


def summarize_benchmark(rounds: list[dict]) -> dict:
    def stats(values: list[float]) -> dict:
        if not values:
            return {}
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return {
            "mean": float(mean),
            "median": float(sorted(values)[len(values) // 2] if len(values) % 2 else (sorted(values)[len(values) // 2 - 1] + sorted(values)[len(values) // 2]) / 2.0),
            "min": float(min(values)),
            "max": float(max(values)),
            "std": float(variance ** 0.5),
        }

    reductions = {
        "no_cancel": [float(round_info["trials"]["no_cancel"]["estimated_reduction_db"]) for round_info in rounds],
        "hillclimb": [float(round_info["trials"]["hillclimb"]["estimated_reduction_db"]) for round_info in rounds],
        "path_aware": [float(round_info["trials"]["path_aware"]["estimated_reduction_db"]) for round_info in rounds],
    }
    deltas = [p - h for p, h in zip(reductions["path_aware"], reductions["hillclimb"])]
    path_safe = all(not round_info["trials"]["path_aware"]["amplified"] for round_info in rounds)
    path_beats = bool(rounds) and all(round_info["comparison"]["path_aware_beats_hillclimb"] for round_info in rounds)
    return {
        "round_count": len(rounds),
        "trial_stats": {name: stats(values) for name, values in reductions.items()},
        "path_aware_vs_hillclimb_db": stats(deltas),
        "path_aware_safe": path_safe,
        "path_aware_beats_hillclimb": path_beats,
        "passes_target": bool(path_beats and path_safe and all(value >= 6.0 for value in reductions["path_aware"])),
        "rounds": rounds,
    }


def main() -> int:
    args = parse_args()
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    rounds: list[dict] = []

    for round_idx in range(1, max(1, int(args.repeats)) + 1):
        round_dir = output_root / f"round_{round_idx:02d}"
        round_dir.mkdir(parents=True, exist_ok=True)

        probe_dir = round_dir / "probe"
        probe_dir.mkdir(parents=True, exist_ok=True)
        probe_cmd = build_base_command(args, probe_dir) + [
            "--mode",
            "secondary_path_probe",
            "--secondary-path-probe-type",
            args.probe_type,
            "--secondary-path-probe-duration",
            str(args.probe_duration),
            "--secondary-path-probe-amplitude",
            str(args.probe_amplitude),
        ]
        probe_run_dir, probe_report = run_noise_canceller(probe_cmd)

        no_cancel_dir = round_dir / "no_cancel"
        no_cancel_dir.mkdir(parents=True, exist_ok=True)
        no_cancel_cmd = build_base_command(args, no_cancel_dir) + [
            "--anti-amp",
            "0",
            "--disable-lms",
        ]
        no_cancel_run_dir, no_cancel_report = run_noise_canceller(no_cancel_cmd)

        hill_dir = round_dir / "hillclimb"
        hill_dir.mkdir(parents=True, exist_ok=True)
        hill_cmd = build_base_command(args, hill_dir) + [
            "--calibrate-tone-phase",
            "--tone-hillclimb",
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
        hill_run_dir, hill_report = run_noise_canceller(hill_cmd)

        path_dir = round_dir / "path_aware"
        path_dir.mkdir(parents=True, exist_ok=True)
        path_cmd = build_base_command(args, path_dir) + [
            "--disable-lms",
            "--tone-path-aware",
            "--tone-secondary-path-ir",
            str(probe_run_dir / "secondary_path_ir.npy"),
        ]
        path_run_dir, path_report = run_noise_canceller(path_cmd)

        rounds.append(
            summarize_round(
                round_idx,
                {
                    "run_dir": str(probe_run_dir),
                    "summary_svg": probe_report.get("summary_svg"),
                    "report_json": "report.json",
                    "secondary_path": probe_report.get("secondary_path", {}),
                },
                {
                    "no_cancel": summarize_trial(no_cancel_report, no_cancel_run_dir),
                    "hillclimb": summarize_trial(hill_report, hill_run_dir),
                    "path_aware": summarize_trial(path_report, path_run_dir),
                },
            )
        )

    summary = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "output_dir": str(output_root),
        "rounds": rounds,
    }
    summary.update(summarize_benchmark(rounds))

    summary_path = output_root / "summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
    print(f"saved summary in {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
