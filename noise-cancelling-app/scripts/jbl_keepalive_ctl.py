#!/usr/bin/env python3
"""Start, stop, or inspect the quiet JBL keep-alive loop."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import resolve_sounddevice_output_device_spec, write_json

KEEPALIVE_SCRIPT = ROOT / "scripts" / "run_jbl_keepalive.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--output-device", default="JBL Flip 5")
    common.add_argument("--frequency-hz", type=float, default=180.0)
    common.add_argument("--amplitude", type=float, default=0.005)
    common.add_argument("--burst-sec", type=float, default=2.0)
    common.add_argument("--interval-sec", type=float, default=300.0)
    common.add_argument("--cycles", type=int, default=12)
    common.add_argument("--sample-rate", type=int, default=44100)
    common.add_argument("--state-dir", default="runs/jbl_keepalive")

    start = subparsers.add_parser("start", parents=[common], help="Start the keep-alive loop in the background")
    stop = subparsers.add_parser("stop", parents=[common], help="Stop the background keep-alive loop")
    status = subparsers.add_parser("status", parents=[common], help="Report whether the keep-alive loop is running")

    return parser.parse_args()


def state_paths(state_dir: Path) -> tuple[Path, Path, Path]:
    pid_path = state_dir / "keepalive.pid"
    report_path = state_dir / "keepalive_state.json"
    log_path = state_dir / "keepalive.log"
    return pid_path, report_path, log_path


def load_pid(pid_path: Path) -> int | None:
    try:
        return int(pid_path.read_text(encoding="utf-8").strip())
    except Exception:
        return None


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def start_keepalive(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    pid_path, report_path, log_path = state_paths(state_dir)
    existing_pid = load_pid(pid_path)
    if existing_pid is not None and process_alive(existing_pid):
        raise SystemExit(f"keepalive already running with pid {existing_pid}")

    device_index, device_name = resolve_sounddevice_output_device_spec(args.output_device, role="keepalive")
    cmd = [
        sys.executable,
        str(KEEPALIVE_SCRIPT),
        "--output-device",
        str(args.output_device),
        "--frequency-hz",
        str(args.frequency_hz),
        "--amplitude",
        str(args.amplitude),
        "--burst-sec",
        str(args.burst_sec),
        "--interval-sec",
        str(args.interval_sec),
        "--cycles",
        str(args.cycles),
        "--sample-rate",
        str(args.sample_rate),
        "--output-dir",
        str(state_dir),
    ]

    log_handle = open(log_path, "a", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    pid_path.write_text(f"{process.pid}\n", encoding="utf-8")
    write_json(
        report_path,
        {
            "started_utc": datetime.now(timezone.utc).isoformat(),
            "pid": process.pid,
            "command": cmd,
            "output_device": device_index,
            "output_device_name": device_name,
            "output_device_spec": str(args.output_device),
            "frequency_hz": float(args.frequency_hz),
            "amplitude": float(args.amplitude),
            "burst_sec": float(args.burst_sec),
            "interval_sec": float(args.interval_sec),
            "cycles": int(args.cycles),
            "sample_rate": int(args.sample_rate),
            "log_path": str(log_path),
            "pid_path": str(pid_path),
            "status": "running",
        },
    )
    print(
        json.dumps(
            {
                "ok": True,
                "pid": process.pid,
                "pid_path": str(pid_path),
                "log_path": str(log_path),
                "output_device_name": device_name,
            },
            indent=2,
        )
    )
    return 0


def stop_keepalive(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir)
    pid_path, report_path, _ = state_paths(state_dir)
    pid = load_pid(pid_path)
    if pid is None:
        print(json.dumps({"ok": False, "detail": "no pid file found"}, indent=2))
        return 1
    if not process_alive(pid):
        print(json.dumps({"ok": True, "detail": "process already stopped", "pid": pid}, indent=2))
        return 0
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    print(json.dumps({"ok": True, "detail": "sent SIGTERM", "pid": pid}, indent=2))
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["stopped_utc"] = datetime.now(timezone.utc).isoformat()
        report["status"] = "stopped"
        write_json(report_path, report)
    return 0


def status_keepalive(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir)
    pid_path, report_path, _ = state_paths(state_dir)
    pid = load_pid(pid_path)
    alive = bool(pid is not None and process_alive(pid))
    report: dict[str, Any] = {
        "ok": alive,
        "pid": pid,
        "pid_path": str(pid_path),
        "report_path": str(report_path),
        "alive": alive,
    }
    if report_path.exists():
        try:
            report["state"] = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            report["state_error"] = str(exc)
    print(json.dumps(report, indent=2))
    return 0 if alive else 1


def main() -> int:
    args = parse_args()
    if args.command == "start":
        return start_keepalive(args)
    if args.command == "stop":
        return stop_keepalive(args)
    if args.command == "status":
        return status_keepalive(args)
    raise RuntimeError(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
