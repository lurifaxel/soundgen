from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any
from shlex import quote
from urllib.parse import quote as url_quote
import urllib.error
import urllib.request

from src.phone_lab_preflight import find_adb, run_phone_lab_preflight


ROOT = Path(__file__).resolve().parents[1]
PHONE_APP_DIR = ROOT / "mobile" / "phone-noise-source"
PHONE_APP_DEV_URL = "exp+phone-noise-source://expo-development-client/?url=" + url_quote(
    "exp://127.0.0.1:8081",
    safe="",
)


def find_switch_audio_source() -> str | None:
    tool = shutil.which("SwitchAudioSource")
    return tool


def find_osascript() -> str | None:
    return shutil.which("osascript")


def route_macos_output(device_name: str = "MacBook Pro Speakers") -> dict[str, Any]:
    tool = find_switch_audio_source()
    if tool is None:
        return {"ok": False, "detail": "SwitchAudioSource not found"}
    try:
        result = subprocess.run(
            [tool, "-s", device_name],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10.0,
            check=True,
        )
        detail = (result.stdout or result.stderr or "ok").strip()
        current = subprocess.run(
            [tool, "-c"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10.0,
            check=True,
        )
        current_output = (current.stdout or current.stderr or "").strip()
        return {"ok": True, "detail": detail, "current_output": current_output, "device_name": device_name}
    except subprocess.CalledProcessError as exc:
        detail = (exc.stdout or exc.stderr or str(exc)).strip()
        return {"ok": False, "detail": detail, "device_name": device_name}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "device_name": device_name}


def get_macos_output_volume() -> dict[str, Any]:
    tool = find_osascript()
    if tool is None:
        return {"ok": False, "detail": "osascript not found"}
    try:
        result = subprocess.run(
            [tool, "-e", "output volume of (get volume settings)"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10.0,
            check=True,
        )
        raw = (result.stdout or result.stderr or "").strip()
        volume = int(float(raw))
        return {"ok": True, "detail": "queried", "volume": volume}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc)}


def ensure_macos_output_volume(volume: int = 100) -> dict[str, Any]:
    tool = find_osascript()
    if tool is None:
        return {"ok": False, "detail": "osascript not found", "target_volume": int(volume)}
    try:
        result = subprocess.run(
            [tool, "-e", f"set volume output volume {int(volume)}"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10.0,
            check=True,
        )
        detail = (result.stdout or result.stderr or "ok").strip()
        current = get_macos_output_volume()
        return {
            "ok": bool(current.get("ok")),
            "detail": detail,
            "target_volume": int(volume),
            "current_volume": current.get("volume"),
        }
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "target_volume": int(volume)}


def _run_capture(cmd: list[str], *, timeout_sec: float = 10.0, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=True, cwd=str(cwd) if cwd else None)


def ensure_adb_reverse(port: int) -> dict[str, Any]:
    adb = find_adb()
    if adb is None:
        return {"ok": False, "detail": "adb not found on PATH"}
    try:
        result = _run_capture([adb, "reverse", f"tcp:{int(port)}", f"tcp:{int(port)}"])
        detail = (result.stdout or result.stderr or "ok").strip()
        return {"ok": True, "detail": detail, "port": int(port), "adb": adb}
    except subprocess.CalledProcessError as exc:
        detail = (exc.stdout or exc.stderr or str(exc)).strip()
        return {"ok": False, "detail": detail, "port": int(port), "adb": adb}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "port": int(port), "adb": adb}


def is_http_health(url: str, path: str = "/api/health", timeout_sec: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}{path}", timeout=timeout_sec) as response:
            return response.status == 200
    except Exception:
        return False


def wait_for_http_health(url: str, path: str = "/api/health", timeout_sec: float = 30.0, poll_sec: float = 0.25) -> bool:
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        if is_http_health(url, path=path, timeout_sec=min(2.0, poll_sec * 4.0)):
            return True
        time.sleep(float(poll_sec))
    return False


def phone_metro_health_url() -> str:
    return "http://127.0.0.1:8081/status"


def is_phone_metro_healthy() -> bool:
    try:
        with urllib.request.urlopen(phone_metro_health_url(), timeout=1.5) as response:
            body = response.read().decode("utf-8").strip()
            return response.status == 200 and "packager-status:running" in body
    except Exception:
        return False


def build_phone_metro_start_command(*, clear_cache: bool = False) -> list[str]:
    nvm_dir = quote(str(Path.home() / ".nvm"))
    phone_app_dir = quote(str(PHONE_APP_DIR))
    start_args = "npm run start -- --clear" if clear_cache else "npm run start"
    script = (
        "set -euo pipefail; "
        f'export NVM_DIR={nvm_dir}; '
        'if [ -s "$NVM_DIR/nvm.sh" ]; then . "$NVM_DIR/nvm.sh"; else echo "nvm not found" >&2; exit 1; fi; '
        f"cd {phone_app_dir}; "
        "nvm use >/dev/null; "
        "node -v; "
        f"{start_args}"
    )
    return ["/bin/bash", "-lc", script]


def start_phone_metro(*, log_path: Path, clear_cache: bool = False) -> subprocess.Popen[str] | None:
    cmd = build_phone_metro_start_command(clear_cache=clear_cache)
    log_handle = open(log_path, "a", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=str(PHONE_APP_DIR),
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    setattr(process, "_log_handle", log_handle)
    return process


def launch_phone_app(adb: str) -> dict[str, Any]:
    try:
        result = _run_capture(
            [
                adb,
                "shell",
                "am",
                "start",
                "-a",
                "android.intent.action.VIEW",
                "-d",
                PHONE_APP_DEV_URL,
            ]
        )
        detail = (result.stdout or result.stderr or "ok").strip()
        return {"ok": True, "detail": detail, "dev_url": PHONE_APP_DEV_URL}
    except subprocess.CalledProcessError as exc:
        detail = (exc.stdout or exc.stderr or str(exc)).strip()
        return {"ok": False, "detail": detail, "dev_url": PHONE_APP_DEV_URL}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "dev_url": PHONE_APP_DEV_URL}


def force_stop_phone_app(adb: str, package_name: str = "com.anonymous.phonenoisesource") -> dict[str, Any]:
    try:
        result = _run_capture([adb, "shell", "am", "force-stop", package_name])
        detail = (result.stdout or result.stderr or "ok").strip()
        return {"ok": True, "detail": detail, "package": package_name}
    except subprocess.CalledProcessError as exc:
        detail = (exc.stdout or exc.stderr or str(exc)).strip()
        return {"ok": False, "detail": detail, "package": package_name}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "package": package_name}


def ensure_phone_mic_meter(server_url: str, enabled: bool = True) -> dict[str, Any]:
    try:
        from src.phone_noise_lab import build_mic_meter_command, post_phone_command
    except ModuleNotFoundError as exc:  # pragma: no cover - defensive setup path
        raise RuntimeError(
            "phone setup requires the repo virtualenv with Python dependencies installed; "
            "run with .venv/bin/python or activate .venv first"
        ) from exc

    try:
        response = post_phone_command(server_url, build_mic_meter_command(enabled))
        return {"ok": True, "detail": "mic meter command sent", "response": response}
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "enabled": bool(enabled)}


def set_phone_media_volume(
    server_url: str,
    *,
    steps_from_min: int,
    settle_ms: int = 100,
    timeout_sec: float = 10.0,
    poll_sec: float = 0.25,
) -> dict[str, Any]:
    try:
        from src.phone_noise_lab import build_media_volume_command, fetch_phone_heartbeat, post_phone_command
    except ModuleNotFoundError as exc:  # pragma: no cover - defensive setup path
        raise RuntimeError(
            "phone setup requires the repo virtualenv with Python dependencies installed; "
            "run with .venv/bin/python or activate .venv first"
        ) from exc

    command = build_media_volume_command(steps_from_min, settle_ms=settle_ms)
    response = post_phone_command(server_url, command)
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, Any] | None = None
    while time.time() < deadline:
        heartbeat = fetch_phone_heartbeat(server_url, timeout_sec=min(2.0, max(0.5, float(poll_sec) * 2.0)))
        status = heartbeat if isinstance(heartbeat, dict) else {}
        media_volume = status.get("media_volume") if isinstance(status, dict) else None
        if isinstance(media_volume, dict):
            last_status = media_volume
            if media_volume.get("command_id") == command["command_id"]:
                return {
                    "ok": bool(media_volume.get("ok")),
                    "detail": media_volume.get("detail"),
                    "command": command,
                    "response": response,
                    "heartbeat": status,
                    "media_volume": media_volume,
                }
        time.sleep(float(poll_sec))

    return {
        "ok": False,
        "detail": "timed out waiting for phone to confirm media volume",
        "command": command,
        "response": response,
        "media_volume": last_status,
    }


def run_setup_preflight(server_url: str, adb_reverse_port: int = 8765) -> dict[str, Any]:
    result = run_phone_lab_preflight(server_url=server_url, adb_reverse_port=adb_reverse_port)
    return {
        "ok": bool(result.ok),
        "adb_path": result.adb_path,
        "server_url": result.server_url,
        "checks": [
            {
                "name": check.name,
                "ok": bool(check.ok),
                "detail": check.detail,
            }
            for check in result.checks
        ],
    }
