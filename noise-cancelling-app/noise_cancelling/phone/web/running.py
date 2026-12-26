"""What to do about a phone server that already runs, before `web_phone.py` starts one. Start at `take_over`.

A second start used to stop whatever held the port, and with it the server a run was recording through.
"""

from __future__ import annotations

import json
import socket
import time
import urllib.request
from pathlib import Path

from noise_cancelling.paths import APP_ROOT

BUSY_SEC = 60.0  # a command to the phone this recently means that a run is on


def take_over(run_dir: Path, *, port: int = 8765, page_port: int = 8443, restart: bool = False) -> str | None:
    """None to go on and start a server. Otherwise what to tell the user instead."""
    state = _state(port)
    if state is None or restart:
        return None
    theirs = Path(state.get("run_dir_path", ""))
    theirs = theirs if theirs.is_absolute() else APP_ROOT / theirs
    if theirs.resolve() == run_dir.resolve() and _listening(page_port):
        saved = run_dir / "address.txt"
        where = saved.read_text().strip() if saved.exists() else "the address in the terminal that started it"
        return f"It is already running, and is left as it is. On the phone:\n\n    {where}\n"
    log = theirs / str(state.get("command_log_file", ""))
    if log.is_file() and time.time() - log.stat().st_mtime < BUSY_SEC:
        return (f"Another phone server is running ({theirs}) and a run is using it, so it is left alone. "
                "Try again when the run is over, or add --restart to stop it now.")
    return None


def remember(run_dir: Path, address: str) -> None:
    """Keep the address, which holds the key, for a later start to show. `runs/` is not in git."""
    saved = run_dir / "address.txt"
    saved.touch(mode=0o600)
    saved.write_text(address + "\n")


def _state(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=3) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def _listening(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except OSError:
        return False
