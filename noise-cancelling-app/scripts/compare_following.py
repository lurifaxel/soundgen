"""The one real test of continuous following: the same hum with and without it. Start at `main`.

    python scripts/compare_following.py

Play `sounds/machine-hum-120Hz.wav` on the other Mac, prop the phone where an ear would be, start the phone server
as usual and run this. It runs `live_cancel.py --ears --unattended` four times (without, with, with, without, so a
noise or desk that changes counts for neither), each measuring anew and checking the gain at the phone by switching
the anti-tones on and off. Nobody needs to be there. About 7 minutes. Further arguments go to `live_cancel.py`.
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = ((), ("--continuous",), ("--continuous",), ())
SECONDS = "60"  # of cancelling before the second check


def one_run(options: tuple[str, ...], more: list[str], root: Path = ROOT) -> dict:
    """Run `live_cancel.py` once: each check's dB quieter at the phone, and how the noise was followed."""
    before = set((root / "runs" / "live-ears").glob("*/report.json"))
    command = [sys.executable, str(root / "scripts" / "live_cancel.py"), "--ears", "--unattended", SECONDS]
    subprocess.run([*command, *options, *more], check=False)
    new = set((root / "runs" / "live-ears").glob("*/report.json")) - before
    if not new:
        return {"checks_db": [], "followed": "", "report": ""}
    report = max(new)
    history = json.loads(report.read_text())["history"]
    continuous = any("continuous" in e.get("silenced", ()) for e in history if e["kind"] == "following")
    return {"checks_db": [round(e["reduction_db"], 1) for e in history if e["kind"] == "check"],
            "followed": "continuously" if continuous else "as today", "report": str(report.parent.name)}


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


def main(argv: list[str] | None = None, run: Callable[[tuple, list], dict] = one_run) -> None:
    more = sys.argv[1:] if argv is None else argv
    runs = [("with" if options else "without", run(options, more)) for options in ORDER]
    print("\n".join(summary(runs)), flush=True)


if __name__ == "__main__":
    main()
