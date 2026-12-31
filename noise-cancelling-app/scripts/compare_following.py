"""The one real test of continuous following: the same hum with and without it. Start at `main`.

    python scripts/compare_following.py          # about 4 minutes
    python scripts/compare_following.py --twice  # and again the other way round

Play `sounds/machine-hum-120Hz.wav` on the other Mac, prop the phone where an ear would be, start the phone server
as usual and run this. It runs `live_cancel.py --ears --unattended` without and with, each measuring anew and
checking the gain once by switching the anti-tones on and off. Figures are dB quieter at the phone: over the whole
check, with the anti-tone steady (not ramping or silenced), and tone by tone while its own was steady. `--twice`
runs both again in the other order, so that a noise or desk that changes counts for neither. Nobody needs to be
there. Further arguments go to `live_cancel.py`.
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = (("--no-continuous",), ("--continuous",))
SECONDS = "10"  # asked for by `--unattended`; with `--one-check` the check comes at once


def one_run(options: tuple[str, ...], more: list[str], root: Path = ROOT) -> dict:
    """Run `live_cancel.py` once: each check's dB quieter at the phone, and how the noise was followed."""
    before = set((root / "runs" / "live-ears").glob("*/report.json"))
    command = [sys.executable, str(root / "scripts" / "live_cancel.py"), "--ears", "--unattended", SECONDS]
    said = shown([*command, "--one-check", *options, *more])
    new = set((root / "runs" / "live-ears").glob("*/report.json")) - before
    if not new:
        return {"checks_db": [], "steady_db": [], "tones_db": [], "followed": "", "report": ""}
    report = max(new)
    history = json.loads(report.read_text())["history"]
    continuous = "following continuously:" in said  # the log misses it where the check comes at once
    checks = [e for e in history if e["kind"] == "check"]
    pitches = next((e["frequencies_hz"] for e in reversed(history) if e["kind"] == "measured"), [])
    tones = checks[-1]["tones_db"] if checks else []
    return {"checks_db": [round(e["reduction_db"], 1) for e in checks],
            "steady_db": [round(e["steady_db"], 1) for e in checks if e["steady_db"] is not None],
            "tones_db": [(round(hz), db if db is None else round(db, 1))
                         for hz, db in zip(pitches, tones, strict=False)],
            "followed": "continuously" if continuous else "as today", "report": str(report.parent.name)}


def shown(command: list[str]) -> str:
    """Run it, showing what it says as it goes, and hand that back."""
    lines = []
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
        for line in process.stdout:
            print(line, end="", flush=True)
            lines.append(line)
    return "".join(lines)


def middle(found: list[float]) -> str:
    return f"{statistics.median(found):.1f}" if found else "-"


def summary(runs: list[tuple[str, dict]]) -> list[str]:
    """One line per run, then the middle of each way's figures, or why the two cannot be compared."""
    lines = [f"{way:<10} followed {run['followed'] or '-':<13} dB quieter {run['checks_db']} steady "
             f"{run['steady_db']}  per tone " + (", ".join(f"{hz} Hz {'silent' if db is None else db}"
                                                          for hz, db in run["tones_db"]) or "-")
             + f"  {run['report']}" for way, run in runs]
    for way in ("without", "with"):
        found = [db for name, run in runs if name == way for db in run["checks_db"]]
        steady = [db for name, run in runs if name == way for db in run["steady_db"]]
        lines.append(f"{way}: " + (f"{middle(found)} dB over the whole check, {middle(steady)} with the anti-tone "
                                   f"steady (middle of {len(found)} checks)" if found else "no check"))
    if not any(run["followed"] == "continuously" for _, run in runs):
        lines.append("continuous following never ran, so this compares nothing: move the MacBook nearer the noise")
    return lines


def main(argv: list[str] | None = None, run: Callable[[tuple, list], dict] = one_run) -> None:
    more = list(sys.argv[1:] if argv is None else argv)
    order = ORDER
    if "--twice" in more:
        more.remove("--twice")
        order = (*ORDER, *reversed(ORDER))
    runs = [("with" if options == ORDER[1] else "without", run(options, more)) for options in order]
    print("\n".join(summary(runs)), flush=True)


if __name__ == "__main__":
    main()
