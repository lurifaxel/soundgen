#!/usr/bin/env python3
"""Deterministically prepare the Mac/Android phone testbed for an experiment."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_lab_preflight import find_adb
from src.phone_lab_setup import (
    ensure_adb_reverse,
    ensure_macos_output_volume,
    ensure_phone_mic_meter,
    force_stop_phone_app,
    is_phone_metro_healthy,
    launch_phone_app,
    get_macos_output_volume,
    phone_metro_health_url,
    set_phone_media_volume,
    route_macos_output,
    run_setup_preflight,
    start_phone_metro,
    wait_for_http_health,
)
from src.phone_lab_preflight import wait_for_phone_foreground
from src.phone_noise_lab import wait_for_phone_app_ready


PHONE_SERVER_SCRIPT = ROOT / "scripts" / "phone_noise_lab_server.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-host", default="0.0.0.0")
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--run-dir", default="runs/phone_testbed_setup")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=100)
    parser.add_argument("--adb-reverse-port", type=int, default=8765)
    parser.add_argument("--metro-port", type=int, default=8081)
    parser.add_argument("--route-mac-output", action="store_true", default=True)
    parser.add_argument("--no-route-mac-output", dest="route_mac_output", action="store_false")
    parser.add_argument("--start-phone-server", action="store_true", default=True)
    parser.add_argument("--no-start-phone-server", dest="start_phone_server", action="store_false")
    parser.add_argument("--restart-phone-server", action="store_true", default=False)
    parser.add_argument("--start-phone-metro", action="store_true", default=True)
    parser.add_argument("--no-start-phone-metro", dest="start_phone_metro", action="store_false")
    parser.add_argument("--clear-phone-metro-cache", action="store_true", default=False)
    parser.add_argument("--launch-phone-app", action="store_true", default=True)
    parser.add_argument("--no-launch-phone-app", dest="launch_phone_app", action="store_false")
    parser.add_argument("--enable-mic-meter", action="store_true", default=True)
    parser.add_argument("--no-enable-mic-meter", dest="enable_mic_meter", action="store_false")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument("--wait-sec", type=float, default=30.0)
    return parser.parse_args()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_latest_pointer(root: Path, report_path: Path) -> None:
    _write_json(
        root / "latest_setup_report.json",
        {
            "report_path": str(report_path),
            "updated_utc": datetime.now(timezone.utc).isoformat(),
        },
    )


def _start_phone_server(run_dir: Path, host: str, port: int, public_base_url: str) -> subprocess.Popen[str]:
    cmd = [
        sys.executable,
        str(PHONE_SERVER_SCRIPT),
        "--run-dir",
        str(run_dir),
        "--host",
        host,
        "--port",
        str(port),
        "--public-base-url",
        public_base_url,
    ]
    log_path = run_dir / "phone_server.log"
    log_handle = open(log_path, "a", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    setattr(process, "_log_handle", log_handle)
    return process


def _stop_processes_on_port(port: int, *, timeout_sec: float = 5.0) -> dict[str, Any]:
    """Stop any processes listening on a TCP port.

    This is used to restart the phone noise lab server deterministically.
    """

    try:
        probe = subprocess.run(
            ["lsof", "-ti", f"tcp:{int(port)}"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("lsof is required to restart the phone server") from exc

    if probe.returncode not in {0, 1}:
        raise RuntimeError(f"lsof failed while checking tcp:{port}: {probe.stderr.strip() or probe.stdout.strip()}")

    pids = [int(line.strip()) for line in probe.stdout.splitlines() if line.strip().isdigit()]
    if not pids:
        return {"ok": True, "detail": "no server to stop", "port": int(port)}

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            continue

    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        probe = subprocess.run(
            ["lsof", "-ti", f"tcp:{int(port)}"],
            capture_output=True,
            text=True,
            check=False,
        )
        remaining = [int(line.strip()) for line in probe.stdout.splitlines() if line.strip().isdigit()]
        if not remaining:
            return {"ok": True, "detail": "stopped", "port": int(port), "pids": pids}
        time.sleep(0.1)

    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            continue
    return {"ok": True, "detail": "killed after timeout", "port": int(port), "pids": pids}


def _adb_reverse(port: int) -> dict[str, Any]:
    return ensure_adb_reverse(port)


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.run_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_testbed_setup")
    run_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "public_base_url": args.public_base_url,
        "run_dir": str(run_dir),
        "steps": [],
    }

    def record(step: str, payload: dict[str, Any]) -> None:
        entry = {"step": step, **payload}
        report["steps"].append(entry)
        print(json.dumps(entry, indent=2), flush=True)

    if args.route_mac_output:
        route_result = route_macos_output(args.mac_output)
        record("mac_output", route_result)
        volume_result = ensure_macos_output_volume(args.mac_output_volume)
        record("mac_output_volume", volume_result)
    else:
        record("mac_output_volume", get_macos_output_volume())

    adb = find_adb()
    if adb is None:
        record("adb", {"ok": False, "detail": "adb not found on PATH"})
        _write_json(run_dir / "setup_report.json", report)
        raise SystemExit("adb not found on PATH")

    reverse_8765 = _adb_reverse(args.adb_reverse_port)
    record("adb_reverse_8765", reverse_8765)
    reverse_8081 = _adb_reverse(args.metro_port)
    record("adb_reverse_8081", reverse_8081)

    phone_server_proc = None
    if args.start_phone_server:
        if args.restart_phone_server:
            record("phone_server", _stop_processes_on_port(args.server_port))
            phone_server_proc = _start_phone_server(run_dir, args.server_host, args.server_port, args.public_base_url)
            record("phone_server", {"ok": True, "detail": "restarting in background", "pid": phone_server_proc.pid})
            if not wait_for_http_health(args.server_url, path="/api/health", timeout_sec=args.wait_sec):
                record("phone_server_ready", {"ok": False, "detail": "server did not become healthy"})
                _write_json(run_dir / "setup_report.json", report)
                raise SystemExit("phone server did not become healthy")
            record("phone_server_ready", {"ok": True, "detail": "healthy"})
        elif wait_for_http_health(args.server_url, path="/api/health", timeout_sec=1.5):
            record("phone_server", {"ok": True, "detail": "already healthy"})
        else:
            phone_server_proc = _start_phone_server(run_dir, args.server_host, args.server_port, args.public_base_url)
            record("phone_server", {"ok": True, "detail": "starting in background", "pid": phone_server_proc.pid})
            if not wait_for_http_health(args.server_url, path="/api/health", timeout_sec=args.wait_sec):
                record("phone_server_ready", {"ok": False, "detail": "server did not become healthy"})
                _write_json(run_dir / "setup_report.json", report)
                raise SystemExit("phone server did not become healthy")
            record("phone_server_ready", {"ok": True, "detail": "healthy"})

    phone_metro_proc = None
    if args.start_phone_metro:
        metro_url = phone_metro_health_url()
        if args.clear_phone_metro_cache:
            record("phone_metro", _stop_processes_on_port(args.metro_port))
        if not args.clear_phone_metro_cache and is_phone_metro_healthy():
            record("phone_metro", {"ok": True, "detail": "already healthy"})
        else:
            phone_metro_proc = start_phone_metro(
                log_path=run_dir / "phone_metro.log",
                clear_cache=bool(args.clear_phone_metro_cache),
            )
            record("phone_metro", {"ok": True, "detail": "starting in background", "pid": phone_metro_proc.pid})
            if not wait_for_http_health("http://127.0.0.1:8081", path="/status", timeout_sec=args.wait_sec):
                record("phone_metro_ready", {"ok": False, "detail": "Metro did not become healthy"})
                _write_json(run_dir / "setup_report.json", report)
                raise SystemExit("phone Metro did not become healthy")
            record("phone_metro_ready", {"ok": True, "detail": "healthy", "url": metro_url})

    if args.launch_phone_app:
        record("phone_force_stop", force_stop_phone_app(adb))
        if args.clear_phone_metro_cache:
            record("adb_reverse_8765_after_metro", _adb_reverse(args.adb_reverse_port))
            record("adb_reverse_8081_after_metro", _adb_reverse(args.metro_port))
        launch_result = launch_phone_app(adb)
        record("phone_launch", launch_result)
        foreground_ok, foreground_detail = wait_for_phone_foreground(adb, timeout_sec=args.wait_sec)
        record("phone_foreground_ready", {"ok": foreground_ok, "detail": foreground_detail})
        if not foreground_ok:
            _write_json(run_dir / "setup_report.json", report)
            raise SystemExit("phone app did not become foreground after launch")

    if args.enable_mic_meter:
        mic_meter_result = ensure_phone_mic_meter(args.server_url, enabled=True)
        record("mic_meter", mic_meter_result)
        ready_status = wait_for_phone_app_ready(
            args.server_url,
            timeout_sec=args.wait_sec,
            require_fresh=True,
            max_age_sec=5.0,
        )
        record(
            "phone_ready",
            {
                "ok": True,
                "detail": "phone heartbeat and mic meter are ready",
                "status": ready_status,
            },
        )

    if (
        not args.skip_phone_media_volume_calibration
        and args.phone_media_volume_steps_from_min is not None
        and not args.enable_mic_meter
    ):
        record(
            "phone_media_volume",
            {
                "ok": False,
                "detail": "phone media volume calibration requires mic-meter readiness",
                "requested_steps_from_min": int(args.phone_media_volume_steps_from_min),
            },
        )
        _write_json(run_dir / "setup_report.json", report)
        raise SystemExit("phone media volume calibration requires mic-meter readiness")

    if not args.skip_phone_media_volume_calibration and args.phone_media_volume_steps_from_min is not None:
        media_volume_result = set_phone_media_volume(
            args.server_url,
            steps_from_min=int(args.phone_media_volume_steps_from_min),
            settle_ms=100,
            timeout_sec=args.wait_sec,
        )
        record("phone_media_volume", media_volume_result)
        if not bool(media_volume_result.get("ok")):
            _write_json(run_dir / "setup_report.json", report)
            raise SystemExit("phone media volume calibration failed")

    preflight = run_setup_preflight(args.server_url, adb_reverse_port=args.adb_reverse_port)
    record("preflight", preflight)
    report["ok"] = bool(preflight.get("ok"))
    report["artifacts"] = {
        "setup_report": str(run_dir / "setup_report.json"),
        "phone_server_log": "phone_server.log",
        "phone_metro_log": "phone_metro.log",
    }
    report["created_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_json(run_dir / "setup_report.json", report)
    _write_latest_pointer(Path(args.run_dir), run_dir / "setup_report.json")
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
