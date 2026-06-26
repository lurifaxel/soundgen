#!/usr/bin/env python3
"""Run the quiet 180 Hz predictive tracker as a single bounded experiment."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"
AUTHORITY_SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"
WRAPPER_SCRIPT = ROOT / "scripts" / "run_phone_experiment.py"
QUIET_SPOT_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"
DEFAULT_SEED_REPORT = ROOT / "runs" / "phone_secondary_path_calibration_test" / "report.json"
PREPARE_RUN_ROOT = ROOT / "runs" / "phone_testbed_setup"
AUTHORITY_RUN_ROOT = ROOT / "runs" / "phone_source_authority"
AUTHORITY_FRESH_RUN_ROOT = ROOT / "runs" / "phone_source_authority_fresh_180"
DEFAULT_SOURCE_AMPLITUDE = 0.04
DEFAULT_HEALTH_SOURCE_AMPLITUDE = 0.06


def run_command(cmd: list[str], *, label: str, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    if verbose:
        print(f"[{label}] {' '.join(cmd)}", flush=True)
        return subprocess.run(cmd, check=True, text=True)
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def numeric_or_none(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def report_matches_source_device(report: dict[str, Any], source_output_device: str | None) -> bool:
    if not source_output_device:
        return True
    config = report.get("config")
    if not isinstance(config, dict):
        return False
    source_device_fields = (
        config.get("source_output_device_spec"),
        config.get("source_output_device_name"),
    )
    source_device = source_output_device.casefold()
    for field in source_device_fields:
        if isinstance(field, str) and source_device in field.casefold():
            return True
    return False


def select_cached_source_visibility_amplitude(
    *,
    source_output_device: str | None,
    cache_roots: list[Path],
) -> tuple[float | None, Path | None, dict[str, Any] | None]:
    seen_reports: set[Path] = set()
    candidate_reports: list[Path] = []
    for base_dir in cache_roots:
        cached_report_path = load_report_pointer(base_dir, "latest_report.json")
        if cached_report_path is not None and cached_report_path not in seen_reports:
            candidate_reports.append(cached_report_path)
            seen_reports.add(cached_report_path)
        if not base_dir.exists():
            continue
        for report_path in base_dir.rglob("report.json"):
            if report_path in seen_reports:
                continue
            if "source_visibility" not in report_path.as_posix():
                continue
            try:
                report = load_json(report_path)
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(report, dict) or not report_matches_source_device(report, source_output_device):
                continue
            candidate_reports.append(report_path)
            seen_reports.add(report_path)

    if not candidate_reports:
        return None, None, None

    candidate_reports.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    report_path = candidate_reports[0]
    try:
        report = load_json(report_path)
    except (OSError, json.JSONDecodeError):
        return None, report_path, None
    if not isinstance(report, dict):
        return None, report_path, None

    visible_amplitudes = report.get("visible_amplitudes")
    chosen_amplitude = None
    if isinstance(visible_amplitudes, list) and visible_amplitudes:
        numeric_visible = [numeric_or_none(amplitude) for amplitude in visible_amplitudes]
        numeric_visible = [amplitude for amplitude in numeric_visible if amplitude is not None]
        if numeric_visible:
            chosen_amplitude = float(min(numeric_visible))
    if chosen_amplitude is None:
        results = report.get("results") if isinstance(report.get("results"), list) else []
        visible_results = []
        for result_entry in results:
            if not isinstance(result_entry, dict):
                continue
            if result_entry.get("visible") and isinstance(result_entry.get("candidate"), dict):
                amplitude = numeric_or_none(result_entry["candidate"].get("amplitude"))
                if amplitude is not None:
                    visible_results.append(float(amplitude))
        if visible_results:
            chosen_amplitude = float(min(visible_results))

    calibration = {
        "calibration_source_amplitudes": report.get("config", {}).get("source_amplitudes") if isinstance(report.get("config"), dict) else None,
        "calibration_run_dir": str(report_path.parent),
        "calibration_report": str(report_path),
        "calibration_command": None,
        "selected_source_amplitude": chosen_amplitude,
        "seed_source": "cached_source_visibility",
    }
    if chosen_amplitude is None:
        calibration["seed_source"] = "cached_source_visibility_missing_selection"
    return chosen_amplitude, report_path, calibration


def run_source_visibility_self_calibration(
    *,
    args: argparse.Namespace,
) -> tuple[float | None, dict[str, Any] | None]:
    calibration_root = Path(args.experiment_run_root) / "source_visibility_calibration"
    calibration_root.mkdir(parents=True, exist_ok=True)
    run_root = Path(args.experiment_run_root).parent
    selected_amplitude, calibration_report_path, calibration = select_cached_source_visibility_amplitude(
        source_output_device=args.source_output_device,
        cache_roots=[
            calibration_root,
            run_root / "phone_source_visibility",
            run_root / "phone_quiet_spot_search",
            run_root / "phone_predictive_180hz",
        ],
    )
    if calibration is None or selected_amplitude is None:
        calibration = {
            "calibration_source_amplitudes": [],
            "calibration_run_dir": None,
            "calibration_report": None,
            "calibration_command": None,
            "selected_source_amplitude": None,
            "seed_source": "missing_source_visibility_cache",
        }
        print("[source-visibility-calibration] no cached visibility report found; using default health amplitude", flush=True)
        return None, calibration
    print(
        f"[source-visibility-calibration] using cached amplitude {selected_amplitude:g} from {calibration_report_path}",
        flush=True,
    )
    return selected_amplitude, calibration


def report_matches_source_device(report: dict[str, Any], source_output_device: str | None) -> bool:
    if not source_output_device:
        return True
    config = report.get("config")
    if not isinstance(config, dict):
        return False
    source_device_fields = (
        config.get("source_output_device_spec"),
        config.get("source_output_device_name"),
    )
    source_device = source_output_device.casefold()
    for field in source_device_fields:
        if isinstance(field, str) and source_device in field.casefold():
            return True
    return False


def is_usable_authority_report(report: dict[str, Any]) -> bool:
    frequencies = report.get("frequencies")
    if not isinstance(frequencies, list) or not frequencies:
        return False
    return any(isinstance(entry, dict) for entry in frequencies)


def _load_authority_report_pointer(pointer_path: Path, source_output_device: str | None) -> str | None:
    if not pointer_path.exists():
        return None
    try:
        pointer = load_json(pointer_path)
    except (OSError, json.JSONDecodeError):
        return None
    report_path_value = pointer.get("report_path")
    if not isinstance(report_path_value, str) or not report_path_value:
        return None
    report_path = Path(report_path_value)
    if not report_path.exists():
        return None
    try:
        report = load_json(report_path)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(report, dict):
        return None
    if not is_usable_authority_report(report):
        return None
    if not report_matches_source_device(report, source_output_device):
        return None
    return str(report_path)


def _load_authority_seed_pointer(pointer_path: Path, source_output_device: str | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if not pointer_path.exists():
        return None, None
    try:
        pointer = load_json(pointer_path)
    except (OSError, json.JSONDecodeError):
        return None, None
    candidate = pointer.get("seed_candidate")
    if not isinstance(candidate, dict):
        return None, None
    if source_output_device:
        source_device = source_output_device.casefold()
        source_device_fields = (
            pointer.get("source_output_device_spec"),
            pointer.get("source_output_device_name"),
        )
        if not any(isinstance(field, str) and source_device in field.casefold() for field in source_device_fields):
            return None, None
    frequency_hz = candidate.get("frequency_hz")
    amplitude = candidate.get("amplitude")
    phase_deg = candidate.get("phase_deg")
    if not all(isinstance(value, (int, float)) for value in (frequency_hz, amplitude, phase_deg)):
        return None, None
    metadata = {
        "seed_report": str(pointer.get("report_path") or pointer_path),
        "seed_source": pointer.get("seed_source") or "latest_seed_pointer",
        "seed_candidate": {
            "frequency_hz": float(frequency_hz),
            "amplitude": float(amplitude),
            "phase_deg": float(phase_deg),
        },
        "authority_frequency_hz": pointer.get("authority_frequency_hz"),
        "source_output_device_spec": pointer.get("source_output_device_spec"),
        "source_output_device_name": pointer.get("source_output_device_name"),
    }
    return metadata["seed_candidate"], metadata


def discover_latest_authority_report(source_output_device: str | None = None) -> str | None:
    for base_dir in (AUTHORITY_FRESH_RUN_ROOT, AUTHORITY_RUN_ROOT):
        selected = _load_authority_report_pointer(base_dir / "latest_report.json", source_output_device)
        if selected is not None:
            return selected

    candidates: list[Path] = []
    for base_dir in (AUTHORITY_FRESH_RUN_ROOT, AUTHORITY_RUN_ROOT):
        if not base_dir.exists():
            continue
        for report_path in base_dir.rglob("report.json"):
            try:
                report = load_json(report_path)
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(report, dict):
                continue
            if not is_usable_authority_report(report):
                continue
            if not report_matches_source_device(report, source_output_device):
                continue
            candidates.append(report_path)
    if not candidates:
        return None
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return str(candidates[0])


def discover_latest_authority_seed(source_output_device: str | None = None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    for base_dir in (AUTHORITY_FRESH_RUN_ROOT, AUTHORITY_RUN_ROOT):
        seed_candidate, metadata = _load_authority_seed_pointer(base_dir / "latest_seed.json", source_output_device)
        if seed_candidate is not None and metadata is not None:
            return seed_candidate, metadata

    authority_report = discover_latest_authority_report(source_output_device)
    if authority_report is None:
        return None, None
    return load_authority_seed_candidate_from_report(authority_report)


def load_seed_candidate_from_report(path: str | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if not path:
        return None, None
    report_path = Path(path)
    if not report_path.exists():
        raise FileNotFoundError(f"missing seed report: {report_path}")
    report = load_json(report_path)
    if not isinstance(report, dict):
        raise SystemExit(f"seed report is malformed: {report_path}")
    candidate = report.get("direct_anti_tone_candidate")
    if not isinstance(candidate, dict):
        raise SystemExit(f"seed report is missing direct_anti_tone_candidate: {report_path}")
    frequency_hz = candidate.get("frequency_hz")
    amplitude = candidate.get("amplitude")
    phase_deg = candidate.get("phase_deg")
    if not all(isinstance(value, (int, float)) for value in (frequency_hz, amplitude, phase_deg)):
        raise SystemExit(f"seed report contains an invalid candidate: {json.dumps(candidate, indent=2)}")
    metadata = {
        "seed_report": str(report_path),
        "seed_source": "secondary_path_report",
        "seed_candidate": {
            "frequency_hz": float(frequency_hz),
            "amplitude": float(amplitude),
            "phase_deg": float(phase_deg),
        },
    }
    return metadata["seed_candidate"], metadata


def load_authority_seed_candidate_from_report(path: str | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if not path:
        return None, None
    report_path = Path(path)
    if not report_path.exists():
        raise FileNotFoundError(f"missing authority report: {report_path}")
    report = load_json(report_path)
    if not isinstance(report, dict):
        raise SystemExit(f"authority report is malformed: {report_path}")
    frequencies = report.get("frequencies")
    if not isinstance(frequencies, list) or not frequencies:
        return None, None
    summary_candidates = [entry for entry in frequencies if isinstance(entry, dict)]
    if not summary_candidates:
        return None, None
    target_frequency = 180.0
    summary = min(
        summary_candidates,
        key=lambda entry: abs(float(entry.get("frequency_hz", target_frequency)) - target_frequency),
    )
    source_tone_mag = summary.get("source_tone_mag_dbfs")
    source_tone_phase = summary.get("source_tone_phase_deg")
    best_anti_tone_mag = summary.get("best_anti_tone_mag_dbfs")
    best_anti_tone_phase = summary.get("best_anti_tone_phase_deg")
    best_anti_amplitude = summary.get("best_anti_amplitude")
    if not all(isinstance(value, (int, float)) for value in (source_tone_mag, source_tone_phase, best_anti_tone_mag, best_anti_tone_phase, best_anti_amplitude)):
        raise SystemExit(f"authority report contains an invalid frequency summary: {json.dumps(summary, indent=2)}")
    config = report.get("config") if isinstance(report.get("config"), dict) else {}
    authority_source_amplitude = float(config.get("source_amplitude") or 1.0)
    target_source_amplitude = 0.04
    amplitude_scale_db = 20.0 * math.log10(max(target_source_amplitude, 1e-12) / max(authority_source_amplitude, 1e-12))
    target_source_tone_mag = float(source_tone_mag) + amplitude_scale_db
    anti_gain_db = target_source_tone_mag - float(best_anti_tone_mag)
    seed_amplitude = float(
        np.clip(
            float(best_anti_amplitude) * 10.0 ** (anti_gain_db / 20.0),
            0.0,
            0.18,
        )
    )
    seed_phase = float((float(source_tone_phase) + 180.0 - float(best_anti_tone_phase)) % 360.0)
    candidate = {
        "frequency_hz": target_frequency,
        "amplitude": seed_amplitude,
        "phase_deg": seed_phase,
    }
    metadata = {
        "authority_report": str(report_path),
        "seed_source": "authority_report",
        "seed_candidate": candidate,
        "authority_frequency_hz": float(summary.get("frequency_hz", target_frequency)),
        "source_tone_mag_dbfs": float(source_tone_mag),
        "source_tone_phase_deg": float(source_tone_phase),
        "best_anti_tone_mag_dbfs": float(best_anti_tone_mag),
        "best_anti_tone_phase_deg": float(best_anti_tone_phase),
        "best_anti_amplitude": float(best_anti_amplitude),
        "authority_source_amplitude": authority_source_amplitude,
        "target_source_amplitude": target_source_amplitude,
        "target_source_tone_mag_dbfs": target_source_tone_mag,
        "anti_gain_db": anti_gain_db,
    }
    return candidate, metadata


def latest_run_dir(base_dir: Path, *, exclude_names: set[str] | None = None) -> Path:
    exclude_names = exclude_names or set()
    candidates = [path for path in base_dir.iterdir() if path.is_dir() and path.name not in exclude_names]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def load_report_pointer(base_dir: Path, pointer_name: str) -> Path | None:
    pointer_path = base_dir / pointer_name
    if not pointer_path.exists():
        return None
    try:
        pointer = load_json(pointer_path)
    except (OSError, json.JSONDecodeError):
        return None
    report_path = pointer.get("report_path")
    if not isinstance(report_path, str) or not report_path:
        return None
    candidate = Path(report_path)
    return candidate if candidate.exists() else None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", default="JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument(
        "--experiment-run-root",
        default="runs/phone_predictive_180hz",
        help="Root directory where the wrapped predictive experiment writes its run subdirectory.",
    )
    parser.add_argument("--summary-file", default=None)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--source-amplitude", type=float, default=DEFAULT_SOURCE_AMPLITUDE)
    parser.add_argument("--health-source-amplitude", type=float, default=DEFAULT_HEALTH_SOURCE_AMPLITUDE)
    parser.add_argument("--health-source-amplitude-fallback", type=float, default=0.10)
    parser.add_argument("--health-anti-amplitude", type=float, default=0.03)
    parser.add_argument("--health-settle-sec", type=float, default=0.1)
    parser.add_argument("--health-segment-sec", type=float, default=0.75)
    parser.add_argument("--health-gap-sec", type=float, default=0.75)
    parser.add_argument("--health-retries", type=int, default=0)
    parser.add_argument("--run-health-diagnostic", action="store_true")
    parser.add_argument("--skip-prepare", action="store_true")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument(
        "--seed-report",
        default=str(DEFAULT_SEED_REPORT),
        help="Secondary-path calibration report that provides the direct anti-tone candidate for the predictive run.",
    )
    parser.add_argument("--authority-report", default=None)
    parser.add_argument("--seed-frequency-hz", type=float, default=None)
    parser.add_argument("--seed-amplitude", type=float, default=None)
    parser.add_argument("--seed-phase-deg", type=float, default=None)
    parser.add_argument("--search-amplitudes", default="0.03")
    parser.add_argument("--search-phases-deg", default="180")
    parser.add_argument("--spsa-rounds", type=int, default=0)
    parser.add_argument("--baseline-sec", type=float, default=1.0)
    parser.add_argument("--score-sec", type=float, default=1.0)
    parser.add_argument("--confirmation-candidates", type=int, default=1)
    parser.add_argument("--confirmation-repeats", type=int, default=1)
    parser.add_argument("--confirmation-score-sec", type=float, default=1.0)
    parser.add_argument("--final-hold-sec", type=float, default=5.0)
    parser.add_argument("--final-hold-segment-sec", type=float, default=1.0)
    parser.add_argument("--final-hold-predictive-horizon-sec", type=float, default=0.2)
    parser.add_argument("--final-hold-predictive-amplitude-step", type=float, default=0.004)
    parser.add_argument("--final-hold-predictive-min-stability-score", type=float, default=0.0)
    parser.add_argument("--final-hold-predictive-complex-gain", type=float, default=0.75)
    parser.add_argument("--source-frequency-hz", type=float, default=180.0)
    return parser.parse_args()


def build_health_command(args: argparse.Namespace) -> list[str]:
    return [
        sys.executable,
        str(AUTHORITY_SCRIPT),
        "--health-diagnostic",
        "--server-url",
        args.server_url,
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--health-frequency-hz",
        "140",
        "--source-amplitude",
        f"{args.health_source_amplitude:g}",
        "--anti-amplitude",
        f"{args.health_anti_amplitude:g}",
        "--settle-sec",
        f"{args.health_settle_sec:g}",
        "--health-segment-sec",
        f"{args.health_segment_sec:g}",
        "--health-gap-sec",
        f"{args.health_gap_sec:g}",
        "--output-dir",
        "runs/phone_source_authority",
    ]


def build_experiment_wrapper_command(args: argparse.Namespace) -> list[str]:
    authority_report = getattr(args, "authority_report", None)
    seed_report = getattr(args, "seed_report", str(DEFAULT_SEED_REPORT))
    if authority_report is not None:
        seed_candidate, _seed_metadata = load_authority_seed_candidate_from_report(authority_report)
    else:
        seed_candidate, _seed_metadata = discover_latest_authority_seed(args.source_output_device)
    if seed_candidate is None:
        seed_candidate, _seed_metadata = load_seed_candidate_from_report(seed_report)
    if seed_candidate is None:
        raise SystemExit(f"predictive 180 Hz launcher requires a usable seed report: {seed_report}")
    seed_amplitude_value = max(float(seed_candidate["amplitude"]), float(args.health_anti_amplitude))
    seed_amplitude = f"{seed_amplitude_value:g}"
    seed_phase_deg = f"{float(seed_candidate['phase_deg']):g}"
    return [
        sys.executable,
        str(WRAPPER_SCRIPT),
        "--skip-prepare",
        "--skip-diagnostic",
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--experiment-run-root",
        args.experiment_run_root,
        "--diagnostic-source-amplitude",
        f"{args.source_amplitude:g}",
        "--diagnostic-anti-amplitude",
        f"{args.health_anti_amplitude:g}",
        *(["--summary-file", args.summary_file] if args.summary_file else []),
        *(["--verbose"] if args.verbose else []),
        "--",
        sys.executable,
        str(QUIET_SPOT_SCRIPT),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--output-dir",
        args.experiment_run_root,
        "--source-frequency-hz",
        f"{args.source_frequency_hz:g}",
        "--source-amplitude",
        f"{args.source_amplitude:g}",
        "--skip-authority-seed",
        "--search-frequencies-hz",
        "180",
        "--search-mode",
        "grid",
        "--search-amplitudes",
        seed_amplitude,
        "--search-phases-deg",
        seed_phase_deg,
        "--spsa-rounds",
        str(args.spsa_rounds),
        "--baseline-sec",
        f"{args.baseline_sec:g}",
        "--score-sec",
        f"{args.score_sec:g}",
        "--score-raw-capture",
        "--seed-frequency-hz",
        f"{float(seed_candidate['frequency_hz']):g}",
        "--seed-amplitude",
        seed_amplitude,
        "--seed-phase-deg",
        seed_phase_deg,
        "--confirmation-candidates",
        str(args.confirmation_candidates),
        "--confirmation-repeats",
        str(args.confirmation_repeats),
        "--confirmation-score-sec",
        f"{args.confirmation_score_sec:g}",
        "--final-control-sec",
        f"{args.final_hold_sec:g}",
        "--final-hold-sec",
        f"{args.final_hold_sec:g}",
        "--final-hold-segment-sec",
        f"{args.final_hold_segment_sec:g}",
        "--final-hold-relock-rounds",
        "0",
        "--final-hold-predictive-track",
        "--final-hold-raw-capture",
        "--final-hold-predictive-horizon-sec",
        f"{args.final_hold_predictive_horizon_sec:g}",
        "--final-hold-predictive-amplitude-step",
        f"{args.final_hold_predictive_amplitude_step:g}",
        "--final-hold-predictive-min-confidence-db",
        "0.25",
        "--final-hold-predictive-min-stability-score",
        f"{args.final_hold_predictive_min_stability_score:g}",
        "--final-hold-predictive-complex-gain",
        f"{args.final_hold_predictive_complex_gain:g}",
        "--final-hold-anti-floor",
        f"{args.health_anti_amplitude:g}",
        "--target-reduction-db",
        "5.0",
        "--required-success-sec",
        "5.0",
        "--interleave-control",
    ]


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)

    prep_report_path: Path | None = None
    prep_report: dict[str, Any] = {}
    if not args.skip_prepare:
        prep_cmd = [sys.executable, str(PREPARE_SCRIPT)]
        if not getattr(args, "skip_phone_media_volume_calibration", False) and getattr(args, "phone_media_volume_steps_from_min", None) is not None:
            prep_cmd.extend(
                [
                    "--phone-media-volume-steps-from-min",
                    str(getattr(args, "phone_media_volume_steps_from_min", None)),
                ]
            )
        run_command(prep_cmd, label="prepare", verbose=args.verbose)
        prep_report_path = load_report_pointer(PREPARE_RUN_ROOT, "latest_setup_report.json")
        if prep_report_path is None:
            prep_run_dir = latest_run_dir(PREPARE_RUN_ROOT)
            prep_report_path = prep_run_dir / "setup_report.json"
        else:
            prep_run_dir = prep_report_path.parent
        if not prep_report_path.exists():
            raise FileNotFoundError(f"missing setup_report.json in {prep_run_dir}")
        prep_report = load_json(prep_report_path)
        if not bool(prep_report.get("ok")):
            raise SystemExit(f"hardware prep failed: {json.dumps(prep_report, indent=2)}")
    else:
        prep_run_dir = None

    diag_report: dict[str, Any] | None = None
    diag_run_dir: Path | None = None
    source_visibility_calibration: dict[str, Any] | None = None
    if args.run_health_diagnostic:
        selected_source_amplitude, source_visibility_calibration = run_source_visibility_self_calibration(args=args)
        health_source_amplitude = float(args.health_source_amplitude)
        if selected_source_amplitude is not None:
            health_source_amplitude = float(selected_source_amplitude)
        args.health_source_amplitude = health_source_amplitude
        health_amplitudes = [health_source_amplitude]
        fallback_amplitude = float(args.health_source_amplitude_fallback)
        if fallback_amplitude > 0.0 and all(abs(fallback_amplitude - amplitude) > 1e-12 for amplitude in health_amplitudes):
            health_amplitudes.append(fallback_amplitude)
        diagnostic_attempts = max(1, int(args.health_retries) + 1)
        attempt_counter = 0
        for health_amplitude in health_amplitudes:
            health_cmd = build_health_command(args)
            if abs(health_amplitude - float(args.health_source_amplitude)) > 1e-12:
                amplitude_index = health_cmd.index("--source-amplitude") + 1
                health_cmd[amplitude_index] = f"{health_amplitude:g}"
            for attempt_index in range(diagnostic_attempts):
                attempt_counter += 1
                attempt_label = f"diagnostic[{attempt_counter}]"
                run_command(health_cmd, label=attempt_label, verbose=args.verbose)
                diag_report_pointer = load_report_pointer(AUTHORITY_RUN_ROOT, "latest_report.json")
                if diag_report_pointer is None:
                    diag_run_dir = latest_run_dir(AUTHORITY_RUN_ROOT)
                else:
                    diag_run_dir = diag_report_pointer.parent
                diag_report = load_json(diag_run_dir / "report.json")
                if diag_report.get("mode") != "health_diagnostic":
                    if attempt_index < diagnostic_attempts - 1:
                        continue
                    raise SystemExit(f"unexpected diagnostic report: {json.dumps(diag_report, indent=2)}")
                if not bool(diag_report.get("source_visible", False)):
                    if attempt_index < diagnostic_attempts - 1:
                        print(
                            f"[diagnostic] source below visibility gate; retrying ({attempt_index + 1}/{diagnostic_attempts})",
                            flush=True,
                        )
                        continue
                    if health_amplitude != health_amplitudes[-1]:
                        print(
                            f"[diagnostic] source still faint at {health_amplitude:g}; trying {health_amplitudes[-1]:g}",
                            flush=True,
                        )
                        break
                    raise SystemExit(f"health check below source visibility gate: {json.dumps(diag_report, indent=2)}")
                break
            if diag_report is not None and bool(diag_report.get("source_visible", False)):
                break
            if isinstance(diag_report, dict):
                calibrated_anti_amplitude = diag_report.get("calibrated_anti_amplitude")
                if isinstance(calibrated_anti_amplitude, (int, float)):
                    args.health_anti_amplitude = max(float(args.health_anti_amplitude), float(calibrated_anti_amplitude))

    experiment_cmd = build_experiment_wrapper_command(args)
    run_command(experiment_cmd, label="experiment", verbose=args.verbose)

    run_report_pointer = load_report_pointer(Path(args.experiment_run_root), "latest_report.json")
    if run_report_pointer is None:
        run_dir = latest_run_dir(Path(args.experiment_run_root), exclude_names={"source_visibility_calibration"})
    else:
        run_dir = run_report_pointer.parent
    report_path = run_dir / "report.json"
    if not report_path.exists():
        raise FileNotFoundError(f"missing report.json in {run_dir}")
    report = load_json(report_path)
    summary = {
        "started_utc": started_at.isoformat(),
        "prep_report": str(prep_report_path) if prep_report_path is not None else None,
        "prep_skipped": bool(args.skip_prepare),
        "diagnostic_report": str(diag_run_dir / "report.json") if diag_run_dir is not None else None,
        "source_visibility_calibration": source_visibility_calibration,
        "run_dir": str(run_dir),
        "report": str(report_path),
        "success_gate": report.get("success_gate"),
        "final_reduction_db": report.get("final_score", {}).get("reduction_db") if isinstance(report.get("final_score"), dict) else None,
        "final_tone_reduction_db": report.get("final_score", {}).get("tone_reduction_db") if isinstance(report.get("final_score"), dict) else None,
    }
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
