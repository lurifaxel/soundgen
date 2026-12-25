"""Get the phone ready as live_run.py does, then become first_run.py with the options given.

live_run.py starts first_run.py as a child of its own, which a Stop could not end cleanly. Here
the process turns into the run, so the window's Stop reaches it just as Ctrl-C would.
"""

from __future__ import annotations

import os
import sys

from noise_cancelling.paths import APP_ROOT

sys.path.insert(0, str(APP_ROOT / "scripts"))

import live_run  # noqa: E402


def main(options: list[str]) -> int:
    if "--rehearse" not in options:
        live_run.update()
        live_run.install(camera="--no-camera" not in options)
        problem = live_run.set_up_phone()
        if problem:
            return live_run.stop(problem)
    os.execv(sys.executable, [sys.executable, str(APP_ROOT / "scripts" / "first_run.py"), *options])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
