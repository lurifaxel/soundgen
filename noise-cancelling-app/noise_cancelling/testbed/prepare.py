"""Get the testbed ready for a run, one step at a time, and report each step.

Prepare Android over USB or verify a running browser microphone over Wi-Fi.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from noise_cancelling.phone.readiness import wait_for_phone_app_ready
from noise_cancelling.testbed.adb import (
    adb_reverse,
    find_adb,
    force_stop_phone_app,
    launch_phone_app,
    wait_for_phone_foreground,
)
from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, get_macos_output_volume, route_macos_output
from noise_cancelling.testbed.options import parse_args
from noise_cancelling.testbed.phone_control import ensure_phone_mic_meter, set_phone_media_volume
from noise_cancelling.testbed.preflight import run_setup_preflight
from noise_cancelling.testbed.services import (
    METRO_URL,
    is_phone_metro_healthy,
    phone_metro_health_url,
    server_saves_here,
    start_phone_metro,
    start_phone_server,
    stop_processes_on_port,
    wait_for_http_health,
)


def main() -> int:
    args = parse_args()
    setup = Setup(args)
    if args.wifi_phone:
        return prepare_wifi_phone(args, setup)
    prepare_mac_audio(args, setup)
    adb = connect_usb(args, setup)
    if args.start_phone_server:
        ensure_phone_server(args, setup)
    if args.start_phone_metro:
        ensure_metro(args, setup)
    if args.launch_phone_app:
        restart_phone_app(args, setup, adb)
    if args.enable_mic_meter:
        start_microphone(args, setup)
    calibrate_phone_volume(args, setup)
    return final_check(args, setup)


class Setup:
    """The report of one setup, written into its own run folder."""

    def __init__(self, args) -> None:
        started_at = datetime.now(UTC)
        self.root = Path(args.run_dir)
        self.run_dir = self.root / started_at.strftime("%Y%m%d-%H%M%S_phone_testbed_setup")
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.run_dir / "setup_report.json"
        self.report: dict[str, Any] = {
            "started_utc": started_at.isoformat(),
            "server_url": args.server_url,
            "public_base_url": args.public_base_url,
            "run_dir": str(self.run_dir),
            "steps": [],
        }

    def record(self, step: str, payload: dict[str, Any]) -> None:
        entry = {"step": step, **payload}
        self.report["steps"].append(entry)
        print(json.dumps(entry, indent=2), flush=True)

    def fail(self, message: str) -> None:
        """Save what happened so far and stop."""
        _write_json(self.path, self.report)
        raise SystemExit(message)


def prepare_wifi_phone(args, setup: Setup) -> int:
    """Verify a live browser microphone without touching the phone server."""
    try:
        status = wait_for_phone_app_ready(args.server_url, timeout_sec=args.wait_sec, require_fresh=True)
    except (OSError, RuntimeError):
        setup.record("phone_ready", {"ok": False, "detail": "Open the phone page and start its microphone."})
        return finish(setup, ok=False)
    mic = status.get("mic_meter") or {}
    ready = status.get("app_marker") == "phone-web-page" and bool(mic.get("is_streaming"))
    detail = "Browser microphone is streaming." if ready else "Open the phone page and start its microphone."
    setup.record("phone_ready", {"ok": ready, "detail": detail})
    return finish(setup, ok=ready and prepare_mac_audio(args, setup))


def prepare_mac_audio(args, setup: Setup) -> bool:
    if not args.route_mac_output:
        volume = get_macos_output_volume()
        setup.record("mac_output_volume", volume)
        return volume["ok"]
    output = route_macos_output(args.mac_output)
    setup.record("mac_output", output)
    volume = ensure_macos_output_volume(args.mac_output_volume)
    setup.record("mac_output_volume", volume)
    return (output["ok"] and output.get("current_output") == args.mac_output
            and volume["ok"] and volume.get("current_volume") == args.mac_output_volume)


def connect_usb(args, setup: Setup) -> str:
    adb = find_adb()
    if adb is None:
        setup.record("adb", {"ok": False, "detail": "adb not found on PATH"})
        setup.fail("adb not found on PATH")
    setup.record("adb_reverse_8765", adb_reverse(args.adb_reverse_port))
    setup.record("adb_reverse_8081", adb_reverse(args.metro_port))
    return adb


def ensure_phone_server(args, setup: Setup) -> None:
    if args.restart_phone_server:
        setup.record("phone_server", stop_processes_on_port(args.server_port))
        _start_server(args, setup, "restarting in background")
    elif not wait_for_http_health(args.server_url, path="/api/health", timeout_sec=1.5):
        _start_server(args, setup, "starting in background")
    elif server_saves_here(args.server_url):
        setup.record("phone_server", {"ok": True, "detail": "already healthy"})
    else:
        setup.record("phone_server", stop_processes_on_port(args.server_port))
        _start_server(args, setup, "restarting: the running one was started from another copy of the code")


def ensure_metro(args, setup: Setup) -> None:
    if args.clear_phone_metro_cache:
        setup.record("phone_metro", stop_processes_on_port(args.metro_port))
    elif is_phone_metro_healthy():
        setup.record("phone_metro", {"ok": True, "detail": "already healthy"})
        return
    process = start_phone_metro(log_path=setup.run_dir / "phone_metro.log",
                                clear_cache=bool(args.clear_phone_metro_cache))
    setup.record("phone_metro", {"ok": True, "detail": "starting in background", "pid": process.pid})
    if not wait_for_http_health(METRO_URL, path="/status", timeout_sec=args.wait_sec):
        setup.record("phone_metro_ready", {"ok": False, "detail": "Metro did not become healthy"})
        setup.fail("phone Metro did not become healthy")
    setup.record("phone_metro_ready", {"ok": True, "detail": "healthy", "url": phone_metro_health_url()})


def restart_phone_app(args, setup: Setup, adb: str) -> None:
    setup.record("phone_force_stop", force_stop_phone_app(adb))
    if args.clear_phone_metro_cache:
        setup.record("adb_reverse_8765_after_metro", adb_reverse(args.adb_reverse_port))
        setup.record("adb_reverse_8081_after_metro", adb_reverse(args.metro_port))
    setup.record("phone_launch", launch_phone_app(adb))
    foreground_ok, detail = wait_for_phone_foreground(adb, timeout_sec=args.wait_sec)
    setup.record("phone_foreground_ready", {"ok": foreground_ok, "detail": detail})
    if not foreground_ok:
        setup.fail("phone app did not become foreground after launch")


def start_microphone(args, setup: Setup) -> None:
    setup.record("mic_meter", ensure_phone_mic_meter(args.server_url, enabled=True))
    status = wait_for_phone_app_ready(args.server_url, timeout_sec=args.wait_sec, require_fresh=True, max_age_sec=5.0)
    setup.record("phone_ready", {"ok": True, "detail": "phone heartbeat and mic meter are ready", "status": status})


def calibrate_phone_volume(args, setup: Setup) -> None:
    steps = args.phone_media_volume_steps_from_min
    if args.skip_phone_media_volume_calibration or steps is None:
        return
    if not args.enable_mic_meter:
        setup.record("phone_media_volume", {
            "ok": False,
            "detail": "phone media volume calibration requires mic-meter readiness",
            "requested_steps_from_min": int(steps),
        })
        setup.fail("phone media volume calibration requires mic-meter readiness")
    result = set_phone_media_volume(args.server_url, steps_from_min=int(steps), settle_ms=100,
                                    timeout_sec=args.wait_sec)
    setup.record("phone_media_volume", result)
    if not bool(result.get("ok")):
        setup.fail("phone media volume calibration failed")


def final_check(args, setup: Setup) -> int:
    preflight = run_setup_preflight(args.server_url, adb_reverse_port=args.adb_reverse_port)
    setup.record("preflight", preflight)
    return finish(setup, ok=bool(preflight.get("ok")))


def finish(setup: Setup, *, ok: bool) -> int:
    report = setup.report
    report["ok"] = ok
    report["artifacts"] = {
        "setup_report": str(setup.path),
        "phone_server_log": "phone_server.log",
        "phone_metro_log": "phone_metro.log",
    }
    report["created_utc"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_json(setup.path, report)
    _write_latest_pointer(setup.root, setup.path)
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report["ok"] else 1


def _start_server(args, setup: Setup, detail: str) -> None:
    process = start_phone_server(setup.run_dir, args.server_host, args.server_port, args.public_base_url)
    setup.record("phone_server", {"ok": True, "detail": detail, "pid": process.pid})
    if not wait_for_http_health(args.server_url, path="/api/health", timeout_sec=args.wait_sec):
        setup.record("phone_server_ready", {"ok": False, "detail": "server did not become healthy"})
        setup.fail("phone server did not become healthy")
    setup.record("phone_server_ready", {"ok": True, "detail": "healthy"})


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_latest_pointer(root: Path, report_path: Path) -> None:
    pointer = {"report_path": str(report_path), "updated_utc": datetime.now(UTC).isoformat()}
    _write_json(root / "latest_setup_report.json", pointer)
