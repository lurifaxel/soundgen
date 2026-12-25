#!/usr/bin/env python3
"""One command for a live run: update the code, get the phone ready, start first_run.py.

    python3 scripts/live_run.py                      # --no-camera --debug --max-tones 1
    python3 scripts/live_run.py --listen             # any first_run.py options, on top of those
    python3 scripts/live_run.py --speakers "External Headphones"    # wired speakers on the headphone jack

`main` pulls main (only a clean checkout on main), installs changed requirements, sets up the phone
with the Mac at volume 40, stops with a plain sentence if something is not ready, runs first_run.py,
says where the summary is and, with review_run.py, what limited the run and what to try next. It runs
itself again with the project's own Python.
"""

from __future__ import annotations  # also started by whatever python3 the Mac has

import hashlib
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
VENV_PYTHON = APP / ".venv" / "bin" / "python"
DEFAULT_OPTIONS = ["--no-camera", "--debug", "--max-tones", "1"]
VOLUME = 40
REVIEW_SEC = 150  # it takes under a minute; longer than this and it is given up
UPDATED = "LIVE_RUN_UPDATED"  # set once the code has been pulled, so that it is not pulled again
# What the setup says when it fails, and what to do about it.
ADVICE = (
    ("adb not found", "adb is not installed. Install the Android platform tools."),
    ("did not become foreground", "The phone app did not come to the front. Unlock the phone and keep it unlocked."),
    ("did not become ready", "The phone app did not answer. Unlock the phone and keep the app on screen."),
    ("Metro", "The phone app's development server did not start."),
    ("phone server did not", "The server for the phone did not start."),
)


def main(options: list[str]) -> int:
    if not VENV_PYTHON.exists():
        return stop("There is no .venv here yet. Do the steps under 'Once' in docs/runbook.md first.")
    rehearsal = "--rehearse" in options
    if not rehearsal and not os.environ.get(UPDATED):
        update()
        os.environ[UPDATED] = "1"
        os.execv(VENV_PYTHON, [str(VENV_PYTHON), str(Path(__file__).resolve()), *options])  # the new code
    options = with_defaults(options)
    if not rehearsal:
        install(camera="--no-camera" not in options)
        problem = set_up_phone(value_of(options, "--speakers"))
        if problem:
            return stop(problem)
    started = time.time()
    code = first_run(options)
    session = say_where(sessions_folder(options), started)
    if session:
        review(session)
    return code


def with_defaults(options: list[str]) -> list[str]:
    """The usual options, then yours, which win where both say something."""
    needs_camera = value_of(options, "--positions") not in (None, "1")
    return [*(word for word in DEFAULT_OPTIONS if not (needs_camera and word == "--no-camera")), *options]


def value_of(options: list[str], name: str) -> str | None:
    """What `name` is set to, the last time it is given."""
    value = None
    for i, word in enumerate(options):
        if word == name and i + 1 < len(options):
            value = options[i + 1]
        elif word.startswith(f"{name}="):
            value = word.split("=", 1)[1]
    return value


def first_run(options: list[str]) -> int:
    """Run it to its end. Ctrl-C reaches it too, and it is left to fall silent and save what it has."""
    child = subprocess.Popen([str(VENV_PYTHON), str(APP / "scripts" / "first_run.py"), *options], cwd=APP)
    try:
        return child.wait()
    except KeyboardInterrupt:
        try:
            return child.wait()
        except KeyboardInterrupt:  # pressed again: it is stuck
            child.kill()
            raise


def stop(problem: str) -> int:
    print(f"\nNot started: {problem}", flush=True)
    return 1


def update() -> None:
    """Pull main, when that cannot touch any work of yours."""
    branch = git("branch", "--show-current")
    if branch != "main":
        print(f"not updating the code: the checkout is on {branch or 'no branch'}, not main", flush=True)
    elif git("status", "--porcelain", "--untracked-files=no"):
        print("not updating the code: there are uncommitted changes", flush=True)
    elif subprocess.run(["git", "pull", "--ff-only", "--quiet"], cwd=APP, check=False).returncode:
        print("could not update the code, so running what is here", flush=True)


def git(*words: str) -> str:
    return subprocess.run(["git", *words], cwd=APP, capture_output=True, text=True, check=False).stdout.strip()


def install(camera: bool) -> None:
    """Install the requirements again only when the files have changed."""
    files = [APP / "requirements.txt", *([APP / "requirements-camera.txt"] if camera else [])]
    wanted = hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()
    stamp = APP / ".venv" / ("requirements-camera.sha" if camera else "requirements.sha")
    if stamp.exists() and stamp.read_text() == wanted:
        return
    print("installing changed requirements...", flush=True)
    asked = [word for f in files for word in ("-r", str(f))]
    if subprocess.run([str(VENV_PYTHON), "-m", "pip", "install", "--quiet", *asked], check=False).returncode:
        print("could not install them, so going on with what is installed", flush=True)
    else:
        stamp.write_text(wanted)


def set_up_phone(speakers: str | None = None) -> str:
    """Run the phone setup quietly. What is wrong, in a sentence, or "" when ready."""
    print("getting the phone ready (up to a minute)...", flush=True)
    output = ["--mac-output", speakers] if speakers else []  # or the setup switches to the MacBook's own
    done = subprocess.run([str(VENV_PYTHON), str(APP / "scripts" / "prepare_phone_testbed.py"),
                           "--mac-output-volume", str(VOLUME), *output],
                          cwd=APP, capture_output=True, text=True, check=False)
    if done.returncode == 0:
        return ""
    log = APP / "runs" / "live_run_setup.log"
    log.parent.mkdir(exist_ok=True)
    log.write_text(done.stdout + done.stderr)
    return f"{advice(done.stdout + done.stderr)} Then run this again. Details: {log}"


def advice(output: str) -> str:
    if "no authorized adb devices" in output or "no devices/emulators found" in output:
        return "The Mac does not see the phone. Connect it by USB and allow USB debugging on it."
    last = output.strip().splitlines()[-1] if output.strip() else ""
    for found, sentence in ADVICE:
        if found in last:
            return sentence
    return "The phone setup did not pass. Check that the phone is connected and unlocked."


def sessions_folder(options: list[str]) -> Path:
    given = value_of(options, "--sessions")
    return Path(given).resolve() if given else APP / "runs" / "sessions"


def say_where(sessions: Path, started: float) -> Path | None:
    """The folder of the run just made, if it got as far as a summary."""
    new = [f for f in sessions.glob("*/summary.txt") if f.stat().st_mtime >= started - 1]
    if not new:
        return None
    latest = max(new, key=lambda f: f.stat().st_mtime)
    print(f"\nthe summary is in {latest}", flush=True)
    return latest.parent


def review(session: Path) -> None:
    """Print what limited the run and what to try next. The run is over and saved, so nothing here may fail it."""
    again = f"./.venv/bin/python scripts/review_run.py '{session}'"
    print("\nlooking at what limited it (about a minute, no sound; Ctrl-C skips)...", flush=True)
    child = None
    try:
        # A group of its own, so that the practice runs it starts can be stopped along with it.
        child = subprocess.Popen([str(VENV_PYTHON), str(APP / "scripts" / "review_run.py"), str(session)], cwd=APP,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        said = child.communicate(timeout=REVIEW_SEC)[0]
        if child.returncode or "What limited it:" not in said:
            raise RuntimeError("the review failed")
        print(said[said.index("What limited it:"):].rstrip(), flush=True)
    except (Exception, KeyboardInterrupt):
        if child and child.poll() is None:
            os.killpg(child.pid, signal.SIGKILL)
        print(f"no review this time. To try again: {again}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
