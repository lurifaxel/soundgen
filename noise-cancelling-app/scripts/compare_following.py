"""The one real test of continuous following: the same hum with and without it. Start at `main`.

    python scripts/compare_following.py

Play `sounds/machine-hum-120Hz.wav` on the other Mac, prop the phone where an ear would be, start the phone
server as usual and run this. It runs `live_cancel.py --ears --unattended` without and with, each measuring
anew and checking the gain once, at the phone by switching the anti-tones on and off. If the two are less than
`CLEAR_DB` apart, it runs them again the other way round, so a noise or desk that changes counts for neither.
Nobody needs to be there. About 3 minutes, 5 if unclear. Further arguments go to `live_cancel.py`.
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = ((), ("--continuous",))
AGAIN = (("--continuous",), ())
CLEAR_DB = 2.0  # a smaller difference between the two is measured once more
SECONDS = "10"  # of cancelling before the check, which goes on following while the anti-tones are on


def one_run(options: tuple[str, ...], more: list[str], root: Path = ROOT) -> dict:
    """Run `live_cancel.py` once: each check's dB quieter at the phone, and how the noise was followed."""
    before = set((root / "runs" / "live-ears").glob("*/report.json"))
    command = [sys.executable, str(root / "scripts" / "live_cancel.py"), "--ears", "--unattended", SECONDS]
    said = shown([*command, "--one-check", *options, *more])
    new = set((root / "runs" / "live-ears").glob("*/report.json")) - before
    if not new:
        return {"checks_db": [], "followed": "", "report": ""}
    report = max(new)
    history = json.loads(report.read_text())["history"]
    continuous = "following continuously:" in said  # the log misses it where the check comes at once
    return {"checks_db": [round(e["reduction_db"], 1) for e in history if e["kind"] == "check"],
            "followed": "continuously" if continuous else "as today", "report": str(report.parent.name)}


def shown(command: list[str]) -> str:
    """Run it, showing what it says as it goes, and hand that back."""
    lines = []
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
        for line in process.stdout:
            print(line, end="", flush=True)
            lines.append(line)
    return "".join(lines)


def summary(runs: list[tuple[str, dict]]) -> list[str]:
    """One line per run, then the middle of each way's checks, or why the two cannot be compared."""
    lines = [f"{way:<10} followed {run['followed'] or '-':<13} dB quieter {run['checks_db']}  {run['report']}"
             for way, run in runs]
    for way in ("without", "with"):
        found = [db for name, run in runs if name == way for db in run["checks_db"]]
        lines.append(f"{way}: " + (f"{statistics.median(found):.1f} dB (middle of {len(found)} checks)"
                                   if found else "no check"))
    if not any(run["followed"] == "continuously" for _, run in runs):
        lines.append("continuous following never ran, so this compares nothing: move the MacBook nearer the noise")
    return lines


def unclear(runs: list[tuple[str, dict]]) -> bool:
    """Both ways measured, continuous following ran, and they came out close."""
    found = {way: run["checks_db"] for way, run in runs}
    if not all(found.values()) or not any(run["followed"] == "continuously" for _, run in runs):
        return False  # running the same again would not help
    return abs(statistics.median(found["with"]) - statistics.median(found["without"])) < CLEAR_DB


def main(argv: list[str] | None = None, run: Callable[[tuple, list], dict] = one_run) -> None:
    more = sys.argv[1:] if argv is None else argv
    runs = [("with" if options else "without", run(options, more)) for options in ORDER]
    if unclear(runs):
        print("the two are close, so both are run once more", flush=True)
        runs += [("with" if options else "without", run(options, more)) for options in AGAIN]
    print("\n".join(summary(runs)), flush=True)


if __name__ == "__main__":
    main()
