"""The phone's page for user mode: start its server, and say when the phone is there. Start at `start_server`."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.window.start import web_phone_problem

RUN_DIR = APP_ROOT / "runs" / "web_phone"
URL = "http://127.0.0.1:8765"
START_SEC = 20.0


def start_server(log: Path, url: str = URL) -> subprocess.Popen:
    """`scripts/web_phone.py` in the background. It leaves one that already runs as it is, and ends."""
    if server_state(url) is None:
        (RUN_DIR / "address.txt").unlink(missing_ok=True)  # an earlier start's: the new one has another key
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w") as out:
        return subprocess.Popen([sys.executable, str(APP_ROOT / "scripts" / "web_phone.py")], cwd=APP_ROOT,
                                stdout=out, stderr=subprocess.STDOUT)


def server_state(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(f"{url}/api/state", timeout=2) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def wait_for_server(url: str, seconds: float = START_SEC) -> None:
    deadline = time.monotonic() + seconds
    while server_state(url) is None:
        if time.monotonic() > deadline:
            raise RuntimeError("the server for the phone did not start. See runs/user/phone_server.log.")
        time.sleep(0.2)


def phone_ready(url: str) -> bool:
    """Whether a phone is sending. With the USB phone app's server it was set up by hand."""
    state = server_state(url)
    return state is not None and not web_phone_problem(state)


def address(seconds: float = START_SEC) -> str:
    """What the phone opens. The server writes it down as it starts."""
    saved = RUN_DIR / "address.txt"
    deadline = time.monotonic() + seconds
    while not (saved.exists() and saved.read_text().strip()):
        if time.monotonic() > deadline:
            raise RuntimeError("the server for the phone gave no address. See runs/user/phone_server.log.")
        time.sleep(0.2)
    return saved.read_text().strip()
