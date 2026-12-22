#!/usr/bin/env python3
"""Run a one-command autonomous source-recovery loop."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from contextlib import suppress
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from run_phone_quiet_spot_search import SineCallback, ToneState, phone_server_run_dir_from_state
from run_phone_source_visibility import run as run_source_visibility
from src.phone_lab_setup import ensure_macos_output_volume
from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    phone_heartbeat_is_fresh,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
    wait_for_phone_mic_meter_ready,
)
from run_phone_speaker_sanity_check import (
    build_verdict,
    capture_raw_score,
    numeric_or_none,
    parse_float_list,
    require_fresh_phone_status,
    run_command,
    select_confirmation_amplitude,
    suspicious_visibility_patterns,
)

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _freshness_summary(
    *,
    initial_status: dict[str, Any] | None,
    post_visibility_status: dict[str, Any] | None,
    ambient_status: dict[str, Any] | None,
    source_status: dict[str, Any] | None,
) -> dict[str, Any]:
    statuses = [initial_status, post_visibility_status, ambient_status, source_status]
    fresh = []
    for status in statuses:
        if not isinstance(status, dict):
            fresh.append(False)
            continue
        fresh.append(phone_heartbeat_is_fresh(status))
    return {
        "initial": fresh[0],
        "post_visibility": fresh[1],
        "ambient_capture": fresh[2],
        "source_capture": fresh[3],
        "all_fresh": all(fresh),
    }


def _clipping_status(visibility_report: dict[str, Any], ambient_capture: dict[str, Any] | None, source_capture: dict[str, Any] | None) -> dict[str, Any]:
    visibility_clipping = 0.0
    for result in visibility_report.get("results") or []:
        if not isinstance(result, dict):
            continue
        score = result.get("score")
        if isinstance(score, dict):
            value = numeric_or_none(score.get("tone_clipping_fraction"))
            if value is not None:
                visibility_clipping = max(visibility_clipping, value)
    raw_scores = []
    for capture in (ambient_capture, source_capture):
        if not isinstance(capture, dict):
            continue
        score = capture.get("raw_audio_score")
        if isinstance(score, dict):
            raw_scores.append(numeric_or_none(score.get("tone_mag_dbfs")))
    return {
        "visibility_clipping_fraction": visibility_clipping,
        "raw_scores_present": len(raw_scores) == 2,
        "detected": visibility_clipping > 0.0,
    }


def _target_frequency_error_hz(visibility_report: dict[str, Any]) -> float | None:
    results = visibility_report.get("results")
    if not isinstance(results, list) or not results:
        return None
    first_visible = None
    for result in results:
        if not isinstance(result, dict):
            continue
        if not result.get("visible"):
            continue
        first_visible = result
        break
    if first_visible is None:
        first_visible = results[0] if isinstance(results[0], dict) else None
    if not isinstance(first_visible, dict):
        return None
    warmup_estimate = first_visible.get("warmup_estimate")
    candidate = first_visible.get("candidate")
    if not isinstance(warmup_estimate, dict) or not isinstance(candidate, dict):
        return None
    estimate_frequency = numeric_or_none(warmup_estimate.get("frequency_hz"))
    frequency_hz = numeric_or_none(candidate.get("frequency_hz"))
    if estimate_frequency is None or frequency_hz is None:
        return None
    return float(abs(estimate_frequency - frequency_hz))


def _best_candidate_key(candidate: dict[str, Any]) -> tuple[float, float, float, float]:
    source_over_ambient = numeric_or_none(candidate.get("source_over_ambient_db"))
    if source_over_ambient is None:
        source_over_ambient = -999.0
    repeat = numeric_or_none(candidate.get("repeat_variation_db"))
    if repeat is None:
        repeat = 999.0
    clip = 1.0 if candidate.get("clipping_or_saturation_status", {}).get("detected") else 0.0
    return (
        float(candidate.get("passes") is True),
        float(source_over_ambient),
        -float(repeat),
        -float(clip),
    )


def _candidate_failure_record(
    *,
    candidate_index: int,
    attempt_index: int,
    frequency_hz: float,
    mac_output_volume: int,
    source_device_index: int,
    source_device_name: str,
    source_amplitude: float | None,
    mac_volume_result: dict[str, Any] | None,
    error: Exception,
) -> dict[str, Any]:
    reason = str(error)
    return {
        "candidate_index": candidate_index,
        "attempt_index": attempt_index,
        "frequency_hz": frequency_hz,
        "source_amplitude": source_amplitude,
        "mac_output_volume": mac_output_volume,
        "source_output_device": source_device_index,
        "source_output_device_name": source_device_name,
        "selection_reason": "error",
        "mac_volume_result": mac_volume_result,
        "visibility_report_path": None,
        "visibility_report": None,
        "source_over_ambient_db": None,
        "target_frequency_error_hz": None,
        "telemetry_freshness": {
            "initial": False,
            "post_visibility": False,
            "ambient_capture": False,
            "source_capture": False,
            "all_fresh": False,
        },
        "raw_capture_artifacts": {},
        "clipping_or_saturation_status": {"detected": False},
        "retry_history": [],
        "passes": False,
        "reject_reasons": [reason],
        "source_tone_delta_db": None,
        "raw_rms_delta_db": None,
        "suspicious_patterns": [],
        "error": reason,
    }


def _run_candidate(
    *,
    args: argparse.Namespace,
    frequency_hz: float,
    mac_output_volume: int,
    source_amplitudes: list[float],
    run_dir: Path,
    source_device_index: int,
    source_device_name: str,
    candidate_index: int,
    attempt_index: int,
) -> dict[str, Any]:
    candidate_dir = run_dir / f"candidate_{candidate_index:03d}_attempt_{attempt_index:02d}"
    candidate_dir.mkdir(parents=True, exist_ok=True)

    mac_volume_result = ensure_macos_output_volume(mac_output_volume)
    visibility = run_source_visibility(
        argparse.Namespace(
            server_url=args.server_url,
            source_output_device=args.source_output_device,
            source_frequency_hz=frequency_hz,
            source_amplitudes=",".join(str(amplitude) for amplitude in source_amplitudes),
            source_sample_rate=args.source_sample_rate,
            mac_output_volume=mac_output_volume,
            warmup_sec=args.visibility_warmup_sec,
            measure_sec=args.visibility_measure_sec,
            poll_sec=args.poll_sec,
            min_tone_delta_db=args.min_tone_delta_db,
            min_confidence_db=args.min_confidence_db,
            max_frequency_error_hz=args.max_frequency_error_hz,
            output_dir=str(candidate_dir / "source_visibility"),
        )
    )

    confirmation_amplitude, selection_reason = select_confirmation_amplitude(
        visibility,
        fallback_amplitudes=source_amplitudes,
    )
    visibility_patterns = suspicious_visibility_patterns(visibility)
    wait_sec = float(getattr(args, "wait_sec", 60.0))
    post_visibility_status = wait_for_phone_mic_meter_ready(
        args.server_url,
        timeout_sec=wait_sec,
        require_fresh=True,
    )
    phone_server_run_dir = phone_server_run_dir_from_state(args.server_url, candidate_dir / "prep")

    source_state = ToneState(frequency_hz, 0.0, 0.0)
    ambient_capture: dict[str, Any] | None = None
    source_capture: dict[str, Any] | None = None
    raw_retry_history: list[dict[str, Any]] = []
    stream = sd.OutputStream(
        device=source_device_index,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate),
    )

    def capture_pair() -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        source_state.set(frequency_hz, 0.0, 0.0)
        time.sleep(float(args.raw_warmup_sec))
        ambient = capture_raw_score(
            server_url=args.server_url,
            phone_server_run_dir=phone_server_run_dir,
            phase_label="ambient",
            frequency_hz=frequency_hz,
            capture_sec=args.capture_sec,
            wait_timeout_sec=max(20.0, float(args.capture_sec) + 10.0),
        )
        source_state.set(frequency_hz, confirmation_amplitude, 0.0)
        time.sleep(float(args.raw_warmup_sec))
        source = capture_raw_score(
            server_url=args.server_url,
            phone_server_run_dir=phone_server_run_dir,
            phase_label="source",
            frequency_hz=frequency_hz,
            capture_sec=args.capture_sec,
            wait_timeout_sec=max(20.0, float(args.capture_sec) + 10.0),
        )
        return ambient, source

    try:
        with stream:
            for raw_retry_index in range(max(1, int(args.raw_retries)) + 1):
                ambient_capture, source_capture = capture_pair()
                ambient_score = (ambient_capture or {}).get("raw_audio_score")
                source_score = (source_capture or {}).get("raw_audio_score")
                raw_retry_history.append(
                    {
                        "raw_retry_index": raw_retry_index + 1,
                        "ambient_capture": ambient_capture,
                        "source_capture": source_capture,
                        "ambient_ok": isinstance(ambient_score, dict) and not ambient_score.get("error"),
                        "source_ok": isinstance(source_score, dict) and not source_score.get("error"),
                    }
                )
                if isinstance(ambient_score, dict) and not ambient_score.get("error") and isinstance(source_score, dict) and not source_score.get("error"):
                    break
    finally:
        source_state.set(frequency_hz, 0.0, 0.0)
        with suppress(Exception):
            post_phone_command(args.server_url, build_mic_meter_command(False))

    verdict = build_verdict(
        visibility_report=visibility,
        ambient_raw_score=(ambient_capture or {}).get("raw_audio_score"),
        source_raw_score=(source_capture or {}).get("raw_audio_score"),
        min_visibility_delta_db=float(args.min_tone_delta_db),
        min_raw_tone_delta_db=float(args.min_tone_delta_db),
    )
    source_tone_delta_db = verdict.get("raw_tone_delta_db")
    visibility_tone_delta_db = None
    if visibility.get("results"):
        first_visible = next((entry for entry in visibility["results"] if isinstance(entry, dict) and entry.get("visible")), None)
        if first_visible is None and visibility["results"]:
            first_visible = visibility["results"][0] if isinstance(visibility["results"][0], dict) else None
        if isinstance(first_visible, dict):
            visibility_tone_delta_db = numeric_or_none(first_visible.get("tone_delta_db"))
    source_over_ambient_db = source_tone_delta_db if source_tone_delta_db is not None else visibility_tone_delta_db
    telemetry = _freshness_summary(
        initial_status=visibility.get("initial_phone_status"),
        post_visibility_status=post_visibility_status,
        ambient_status=(ambient_capture or {}).get("status"),
        source_status=(source_capture or {}).get("status"),
    )
    clipping_or_saturation_status = _clipping_status(visibility, ambient_capture, source_capture)
    target_frequency_error_hz = _target_frequency_error_hz(visibility)

    reject_reasons: list[str] = []
    if not telemetry["all_fresh"]:
        reject_reasons.append("telemetry or capture freshness not proven")
    if clipping_or_saturation_status["detected"]:
        reject_reasons.append("clipping or saturation detected")
    if source_over_ambient_db is None:
        reject_reasons.append("missing source-over-ambient tone delta")
    elif source_over_ambient_db < float(args.min_tone_delta_db):
        reject_reasons.append(f"source-over-ambient tone delta below {args.min_tone_delta_db:g} dB")
    if target_frequency_error_hz is None:
        reject_reasons.append("missing target frequency error")
    if visibility_patterns:
        reject_reasons.extend(visibility_patterns)
    if not verdict.get("raw_ok"):
        reject_reasons.extend(verdict.get("reject_reasons") or [])

    pass_condition = (
        telemetry["all_fresh"]
        and not clipping_or_saturation_status["detected"]
        and source_over_ambient_db is not None
        and source_over_ambient_db >= float(args.min_tone_delta_db)
        and target_frequency_error_hz is not None
        and not verdict.get("suspicious_patterns")
        and verdict.get("raw_ok") is True
    )

    candidate = {
        "candidate_index": candidate_index,
        "attempt_index": attempt_index,
        "frequency_hz": frequency_hz,
        "source_amplitude": confirmation_amplitude,
        "mac_output_volume": mac_output_volume,
        "source_output_device": source_device_index,
        "source_output_device_name": source_device_name,
        "selection_reason": selection_reason,
        "mac_volume_result": mac_volume_result,
        "visibility_report_path": visibility.get("artifacts", {}).get("report"),
        "visibility_report": visibility,
        "source_over_ambient_db": source_over_ambient_db,
        "target_frequency_error_hz": target_frequency_error_hz,
        "telemetry_freshness": telemetry,
        "raw_capture_artifacts": {
            "ambient": (ambient_capture or {}).get("artifacts"),
            "source": (source_capture or {}).get("artifacts"),
        },
        "clipping_or_saturation_status": clipping_or_saturation_status,
        "retry_history": raw_retry_history,
        "passes": bool(pass_condition),
        "reject_reasons": sorted({*reject_reasons}),
        "source_tone_delta_db": verdict.get("raw_tone_delta_db"),
        "raw_rms_delta_db": verdict.get("raw_rms_delta_db"),
        "suspicious_patterns": verdict.get("suspicious_patterns") or [],
    }
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--source-frequencies-hz", default="80,100,120,140,160,180,200,220")
    parser.add_argument("--source-amplitudes", default="0.04,0.06,0.08,0.10,0.12,0.16,0.20,0.24,0.30")
    parser.add_argument("--mac-output-volumes", default="70,85,90")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--visibility-warmup-sec", type=float, default=8.0)
    parser.add_argument("--visibility-measure-sec", type=float, default=3.0)
    parser.add_argument("--raw-warmup-sec", type=float, default=2.0)
    parser.add_argument("--capture-sec", type=float, default=0.5)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--min-tone-delta-db", type=float, default=6.0)
    parser.add_argument("--min-confidence-db", type=float, default=6.0)
    parser.add_argument("--max-frequency-error-hz", type=float, default=5.0)
    parser.add_argument("--candidate-retries", type=int, default=1)
    parser.add_argument("--raw-retries", type=int, default=1)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--output-dir", default="runs/phone_source_recovery")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.set_defaults(clear_phone_metro_cache=False)
    parser.add_argument("--clear-phone-metro-cache", action="store_true")
    parser.add_argument("--no-clear-phone-metro-cache", dest="clear_phone_metro_cache", action="store_false")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_source_recovery")
    prep_dir = run_dir / "prep"
    run_dir.mkdir(parents=True, exist_ok=True)

    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(args.source_output_device, role="source")
    frequencies = parse_float_list(args.source_frequencies_hz)
    amplitudes = parse_float_list(args.source_amplitudes)
    mac_output_volumes = [int(value) for value in parse_float_list(args.mac_output_volumes)]
    prep_mac_volume = int(max(mac_output_volumes)) if mac_output_volumes else 70
    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "public_base_url": args.public_base_url,
        "server_port": args.server_port,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "source_frequencies_hz": frequencies,
        "source_amplitudes": amplitudes,
        "mac_output_volumes": mac_output_volumes,
        "source_sample_rate": args.source_sample_rate,
        "visibility_warmup_sec": args.visibility_warmup_sec,
        "visibility_measure_sec": args.visibility_measure_sec,
        "raw_warmup_sec": args.raw_warmup_sec,
        "capture_sec": args.capture_sec,
        "poll_sec": args.poll_sec,
        "min_tone_delta_db": args.min_tone_delta_db,
        "min_confidence_db": args.min_confidence_db,
        "max_frequency_error_hz": args.max_frequency_error_hz,
        "candidate_retries": args.candidate_retries,
        "raw_retries": args.raw_retries,
    }
    _write_json(run_dir / "config.json", config)

    prep_cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--run-dir",
        str(prep_dir),
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--server-port",
        str(args.server_port),
        "--adb-reverse-port",
        str(args.server_port),
        "--mac-output-volume",
        str(prep_mac_volume),
    ]
    if not args.skip_phone_media_volume_calibration and args.phone_media_volume_steps_from_min is not None:
        prep_cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(args.phone_media_volume_steps_from_min),
            ]
        )
    if args.clear_phone_metro_cache:
        prep_cmd.append("--clear-phone-metro-cache")
    prep_result = run_command(prep_cmd, label="prepare")
    prep_summary = {
        "returncode": prep_result.returncode,
        "stdout_line_count": len(prep_result.stdout.splitlines()),
        "stderr_line_count": len(prep_result.stderr.splitlines()),
    }

    initial_status = wait_for_phone_mic_meter_ready(
        args.server_url,
        timeout_sec=args.wait_sec,
        require_fresh=True,
    )
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")

    candidates: list[dict[str, Any]] = []
    retry_history: list[dict[str, Any]] = []
    selected: dict[str, Any] | None = None
    candidate_index = 0

    for frequency_hz in frequencies:
        if selected is not None:
            break
        for mac_output_volume in mac_output_volumes:
            if selected is not None:
                break
            for attempt_index in range(1, max(1, int(args.candidate_retries)) + 2):
                candidate_index += 1
                print(
                    f"source recovery: {frequency_hz:.1f} Hz @ source-device {source_device_name} mac volume {mac_output_volume}",
                    flush=True,
                )
                try:
                    candidate = _run_candidate(
                        args=args,
                        frequency_hz=frequency_hz,
                        mac_output_volume=mac_output_volume,
                        source_amplitudes=amplitudes,
                        run_dir=run_dir,
                        source_device_index=source_device_index,
                        source_device_name=source_device_name,
                        candidate_index=candidate_index,
                        attempt_index=attempt_index,
                    )
                except Exception as exc:  # noqa: BLE001
                    candidate = _candidate_failure_record(
                        candidate_index=candidate_index,
                        attempt_index=attempt_index,
                        frequency_hz=frequency_hz,
                        mac_output_volume=mac_output_volume,
                        source_device_index=source_device_index,
                        source_device_name=source_device_name,
                        source_amplitude=amplitudes[0] if amplitudes else None,
                        mac_volume_result=None,
                        error=exc,
                    )
                candidates.append(candidate)
                retry_history.append(
                    {
                        "candidate_index": candidate_index,
                        "attempt_index": attempt_index,
                        "frequency_hz": frequency_hz,
                        "mac_output_volume": mac_output_volume,
                        "passes": candidate["passes"],
                        "reject_reasons": candidate["reject_reasons"],
                    }
                )
                if candidate["passes"]:
                    selected = candidate
                    break
                if attempt_index > int(args.candidate_retries):
                    break

    recommended = selected or max(candidates, key=_best_candidate_key, default=None)
    decision = "pass" if selected is not None else "fail"
    final_report = {
        "started_utc": started_at.isoformat(),
        "decision": decision,
        "recommended_frequency_hz": recommended.get("frequency_hz") if recommended else None,
        "recommended_source_amplitude": recommended.get("source_amplitude") if recommended else None,
        "recommended_mac_output_volume": recommended.get("mac_output_volume") if recommended else None,
        "source_output_device": recommended.get("source_output_device") if recommended else source_device_index,
        "source_over_ambient_db": recommended.get("source_over_ambient_db") if recommended else None,
        "target_frequency_error_hz": recommended.get("target_frequency_error_hz") if recommended else None,
        "telemetry_freshness": recommended.get("telemetry_freshness") if recommended else {},
        "raw_capture_artifacts": recommended.get("raw_capture_artifacts") if recommended else {},
        "clipping_or_saturation_status": recommended.get("clipping_or_saturation_status") if recommended else {},
        "pass_fail_decision": decision,
        "reject_reasons": [
            {
                "frequency_hz": candidate["frequency_hz"],
                "mac_output_volume": candidate["mac_output_volume"],
                "source_amplitude": candidate["source_amplitude"],
                "reject_reasons": candidate["reject_reasons"],
            }
            for candidate in candidates
            if candidate["reject_reasons"]
        ],
        "all_tested_candidates": candidates,
        "retry_history": retry_history,
        "prep_report_path": str(prep_dir / "setup_report.json"),
        "prep_report": prep_summary,
        "initial_phone_status": initial_status,
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "report": str(run_dir / "report.json"),
        },
    }
    if selected is not None:
        final_report["recommended_candidate"] = selected
    _write_json(run_dir / "report.json", final_report)
    _write_json(
        Path(args.output_dir) / "latest_report.json",
        {
            "report_path": str(run_dir / "report.json"),
            "updated_utc": datetime.now(timezone.utc).isoformat(),
            "decision": decision,
        },
    )
    print(json.dumps(final_report, indent=2), flush=True)
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
