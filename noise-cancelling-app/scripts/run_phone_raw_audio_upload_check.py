#!/usr/bin/env python3
"""Run a small, separate phone raw-audio upload diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    build_mic_meter_command,
    build_phone_tone_command,
    make_command_id,
    post_phone_command,
    wait_for_phone_mic_meter_ready,
    write_json,
)

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"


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


def fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


def raw_capture_status_from_phone_status(status: dict[str, Any] | None) -> dict[str, Any] | None:
    mic_meter = status.get("mic_meter") if isinstance(status, dict) else None
    raw_capture = mic_meter.get("raw_audio_capture") if isinstance(mic_meter, dict) else None
    return raw_capture if isinstance(raw_capture, dict) else None


def build_upload_check_tone_command(
    *,
    run_dir: Path,
    base_url: str,
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
) -> dict[str, Any]:
    return build_phone_tone_command(
        run_dir,
        base_url=base_url,
        frequency_hz=frequency_hz,
        amplitude=amplitude,
        duration_sec=duration_sec,
        sample_rate=sample_rate,
        command_id=make_command_id("upload_check_tone"),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_raw_audio_upload_check")
    parser.add_argument("--capture-sec", type=float, default=0.1)
    parser.add_argument("--play-tone", action="store_true", default=True)
    parser.add_argument("--no-play-tone", dest="play_tone", action="store_false")
    parser.add_argument("--tone-frequency-hz", type=float, default=180.0)
    parser.add_argument("--tone-amplitude", type=float, default=0.04)
    parser.add_argument("--tone-duration-sec", type=float, default=1.5)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.set_defaults(clear_phone_metro_cache=True)
    parser.add_argument("--clear-phone-metro-cache", action="store_true")
    parser.add_argument("--no-clear-phone-metro-cache", dest="clear_phone_metro_cache", action="store_false")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_raw_audio_upload_check")
    prep_dir = run_dir / "prep"
    prep_dir.mkdir(parents=True, exist_ok=True)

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
        "--metro-port",
        "8081",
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

    state = fetch_json(f"{args.server_url}/api/state")
    phone_server_run_dir = Path(state.get("run_dir_path") or prep_dir)
    heartbeat = wait_for_phone_mic_meter_ready(args.server_url, timeout_sec=args.wait_sec, require_fresh=True)

    capture_id = make_command_id("raw")
    capture_label = "upload_check_ambient"
    command = build_mic_meter_command(
        True,
        raw_capture={
            "enabled": True,
            "capture_id": capture_id,
            "label": capture_label,
            "sample_rate": int(state.get("sample_rate") or 48000),
            "target_duration_sec": float(args.capture_sec),
        },
    )
    command_response = post_phone_command(args.server_url, command)
    expected_capture_id = str((command_response.get("command") or {}).get("raw_capture", {}).get("capture_id") or capture_id)
    capture_wav = phone_server_run_dir / "phone_raw_audio" / f"{capture_id}_{capture_label}.wav"
    capture_json = phone_server_run_dir / "phone_raw_audio" / f"{capture_id}_{capture_label}.json"

    tone_asset: dict[str, Any] | None = None
    play_process: subprocess.Popen[str] | None = None

    armed_deadline = time.time() + min(10.0, float(args.wait_sec))
    upload_deadline = time.time() + float(args.wait_sec)
    last_status: dict[str, Any] | None = None
    armed_seen = False
    matching_capture_seen = False
    matching_capture_uploaded = False
    matching_capture_error: Any = None
    while time.time() < armed_deadline:
        status = fetch_json(f"{args.server_url}/api/phone-heartbeat")
        last_status = status.get("status") if isinstance(status.get("status"), dict) else None
        raw_capture = raw_capture_status_from_phone_status(last_status)
        if isinstance(raw_capture, dict) and raw_capture.get("capture_id") == expected_capture_id:
            matching_capture_seen = True
            matching_capture_uploaded = bool(raw_capture.get("uploaded"))
            matching_capture_error = raw_capture.get("error")
        if isinstance(raw_capture, dict) and raw_capture.get("capture_id") == expected_capture_id and raw_capture.get("armed"):
            armed_seen = True
            break
        time.sleep(0.25)

    if args.play_tone:
        tone_label = "upload_check_tone"
        tone_asset = build_upload_check_tone_command(
            run_dir=run_dir,
            base_url=args.public_base_url,
            sample_rate=int(state.get("sample_rate") or 48000),
            frequency_hz=float(args.tone_frequency_hz),
            amplitude=float(args.tone_amplitude),
            duration_sec=float(args.tone_duration_sec),
        )
        tone_audio_path = run_dir / str(tone_asset.get("audio_file") or "")
        afplay = shutil.which("afplay")
        if not afplay:
            raise RuntimeError("afplay is required for the upload-check tone probe")
        play_process = subprocess.Popen([afplay, str(tone_audio_path)])
        print(
            f"[tone] playing {tone_label} {args.tone_frequency_hz:.1f} Hz for {args.tone_duration_sec:.1f} s",
            flush=True,
        )

    while time.time() < upload_deadline:
        status = fetch_json(f"{args.server_url}/api/phone-heartbeat")
        last_status = status.get("status") if isinstance(status.get("status"), dict) else None
        raw_capture = raw_capture_status_from_phone_status(last_status)
        if isinstance(raw_capture, dict) and raw_capture.get("capture_id") == expected_capture_id:
            matching_capture_seen = True
            matching_capture_uploaded = bool(raw_capture.get("uploaded"))
            matching_capture_error = raw_capture.get("error")
            if raw_capture.get("uploaded") or raw_capture.get("error"):
                break
        time.sleep(0.25)

    if play_process is not None:
        try:
            play_process.wait(timeout=max(5.0, float(args.tone_duration_sec) + 2.0))
        except subprocess.TimeoutExpired:
            play_process.kill()

    final_state = fetch_json(f"{args.server_url}/api/phone-heartbeat")
    final_status = final_state.get("status") if isinstance(final_state.get("status"), dict) else {}
    raw_capture_status = raw_capture_status_from_phone_status(final_status)
    if isinstance(raw_capture_status, dict) and raw_capture_status.get("capture_id") == expected_capture_id:
        matching_capture_seen = True
        matching_capture_uploaded = bool(raw_capture_status.get("uploaded"))
        matching_capture_error = raw_capture_status.get("error")
    artifacts_present = bool(capture_wav.exists() and capture_json.exists())
    ok = bool(matching_capture_seen and matching_capture_uploaded and not matching_capture_error)

    report = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "public_base_url": args.public_base_url,
        "capture_sec": float(args.capture_sec),
        "prep_result": {
            "returncode": prep_result.returncode,
            "stdout_line_count": len(prep_result.stdout.splitlines()),
            "stderr_line_count": len(prep_result.stderr.splitlines()),
        },
        "initial_phone_status": heartbeat,
        "armed_seen": armed_seen,
        "matching_capture_seen": matching_capture_seen,
        "artifacts_present": artifacts_present,
        "matching_capture_uploaded": matching_capture_uploaded,
        "matching_capture_error": matching_capture_error,
        "command": command_response.get("command"),
        "tone_asset": tone_asset,
        "initial_state": state,
        "final_phone_status": final_status,
        "artifacts": {
            "prep_run_dir": str(prep_dir),
            "capture_wav": str(capture_wav),
            "capture_json": str(capture_json),
        },
        "ok": ok,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    write_json(run_dir / "report.json", report)
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
