#!/usr/bin/env python3
"""The app as a user would get it: opens a window that does the rest. See noise_cancelling/user_mode.

    ./.venv/bin/python scripts/quiet.py                # or double-click Quiet.command
    ./.venv/bin/python scripts/quiet.py --first-time   # as someone who never ran it

Before opening it pulls main, if the checkout is a clean main, and installs changed requirements.
"""

from __future__ import annotations  # also started by whatever python3 the Mac has

import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP / "scripts"))

import live_run  # noqa: E402


def main(options: list[str]) -> int:
    python = live_run.VENV_PYTHON
    if not python.exists():
        return live_run.stop("There is no .venv here yet. Do the steps under 'Once' in docs/runbook.md first.")
    live_run.update()
    live_run.install(camera="--no-camera" not in options)
    os.chdir(APP)
    os.execv(python, [str(python), "-m", "noise_cancelling.user_mode.window", *options])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
