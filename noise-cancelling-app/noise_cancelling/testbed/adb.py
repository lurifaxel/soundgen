"""Everything done to the phone over USB with adb."""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

from noise_cancelling.testbed.results import attempt, run

PHONE_PACKAGE = "com.anonymous.phonenoisesource"
PHONE_ACTIVITY_HINT = "MainActivity"
PHONE_APP_DEV_URL = "exp+phone-noise-source://expo-development-client/?url=" + quote(
    "exp://127.0.0.1:8081", safe="")


def find_adb() -> str | None:
    adb = shutil.which("adb")
    if adb:
        return adb
    candidates = [
        Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "adb",
        Path.home() / "Android" / "Sdk" / "platform-tools" / "adb",
    ]
    return next((str(candidate) for candidate in candidates if candidate.exists()), None)


def adb_reverse(port: int) -> dict[str, Any]:
    """Let the phone reach this Mac's port over the cable."""
    adb = find_adb()
    if adb is None:
        return {"ok": False, "detail": "adb not found on PATH"}
    return attempt([adb, "reverse", f"tcp:{int(port)}", f"tcp:{int(port)}"], port=int(port), adb=adb)


def launch_phone_app(adb: str) -> dict[str, Any]:
    cmd = [adb, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", PHONE_APP_DEV_URL]
    return attempt(cmd, dev_url=PHONE_APP_DEV_URL)


def force_stop_phone_app(adb: str, package_name: str = PHONE_PACKAGE) -> dict[str, Any]:
    return attempt([adb, "shell", "am", "force-stop", package_name], package=package_name)


def read_devices(adb: str) -> tuple[bool, str]:
    try:
        result = run([adb, "devices", "-l"])
    except Exception as exc:  # pragma: no cover - defensive startup path
        return False, str(exc)
    lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
    devices = [line for line in lines[1:] if "\tdevice" in line or " device " in line]
    if not devices:
        return False, "no authorized adb devices found"
    return True, "; ".join(devices)


def read_foreground(adb: str) -> tuple[bool, str]:
    """Is the phone app what is on the screen?"""
    try:
        result = run([adb, "shell", "dumpsys", "window"])
    except Exception as exc:  # pragma: no cover - defensive startup path
        return False, str(exc)
    lines = [line.strip() for line in (result.stdout or "").splitlines()
             if "mCurrentFocus=" in line or "mFocusedApp=" in line]
    if not lines:
        return False, "no focus lines found in dumpsys window"
    focused = " | ".join(lines)
    if any("DevLauncherActivity" in line for line in lines):
        return False, focused
    return any(PHONE_PACKAGE in line and PHONE_ACTIVITY_HINT in line for line in lines), focused


def wait_for_phone_foreground(adb: str, *, timeout_sec: float = 30.0, poll_sec: float = 0.5) -> tuple[bool, str]:
    deadline = time.time() + float(timeout_sec)
    last_detail = "timed out waiting for phone foreground"
    while time.time() < deadline:
        ok, last_detail = read_foreground(adb)
        if ok:
            return True, last_detail
        time.sleep(float(poll_sec))
    return False, last_detail
