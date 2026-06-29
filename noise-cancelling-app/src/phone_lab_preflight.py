from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path

try:
    from src.phone_noise_lab import phone_heartbeat_is_fresh, phone_mic_meter_is_fresh
except ImportError:  # pragma: no cover - supports direct imports from ``src/`` scripts
    from phone_noise_lab import phone_heartbeat_is_fresh, phone_mic_meter_is_fresh


EXPECTED_PHONE_PACKAGE = "com.anonymous.phonenoisesource"
EXPECTED_PHONE_ACTIVITY_HINT = "MainActivity"


@dataclass
class PreflightCheck:
    name: str
    ok: bool
    detail: str


@dataclass
class PreflightResult:
    ok: bool
    checks: list[PreflightCheck]
    adb_path: str | None
    server_url: str


def find_adb() -> str | None:
    adb = shutil.which("adb")
    if adb:
        return adb
    candidates = [
        Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "adb",
        Path.home() / "Android" / "Sdk" / "platform-tools" / "adb",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def _run_capture(cmd: list[str], *, timeout_sec: float = 10.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=True)


def ensure_adb_reverse(port: int) -> PreflightCheck:
    adb = find_adb()
    if adb is None:
        return PreflightCheck("adb reverse", False, "adb not found on PATH")
    try:
        result = _run_capture([adb, "reverse", f"tcp:{int(port)}", f"tcp:{int(port)}"])
        detail = (result.stdout or result.stderr or "ok").strip()
        return PreflightCheck("adb reverse", True, detail)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stdout or exc.stderr or str(exc)).strip()
        return PreflightCheck("adb reverse", False, detail)
    except Exception as exc:  # pragma: no cover - defensive startup path
        return PreflightCheck("adb reverse", False, str(exc))


def _read_adb_devices(adb: str) -> tuple[bool, str]:
    try:
        result = _run_capture([adb, "devices", "-l"])
    except Exception as exc:  # pragma: no cover - defensive startup path
        return False, str(exc)

    lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
    devices = [line for line in lines[1:] if "\tdevice" in line or " device " in line]
    if not devices:
        return False, "no authorized adb devices found"
    return True, "; ".join(devices)


def _read_phone_foreground(adb: str) -> tuple[bool, str]:
    try:
        result = _run_capture([adb, "shell", "dumpsys", "window"])
    except Exception as exc:  # pragma: no cover - defensive startup path
        return False, str(exc)

    lines = [
        line.strip()
        for line in (result.stdout or "").splitlines()
        if "mCurrentFocus=" in line or "mFocusedApp=" in line
    ]
    if not lines:
        return False, "no focus lines found in dumpsys window"

    focused = " | ".join(lines)
    current_focus_lines = [line for line in lines if "mCurrentFocus=" in line]
    focused_app_lines = [line for line in lines if "mFocusedApp=" in line]
    if any("DevLauncherActivity" in line for line in current_focus_lines + focused_app_lines):
        return False, focused
    current_focus_ok = any(
        EXPECTED_PHONE_PACKAGE in line and EXPECTED_PHONE_ACTIVITY_HINT in line for line in current_focus_lines
    )
    focused_app_ok = any(
        EXPECTED_PHONE_PACKAGE in line and EXPECTED_PHONE_ACTIVITY_HINT in line for line in focused_app_lines
    )
    ok = current_focus_ok or focused_app_ok
    return ok, focused


def wait_for_phone_foreground(adb: str, *, timeout_sec: float = 30.0, poll_sec: float = 0.5) -> tuple[bool, str]:
    import time

    deadline = time.time() + float(timeout_sec)
    last_detail = "timed out waiting for phone foreground"
    while time.time() < deadline:
        ok, detail = _read_phone_foreground(adb)
        last_detail = detail
        if ok:
            return True, detail
        time.sleep(float(poll_sec))
    return False, last_detail


def _read_phone_heartbeat(server_url: str) -> tuple[bool, str, dict[str, object] | None]:
    try:
        with urllib.request.urlopen(f"{server_url.rstrip('/')}/api/phone-heartbeat", timeout=2.0) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return False, str(exc), None

    status = payload.get("status") if isinstance(payload, dict) else None
    if not isinstance(status, dict):
        return False, f"unexpected heartbeat payload: {payload!r}", None

    screen = str(status.get("screen", "") or "")
    connection_state = str(status.get("connection_state", "") or "")
    ok = screen == "phone-noise-source" and connection_state == "connected"
    detail = f"screen={screen!r}, connection_state={connection_state!r}, updated_utc={status.get('updated_utc')!r}"
    return ok, detail, status


def run_phone_lab_preflight(
    *,
    server_url: str,
    adb_reverse_port: int = 8765,
) -> PreflightResult:
    checks: list[PreflightCheck] = []
    adb = find_adb()
    checks.append(PreflightCheck("adb available", adb is not None, adb or "adb not found"))

    if adb is not None:
        devices_ok, devices_detail = _read_adb_devices(adb)
        checks.append(PreflightCheck("adb device", devices_ok, devices_detail))
        checks.append(ensure_adb_reverse(adb_reverse_port))
        focus_ok, focus_detail = _read_phone_foreground(adb)
        checks.append(PreflightCheck("phone foreground", focus_ok, focus_detail))
    else:
        checks.append(PreflightCheck("adb device", False, "adb not available"))
        checks.append(PreflightCheck("adb reverse", False, "adb not available"))
        checks.append(PreflightCheck("phone foreground", False, "adb not available"))

    heartbeat_ok, heartbeat_detail, heartbeat_status = _read_phone_heartbeat(server_url)
    checks.append(PreflightCheck("phone heartbeat", heartbeat_ok, heartbeat_detail))
    if heartbeat_ok and isinstance(heartbeat_status, dict):
        fresh_ok = phone_heartbeat_is_fresh(heartbeat_status)
        fresh_detail = heartbeat_detail if fresh_ok else f"stale heartbeat: {heartbeat_detail}"
        checks.append(PreflightCheck("phone heartbeat fresh", fresh_ok, fresh_detail))
        mic_fresh_ok = phone_mic_meter_is_fresh(heartbeat_status)
        mic_detail = heartbeat_detail if mic_fresh_ok else f"stale mic meter: {heartbeat_detail}"
        checks.append(PreflightCheck("phone mic meter fresh", mic_fresh_ok, mic_detail))
    else:
        checks.append(PreflightCheck("phone heartbeat fresh", False, heartbeat_detail))
        checks.append(PreflightCheck("phone mic meter fresh", False, heartbeat_detail))

    return PreflightResult(
        ok=all(check.ok for check in checks),
        checks=checks,
        adb_path=adb,
        server_url=server_url,
    )


def format_preflight_result(result: PreflightResult) -> dict[str, object]:
    return {
        "ok": bool(result.ok),
        "adb_path": result.adb_path,
        "server_url": result.server_url,
        "checks": [asdict(check) for check in result.checks],
    }
