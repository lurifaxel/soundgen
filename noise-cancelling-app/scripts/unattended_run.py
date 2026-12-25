#!/usr/bin/env python3
"""Real tests that need nobody: the phone lies where one ear would be, and runs follow each other.

    python3 scripts/unattended_run.py                 # all the tests, the most useful first
    python3 scripts/unattended_run.py --only repeat   # one of them
    python3 scripts/unattended_run.py --list

`main` gets the code and the phone ready as `live_run.py` does, runs `first_run.py --one-ear` for each
test, and writes what came of them to `runs/unattended/<time>.txt`. It stops the series by itself if the
setup does not pass, after a runaway, or after two runs in a row that did not finish. Ctrl+C stops it.
Every run keeps the Mac at volume 40 at most, with the usual cap and runaway stop, and records the room.
"""

from __future__ import annotations  # also started by whatever python3 the Mac has

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_run  # noqa: E402

APP = live_run.APP
# name, what it teaches, and the first_run.py options of each of its runs: the most useful first
TESTS = (
    ("repeat", "the room's hum, three times: how much one run differs from the next (about 7 min)",
     [["--max-tones", "1", "--checks", "2"]] * 3),
    ("last", "one run cancelling for 10 minutes: does the reduction last, and does the sound stall (12 min)",
     [["--max-tones", "1", "--checks", "14", "--hold-sec", "30"]]),
    ("pitch", "tones the Mac plays itself, 150 to 600 Hz: how strong the speakers are by pitch (10 min, audible)",
     [["--mac-tone", str(hz)] for hz in (150, 200, 300, 400, 600)]),
)
FAILURES_IN_A_ROW = 2
BATTERY_FLOOR = 20  # percent: an unplugged Mac stops here


def main(argv: list[str] | None = None) -> int:
    words = sys.argv[1:] if argv is None else argv
    args = parse_args(words)
    if args.list:
        print("\n".join(f"{name:8}{what}" for name, what, _ in TESTS))
        return 0
    if not live_run.VENV_PYTHON.exists():
        return live_run.stop("There is no .venv here yet. Do the steps under 'Once' in docs/runbook.md first.")
    if not args.rehearse:
        if not os.environ.get(live_run.UPDATED):
            live_run.update()
            os.environ[live_run.UPDATED] = "1"
            os.execv(live_run.VENV_PYTHON, [str(live_run.VENV_PYTHON), str(Path(__file__).resolve()), *words])
        live_run.install(camera=False)
        problem = live_run.set_up_phone()
        if problem:
            return live_run.stop(problem)
        stay_awake()
    return run_series(args)


def parse_args(words: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", choices=[name for name, _, _ in TESTS], help="just this test")
    parser.add_argument("--list", action="store_true", help="show the tests in order")
    parser.add_argument("--rehearse", action="store_true", help="made-up room: no hardware, no sound")
    parser.add_argument("--sessions", type=Path, default=APP / "runs" / "sessions")
    parser.add_argument("--out", type=Path, default=APP / "runs" / "unattended")
    return parser.parse_args(words)


def stay_awake() -> None:
    """Keep the Mac from sleeping while this runs."""
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-dims", "-w", str(os.getpid())])


def run_series(args: argparse.Namespace) -> int:
    args.out.mkdir(parents=True, exist_ok=True)
    table = args.out / time.strftime("%Y%m%d-%H%M%S.txt", time.gmtime())
    failed = 0
    for name, options in chosen(args.only):
        left = battery_left()
        if left is not None and left < BATTERY_FLOOR:
            return live_run.stop(f"the series ends here: the Mac is on battery with {left}% left. "
                                 f"What was done is in {table}")
        line, finished, runaway = one_run(args, name, options)
        with table.open("a", encoding="utf-8") as out:
            out.write(line + "\n")
        failed = 0 if finished else failed + 1
        if runaway or failed >= FAILURES_IN_A_ROW:
            why = "a runaway" if runaway else f"{failed} runs in a row did not finish"
            return live_run.stop(f"the series ends here, after {why}. What was done is in {table}")
    print(f"\nall done, the results are in {table}", flush=True)
    return 0


def battery_left() -> int | None:
    """Percent left when the Mac runs on its battery, or None on the cable or where it cannot be asked."""
    if not shutil.which("pmset"):
        return None
    said = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, check=False).stdout
    percent = re.search(r"(\d+)%", said)
    return int(percent[1]) if percent and "'Battery Power'" in said else None


def chosen(only: list[str] | None) -> Iterator[tuple[str, list[str]]]:
    """Every run asked for, saying what a test is for before its first."""
    for name, what, runs in TESTS:
        if only and name not in only:
            continue
        print(f"\n== {name}: {what}", flush=True)
        for options in runs:
            yield name, options


def one_run(args: argparse.Namespace, name: str, options: list[str]) -> tuple[str, bool, bool]:
    """One run: its line for the table, whether it finished, and whether it ran away."""
    started = time.time()
    extra = ["--rehearse"] if args.rehearse else []
    subprocess.run([str(live_run.VENV_PYTHON), str(APP / "scripts" / "first_run.py"), "--one-ear",
                    "--sessions", str(args.sessions), *extra, *options], cwd=APP, stdin=subprocess.DEVNULL,
                   check=False)
    new = [f for f in args.sessions.glob("*/report.json") if f.stat().st_mtime >= started - 1]
    if not new:
        return f"{name} {' '.join(options)}: nothing was saved", False, False
    report_path = max(new, key=lambda f: f.stat().st_mtime)
    return line_for(name, options, report_path)


def line_for(name: str, options: list[str], report_path: Path) -> tuple[str, bool, bool]:
    report = json.loads(report_path.read_text())
    stopped = report.get("stopped", "")
    levels = " ".join(f"{check['reduction_db']:.1f}" for check in report.get("ears", [])) or "-"
    events = (report_path.parent / "events.jsonl")
    runaway = events.exists() and '"runaway"' in events.read_text(encoding="utf-8")
    line = (f"{name} {' '.join(options)}: dB at the phone {levels}; recoveries {len(report.get('recoveries', []))}; "
            f"{'stopped: ' + stopped if stopped else 'finished'}; {report_path.parent}")
    return line, not stopped and "ears" in report, runaway


if __name__ == "__main__":
    raise SystemExit(main())
