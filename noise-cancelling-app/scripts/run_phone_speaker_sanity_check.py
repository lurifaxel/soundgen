#!/usr/bin/env python3
"""Run one bounded source-speaker sanity check."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from run_phone_quiet_spot_search import (
    SineCallback,
    ToneState,
    build_final_hold_raw_capture_config,
    phone_server_run_dir_from_state,
    raw_audio_score_from_capture,
    raw_capture_artifact_paths,
    sanitize_capture_label,
    wait_for_raw_capture_upload,
)
from run_phone_source_visibility import run as run_source_visibility
from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    phone_heartbeat_is_fresh,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
    wait_for_phone_mic_meter_ready,
)

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run_command(cmd: list[str], *, label: str) -> subprocess.CompletedProcess[str]:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def parse_float_list(value: str) -> list[float]:
    return [float(part.strip()) for part in str(value).split(",") if part.strip()]


def numeric_or_none(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def select_confirmation_amplitude(
    visibility_report: dict[str, Any],
    *,
    fallback_amplitudes: list[float],
) -> tuple[float, str]:
    visible_amplitudes = visibility_report.get("visible_amplitudes")
    if isinstance(visible_amplitudes, list):
        numeric_visible = [float(value) for value in visible_amplitudes if isinstance(value, (int, float))]
        if numeric_visible:
            return float(min(numeric_visible)), "min_visible_amplitude"
    results = visibility_report.get("results")
    if isinstance(results, list):
        visible_from_results: list[float] = []
        for entry in results:
            if not isinstance(entry, dict) or not entry.get("visible"):
                continue
            candidate = entry.get("candidate")
            if not isinstance(candidate, dict):
                continue
            amplitude = numeric_or_none(candidate.get("amplitude"))
            if amplitude is not None:
                visible_from_results.append(amplitude)
        if visible_from_results:
            return float(min(visible_from_results)), "min_visible_result_amplitude"
    if fallback_amplitudes:
        return float(max(fallback_amplitudes)), "max_tested_fallback_amplitude"
    raise ValueError("no source amplitudes were available")


def score_delta_db(on_score: dict[str, Any] | None, off_score: dict[str, Any] | None, key: str) -> float | None:
    on_value = numeric_or_none((on_score or {}).get(key))
    off_value = numeric_or_none((off_score or {}).get(key))
    if on_value is None or off_value is None:
        return None
    return float(on_value - off_value)


def suspicious_visibility_patterns(visibility_report: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    results = visibility_report.get("results")
    if not isinstance(results, list) or not results:
        return ["visibility_results_missing"]
    tone_deltas = [numeric_or_none(entry.get("tone_delta_db")) for entry in results if isinstance(entry, dict)]
    numeric_deltas = [value for value in tone_deltas if value is not None]
    if any(value == 0.0 for value in numeric_deltas):
        reasons.append("visibility_contains_exact_zero")
    if numeric_deltas and len(set(numeric_deltas)) == 1 and len(numeric_deltas) > 1:
        reasons.append("visibility_flat_across_amplitudes")
    rounded = [round(value, 1) for value in numeric_deltas]
    if rounded and len(set(rounded)) == 1 and len(rounded) > 1:
        reasons.append("visibility_repeated_rounded_value")
    return reasons


def build_verdict(
    *,
    visibility_report: dict[str, Any],
    ambient_raw_score: dict[str, Any] | None,
    source_raw_score: dict[str, Any] | None,
    min_visibility_delta_db: float,
    min_raw_tone_delta_db: float,
) -> dict[str, Any]:
    visibility_reasons = suspicious_visibility_patterns(visibility_report)
    visible_amplitudes = visibility_report.get("visible_amplitudes")
    visibility_ok = bool(isinstance(visible_amplitudes, list) and visible_amplitudes)
    raw_tone_delta_db = score_delta_db(source_raw_score, ambient_raw_score, "tone_mag_dbfs")
    raw_rms_delta_db = score_delta_db(source_raw_score, ambient_raw_score, "wideband_rms_dbfs")
    suspicious = list(visibility_reasons)
    if raw_tone_delta_db == 0.0:
        suspicious.append("raw_tone_delta_exact_zero")
    if not visibility_ok:
        suspicious.append("visibility_failed")
    if raw_tone_delta_db is None:
        suspicious.append("raw_tone_delta_missing")
    raw_ok = raw_tone_delta_db is not None and raw_tone_delta_db >= float(min_raw_tone_delta_db)
    ok = bool(visibility_ok and raw_ok)
    reject_reasons: list[str] = []
    if not visibility_ok:
        reject_reasons.append(f"visibility_below_{min_visibility_delta_db:g}_db")
    if not raw_ok:
        reject_reasons.append(f"raw_tone_below_{min_raw_tone_delta_db:g}_db")
    return {
        "ok": ok,
        "visibility_ok": visibility_ok,
        "raw_ok": raw_ok,
        "raw_tone_delta_db": raw_tone_delta_db,
        "raw_rms_delta_db": raw_rms_delta_db,
        "suspicious_patterns": suspicious,
        "reject_reasons": reject_reasons,
    }


def capture_raw_score(
    *,
    server_url: str,
    phone_server_run_dir: Path,
    phase_label: str,
    frequency_hz: float,
    capture_sec: float,
    wait_timeout_sec: float,
) -> dict[str, Any]:
    raw_capture = build_final_hold_raw_capture_config(
        phase_label=sanitize_capture_label(phase_label),
        candidate=ToneState(frequency_hz, 0.0, 0.0).snapshot(),
        settle_sec=0.0,
        score_sec=float(capture_sec),
        poll_sec=0.25,
        capture_sec=float(capture_sec),
    )
    post_phone_command(
        server_url,
        build_mic_meter_command(
            True,
            raw_capture=raw_capture,
            target_tone_frequency_hz=frequency_hz,
        ),
    )
    raw_capture_status = wait_for_raw_capture_upload(
        server_url,
        str(raw_capture["capture_id"]),
        timeout_sec=float(wait_timeout_sec),
    )
    artifacts = raw_capture_artifact_paths(phone_server_run_dir, raw_capture)
    raw_score = raw_audio_score_from_capture(
        {"wav_path": artifacts.get("wav_path")},
        frequency_hz=float(frequency_hz),
        window_duration_sec=float(capture_sec),
    )
    return {
        **raw_capture,
        "status": raw_capture_status,
        "artifacts": artifacts,
        "raw_audio_score": raw_score,
    }


def require_fresh_phone_status(server_url: str, *, label: str, max_age_sec: float = 5.0) -> dict[str, Any]:
    status = fetch_phone_heartbeat(server_url)
    if not phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec):
        raise RuntimeError(f"{label} phone heartbeat is stale: {status}")
    return status


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--source-frequency-hz", type=float, default=180.0)
    parser.add_argument("--source-amplitudes", default="0.04,0.06,0.08,0.10,0.12,0.18")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--visibility-warmup-sec", type=float, default=8.0)
    parser.add_argument("--visibility-measure-sec", type=float, default=3.0)
    parser.add_argument("--capture-sec", type=float, default=0.5)
    parser.add_argument("--tone-warmup-sec", type=float, default=2.0)
    parser.add_argument("--min-tone-delta-db", type=float, default=6.0)
    parser.add_argument("--min-raw-tone-delta-db", type=float, default=6.0)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--output-dir", default="runs/phone_speaker_sanity_check")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.set_defaults(clear_phone_metro_cache=False)
    parser.add_argument("--clear-phone-metro-cache", action="store_true")
    parser.add_argument("--no-clear-phone-metro-cache", dest="clear_phone_metro_cache", action="store_false")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_speaker_sanity_check")
    prep_dir = run_dir / "prep"
    source_visibility_root = run_dir / "source_visibility"
    run_dir.mkdir(parents=True, exist_ok=True)

    amplitudes = parse_float_list(args.source_amplitudes)
    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "public_base_url": args.public_base_url,
        "server_port": args.server_port,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "source_frequency_hz": args.source_frequency_hz,
        "source_amplitudes": amplitudes,
        "source_sample_rate": args.source_sample_rate,
        "mac_output_volume": args.mac_output_volume,
        "visibility_warmup_sec": args.visibility_warmup_sec,
        "visibility_measure_sec": args.visibility_measure_sec,
        "capture_sec": args.capture_sec,
        "tone_warmup_sec": args.tone_warmup_sec,
        "min_tone_delta_db": args.min_tone_delta_db,
        "min_raw_tone_delta_db": args.min_raw_tone_delta_db,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    report: dict[str, Any] = {
        "run_dir": str(run_dir),
        "config": config,
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "report": str(run_dir / "report.json"),
        },
    }

    try:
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
            str(args.mac_output_volume),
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
        report["prep_result"] = {
            "returncode": prep_result.returncode,
            "stdout_line_count": len(prep_result.stdout.splitlines()),
            "stderr_line_count": len(prep_result.stderr.splitlines()),
        }

        initial_phone_status = wait_for_phone_mic_meter_ready(
            args.server_url,
            timeout_sec=args.wait_sec,
            require_fresh=True,
        )
        report["initial_phone_status"] = initial_phone_status
        phone_server_run_dir = phone_server_run_dir_from_state(args.server_url, prep_dir)
        report["phone_server_run_dir"] = str(phone_server_run_dir)

        visibility_report = run_source_visibility(
            argparse.Namespace(
                server_url=args.server_url,
                source_output_device=args.source_output_device,
                source_frequency_hz=args.source_frequency_hz,
                source_amplitudes=args.source_amplitudes,
                source_sample_rate=args.source_sample_rate,
                mac_output_volume=args.mac_output_volume,
                warmup_sec=args.visibility_warmup_sec,
                measure_sec=args.visibility_measure_sec,
                poll_sec=0.25,
                min_tone_delta_db=args.min_tone_delta_db,
                min_confidence_db=args.min_tone_delta_db,
                max_frequency_error_hz=5.0,
                output_dir=str(source_visibility_root),
            )
        )
        report["source_visibility"] = {
            "report": visibility_report,
            "report_path": visibility_report.get("artifacts", {}).get("report"),
        }
        confirmation_amplitude, confirmation_reason = select_confirmation_amplitude(
            visibility_report,
            fallback_amplitudes=amplitudes,
        )
        report["confirmation"] = {
            "source_amplitude": confirmation_amplitude,
            "selection_reason": confirmation_reason,
        }
        post_visibility_phone_status = require_fresh_phone_status(
            args.server_url,
            label="post-visibility",
        )
        report["post_visibility_phone_status"] = post_visibility_phone_status

        source_state = ToneState(args.source_frequency_hz, 0.0, 0.0)
        ambient_capture: dict[str, Any] | None = None
        source_capture: dict[str, Any] | None = None
        stream = sd.OutputStream(
            device=source_device_index,
            channels=2,
            samplerate=args.source_sample_rate,
            dtype="float32",
            callback=SineCallback(source_state, args.source_sample_rate),
        )
        try:
            with stream:
                source_state.set(args.source_frequency_hz, 0.0, 0.0)
                time.sleep(float(args.tone_warmup_sec))
                ambient_capture = capture_raw_score(
                    server_url=args.server_url,
                    phone_server_run_dir=phone_server_run_dir,
                    phase_label="ambient",
                    frequency_hz=args.source_frequency_hz,
                    capture_sec=args.capture_sec,
                    wait_timeout_sec=max(20.0, float(args.capture_sec) + 10.0),
                )
                source_state.set(args.source_frequency_hz, confirmation_amplitude, 0.0)
                time.sleep(float(args.tone_warmup_sec))
                source_capture = capture_raw_score(
                    server_url=args.server_url,
                    phone_server_run_dir=phone_server_run_dir,
                    phase_label="source",
                    frequency_hz=args.source_frequency_hz,
                    capture_sec=args.capture_sec,
                    wait_timeout_sec=max(20.0, float(args.capture_sec) + 10.0),
                )
        finally:
            source_state.set(args.source_frequency_hz, 0.0, 0.0)
            try:
                post_phone_command(args.server_url, build_mic_meter_command(False))
            except Exception as exc:  # noqa: BLE001
                print(f"cleanup mic-meter disable failed: {exc}", flush=True)

        report["raw_confirmation"] = {
            "ambient_capture": ambient_capture,
            "source_capture": source_capture,
        }
        report["verdict"] = build_verdict(
            visibility_report=visibility_report,
            ambient_raw_score=(ambient_capture or {}).get("raw_audio_score"),
            source_raw_score=(source_capture or {}).get("raw_audio_score"),
            min_visibility_delta_db=float(args.min_tone_delta_db),
            min_raw_tone_delta_db=float(args.min_raw_tone_delta_db),
        )
    except Exception as exc:  # noqa: BLE001
        report["error"] = str(exc)
        if "verdict" not in report:
            report["verdict"] = {
                "ok": False,
                "visibility_ok": False,
                "raw_ok": False,
                "raw_tone_delta_db": None,
                "raw_rms_delta_db": None,
                "suspicious_patterns": ["execution_error"],
                "reject_reasons": ["execution_error"],
            }
    report_path = run_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    latest_pointer = Path(args.output_dir) / "latest_report.json"
    latest_pointer.write_text(
        json.dumps(
            {
                "report_path": str(report_path),
                "updated_utc": datetime.now(timezone.utc).isoformat(),
                "ok": bool(((report.get("verdict") if isinstance(report.get("verdict"), dict) else {}) or {}).get("ok")),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2), flush=True)
    verdict = report.get("verdict") if isinstance(report.get("verdict"), dict) else {}
    return 0 if verdict.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
