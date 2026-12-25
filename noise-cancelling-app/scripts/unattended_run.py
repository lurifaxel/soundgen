#!/usr/bin/env python3
"""Real tests that need nobody: the phone lies where one ear would be, and runs follow each other.

    python3 scripts/unattended_run.py                 # all the tests, the most useful first
    python3 scripts/unattended_run.py --only repeat   # one of them
    python3 scripts/unattended_run.py --list

`main` gets the code and the phone ready as `live_run.py` does, runs `first_run.py --one-ear` for each
test, and writes what came of them to `runs/unattended/<time>.txt`. It stops the series by itself if the
setup does not pass, after a runaway, on a low battery, or after two tests in a row that did not finish.
A test is given up after two failed runs. With no steady tone in the room, only the tests that need
none run. Ctrl+C stops it.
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
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_run  # noqa: E402

APP = live_run.APP
# name, what it teaches, when it runs, and the first_run.py options of each of its runs: the most useful
# first. "outside" needs a tone in the room that the Mac does not play, "quiet" runs only without one.
TESTS = (
    ("repeat", "the room's tone, three times: how much one run differs from the next (about 7 min)", "outside",
     [["--max-tones", "1", "--checks", "2"]] * 3),
    ("last", "one run cancelling for 10 minutes: does the reduction last, and does the sound stall (12 min)",
     "outside", [["--max-tones", "1", "--checks", "14", "--hold-sec", "30"]]),
    ("pitch", "tones the Mac plays itself, 150 to 600 Hz: how strong the speakers are by pitch (10 min, audible)",
     "always", [["--max-tones", "1", "--mac-tone", str(hz)] for hz in (150, 200, 300, 400, 600)]),
    ("stalls", "no tone in the room, so 10 minutes on a tone the Mac plays: how often the sound stalls", "quiet",
     [["--max-tones", "1", "--mac-tone", "200", "--checks", "14", "--hold-sec", "30"]]),
)
FAILURES_IN_A_ROW = 2  # runs of one test before it is given up, and tests before the series is
BATTERY_FLOOR = 20  # percent: an unplugged Mac stops here
NOTHING_HEARD = "listening for the noise failed"
TOO_NEAR_HZ = 10.0  # a tone of the Mac's this near the room's would beat with it


def main(argv: list[str] | None = None) -> int:
    words = sys.argv[1:] if argv is None else argv
    args = parse_args(words)
    if args.list:
        print("\n".join(f"{name:8}{what}" for name, what, _, _ in TESTS))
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
    parser.add_argument("--only", action="append", choices=[test[0] for test in TESTS], help="just this test")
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
    series = Series(args, args.out / time.strftime("%Y%m%d-%H%M%S.txt", time.gmtime()))
    given_up = 0
    for name, what, when, runs in TESTS:
        if (args.only and name not in args.only) or not series.wanted(when):
            continue
        print(f"\n== {name}: {what}", flush=True)
        why, finished = series.test(name, runs)
        if why:
            return live_run.stop(f"the series ends here: {why}. What was done is in {series.table}")
        given_up = 0 if finished or series.quiet and when == "outside" else given_up + 1
        if given_up >= FAILURES_IN_A_ROW:
            return live_run.stop(f"the series ends here: {given_up} tests in a row did not finish. "
                                 f"What was done is in {series.table}")
    print(f"\nall done, the results are in {series.table}", flush=True)
    return 0


class Series:
    """What the runs so far have shown of the room."""

    def __init__(self, args: argparse.Namespace, table: Path) -> None:
        self.args, self.table = args, table
        self.quiet = False  # no tone in the room
        self.room_hz: float | None = None

    def wanted(self, when: str) -> bool:
        if when == "quiet":
            return self.quiet or bool(self.args.only)
        return not (when == "outside" and self.quiet)

    def test(self, name: str, runs: list[list[str]]) -> tuple[str, bool]:
        """Its runs: why the whole series must end ("" if it need not), and whether any run finished."""
        failed, any_finished = 0, False
        for options in runs:
            left = battery_left()
            if left is not None and left < BATTERY_FLOOR:
                return f"the Mac is on battery with {left}% left", any_finished
            line, finished, runaway = one_run(self.args, name, self.away_from_the_room(options))
            with self.table.open("a", encoding="utf-8") as out:
                out.write(line + "\n")
            if runaway:
                return "a run ran away", any_finished
            self.learn(name, line)
            if self.quiet and name in ("repeat", "last"):
                return "", any_finished
            failed, any_finished = 0 if finished else failed + 1, any_finished or finished
            if failed >= FAILURES_IN_A_ROW:
                break
        return "", any_finished

    def learn(self, name: str, line: str) -> None:
        if name not in ("repeat", "last"):
            return
        if NOTHING_HEARD in line:
            print("no steady tone in the room: going on with the tests that need none", flush=True)
            self.quiet = True
        heard = re.search(r"; room ([\d.]+) Hz", line)
        if heard:
            self.room_hz = float(heard[1])

    def away_from_the_room(self, options: list[str]) -> list[str]:
        """The same run, with the Mac's tone moved off the room's if they are close."""
        if "--mac-tone" not in options or self.room_hz is None:
            return options
        at = options.index("--mac-tone") + 1
        hz = float(options[at])
        if abs(hz - self.room_hz) >= TOO_NEAR_HZ:
            return options
        return [*options[:at], f"{self.room_hz + 1.5 * TOO_NEAR_HZ:.0f}", *options[at + 1 :]]


def battery_left() -> int | None:
    """Percent left when the Mac runs on its battery, or None on the cable or where it cannot be asked."""
    if not shutil.which("pmset"):
        return None
    said = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, check=False).stdout
    percent = re.search(r"(\d+)%", said)
    return int(percent[1]) if percent and "'Battery Power'" in said else None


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
    heard = report.get("frequencies_hz") or []
    room = f"; room {heard[0]:.1f} Hz" if heard and "--mac-tone" not in options else ""
    line = (f"{name} {' '.join(options)}: dB at the phone {levels}; recoveries {len(report.get('recoveries', []))}; "
            f"{'stopped: ' + stopped if stopped else 'finished'}{room}; {report_path.parent}")
    return line, not stopped and "ears" in report, runaway


if __name__ == "__main__":
    raise SystemExit(main())
