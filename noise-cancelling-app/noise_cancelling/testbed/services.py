"""Start and stop the two local services: the phone server and Metro (serves the app)."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from shlex import quote
from typing import Any

from noise_cancelling.paths import APP_ROOT, PHONE_APP_DIR, SERVER_SCRIPT

METRO_URL = "http://127.0.0.1:8081"


def wait_for_http_health(url: str, path: str = "/api/health", timeout_sec: float = 30.0,
                         poll_sec: float = 0.25) -> bool:
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        if _answers(f"{url.rstrip('/')}{path}", timeout_sec=min(2.0, poll_sec * 4.0)):
            return True
        time.sleep(float(poll_sec))
    return False


def server_saves_here(url: str) -> bool:
    """Whether the running phone server was started from this copy of the code.

    One left running from another copy saves the phone's recordings where a session does not look.
    """
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}/api/state", timeout=5) as response:
            run_dir = (APP_ROOT / json.loads(response.read())["run_dir_path"]).resolve()
    except (OSError, ValueError, KeyError):
        return False
    return run_dir.is_dir() and run_dir.is_relative_to(APP_ROOT.resolve())


def start_phone_server(run_dir: Path, host: str, port: int, public_base_url: str) -> subprocess.Popen[str]:
    cmd = [sys.executable, str(SERVER_SCRIPT), "--run-dir", str(run_dir), "--host", host, "--port", str(port),
           "--public-base-url", public_base_url]
    return _start_in_background(cmd, cwd=APP_ROOT, log_path=run_dir / "phone_server.log")


def phone_metro_health_url() -> str:
    return f"{METRO_URL}/status"


def is_phone_metro_healthy() -> bool:
    try:
        with urllib.request.urlopen(phone_metro_health_url(), timeout=1.5) as response:
            body = response.read().decode("utf-8").strip()
            return response.status == 200 and "packager-status:running" in body
    except Exception:
        return False


def start_phone_metro(*, log_path: Path, clear_cache: bool = False) -> subprocess.Popen[str]:
    start = "npm run start -- --clear" if clear_cache else "npm run start"
    script = (
        "set -euo pipefail; "
        f'export NVM_DIR={quote(str(Path.home() / ".nvm"))}; '
        'if [ -s "$NVM_DIR/nvm.sh" ]; then . "$NVM_DIR/nvm.sh"; else echo "nvm not found" >&2; exit 1; fi; '
        f"cd {quote(str(PHONE_APP_DIR))}; "
        "nvm use >/dev/null; "
        "node -v; "
        f"{start}"
    )
    return _start_in_background(["/bin/bash", "-lc", script], cwd=PHONE_APP_DIR, log_path=log_path)


def stop_processes_on_port(port: int, *, timeout_sec: float = 5.0) -> dict[str, Any]:
    """Stop whatever listens on a TCP port, so a service can be restarted."""
    pids = _listening_on(port)
    if not pids:
        return {"ok": True, "detail": "no server to stop", "port": int(port)}
    _signal_all(pids, signal.SIGTERM)
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        if not _listening_on(port):
            return {"ok": True, "detail": "stopped", "port": int(port), "pids": pids}
        time.sleep(0.1)
    _signal_all(pids, signal.SIGKILL)
    return {"ok": True, "detail": "killed after timeout", "port": int(port), "pids": pids}


def _listening_on(port: int) -> list[int]:
    try:
        probe = subprocess.run(["lsof", "-ti", f"tcp:{int(port)}"], capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("lsof is required to restart the phone server") from exc
    if probe.returncode not in {0, 1}:
        raise RuntimeError(f"lsof failed while checking tcp:{port}: {probe.stderr.strip() or probe.stdout.strip()}")
    return [int(line.strip()) for line in probe.stdout.splitlines() if line.strip().isdigit()]


def _signal_all(pids: list[int], signum: int) -> None:
    for pid in pids:
        try:
            os.kill(pid, signum)
        except ProcessLookupError:
            continue


def _start_in_background(cmd: list[str], *, cwd: Path, log_path: Path) -> subprocess.Popen[str]:
    log_handle = open(log_path, "a", encoding="utf-8")  # noqa: SIM115 - outlives this function
    process = subprocess.Popen(cmd, cwd=str(cwd), stdout=log_handle, stderr=subprocess.STDOUT, text=True,
                               start_new_session=True)
    process._log_handle = log_handle
    return process


def _answers(url: str, *, timeout_sec: float) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout_sec) as response:
            return response.status == 200
    except Exception:
        return False
