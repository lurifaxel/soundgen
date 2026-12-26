"""Get the phone ready, then become first_run.py with the options given.

With `scripts/web_phone.py` running, the phone is its Wi-Fi web page and there is nothing to set up.
Otherwise the phone is set up over USB, as live_run.py does.

live_run.py starts first_run.py as a child of its own, which a Stop could not end cleanly. Here
the process turns into the run, so the window's Stop reaches it just as Ctrl-C would.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from noise_cancelling.paths import APP_ROOT

sys.path.insert(0, str(APP_ROOT / "scripts"))

import live_run  # noqa: E402

SERVER = "http://127.0.0.1:8765"  # where either phone server listens
SILENT_AFTER_SEC = 5.0  # the web page reports every second
CABLE_FREE = "Without the cable, start scripts/web_phone.py first."


def web_phone_problem(state: dict | None) -> str | None:
    """None without the Wi-Fi phone server, "" when its page is sending, else what to do."""
    if not state or Path(state.get("run_dir_path", "")).name != "web_phone":
        return None
    status = state.get("phone_client_status", {})
    seen = status.get("updated_utc")
    age = (datetime.now(UTC) - datetime.fromisoformat(seen)).total_seconds() if seen else SILENT_AFTER_SEC + 1
    if age <= SILENT_AFTER_SEC and status.get("mic_meter", {}).get("is_streaming"):
        return ""
    return ("web_phone.py is running but the phone is not sending. Open its address on the phone, tap "
            "Start the microphone and keep the screen on.")


def server_state() -> dict | None:
    try:
        with urllib.request.urlopen(f"{SERVER}/api/state", timeout=2) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def main(options: list[str]) -> int:
    if "--rehearse" not in options:
        live_run.update()
        live_run.install(camera="--no-camera" not in options)
        problem = web_phone_problem(server_state())
        if problem is None:
            problem = live_run.set_up_phone(live_run.value_of(options, "--speakers"))
            problem = f"{problem} {CABLE_FREE}" if problem else ""
        if problem:
            return live_run.stop(problem)
    os.execv(sys.executable, [sys.executable, str(APP_ROOT / "scripts" / "first_run.py"), *options])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
