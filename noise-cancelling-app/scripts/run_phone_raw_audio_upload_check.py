#!/usr/bin/env python3
"""Run a small, separate phone raw-audio upload diagnostic."""

from __future__ import annotations

import argparse
import json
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

from src.phone_noise_lab import build_mic_meter_command, make_command_id, post_phone_command, wait_for_phone_mic_meter_ready, write_json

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


def wait_for_file(path: Path, timeout_sec: float = 15.0, poll_sec: float = 0.25) -> bool:
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        if path.exists():
            return True
        time.sleep(float(poll_sec))
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_raw_audio_upload_check")
    parser.add_argument("--capture-sec", type=float, default=0.1)
    parser.add_argument("--wait-sec", type=float, default=20.0)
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
    if args.clear_phone_metro_cache:
        prep_cmd.append("--clear-phone-metro-cache")
    prep_result = run_command(prep_cmd, label="prepare")

    state = fetch_json(f"{args.server_url}/api/state")
    phone_server_run_dir = Path(state.get("run_dir_path") or prep_dir)
    heartbeat = wait_for_phone_mic_meter_ready(args.server_url, timeout_sec=args.wait_sec)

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
    capture_wav = phone_server_run_dir / "phone_raw_audio" / f"{capture_id}_{capture_label}.wav"
    capture_json = phone_server_run_dir / "phone_raw_audio" / f"{capture_id}_{capture_label}.json"

    armed_deadline = time.time() + min(10.0, float(args.wait_sec))
    upload_deadline = time.time() + float(args.wait_sec)
    last_status: dict[str, Any] | None = None
    armed_seen = False
    while time.time() < armed_deadline:
        status = fetch_json(f"{args.server_url}/api/phone-heartbeat")
        last_status = status.get("status") if isinstance(status.get("status"), dict) else None
        raw_capture = last_status.get("raw_audio_capture") if isinstance(last_status, dict) else None
        if isinstance(raw_capture, dict) and raw_capture.get("armed"):
            armed_seen = True
            break
        time.sleep(0.25)

    while time.time() < upload_deadline:
        status = fetch_json(f"{args.server_url}/api/phone-heartbeat")
        last_status = status.get("status") if isinstance(status.get("status"), dict) else None
        raw_capture = last_status.get("raw_audio_capture") if isinstance(last_status, dict) else None
        if isinstance(raw_capture, dict):
            if raw_capture.get("uploaded") or raw_capture.get("error"):
                break
        time.sleep(0.25)

    artifact_wait_sec = min(10.0, float(args.wait_sec))
    uploaded = wait_for_file(capture_wav, timeout_sec=artifact_wait_sec)
    metadata = wait_for_file(capture_json, timeout_sec=artifact_wait_sec)
    final_state = fetch_json(f"{args.server_url}/api/phone-heartbeat")
    final_status = final_state.get("status") if isinstance(final_state.get("status"), dict) else {}
    raw_capture_status = final_status.get("raw_audio_capture") if isinstance(final_status, dict) else None
    ok = bool(isinstance(raw_capture_status, dict) and raw_capture_status.get("uploaded"))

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
        "command": command_response.get("command"),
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
