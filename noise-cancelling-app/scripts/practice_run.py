"""Run first_run.py from start to finish on a practice desk, and report how each scenario went.

    python scripts/practice_run.py                  # every scenario
    python scripts/practice_run.py baseline fan     # some

No hardware, no sound, and no waiting: time is made up. The noise comes from the recordings in
`runs/reference_sounds/` when they are there. Each scenario leaves its screen, report and events
in `--out`.
"""

from __future__ import annotations

import argparse
import multiprocessing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.practice.run import REFERENCES, as_table, run_scenario  # noqa: E402
from noise_cancelling.practice.scenarios import SCENARIOS  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenarios", nargs="*", metavar="scenario", help=f"of: {', '.join(SCENARIOS)}")
    parser.add_argument("--out", type=Path, default=Path("runs/practice"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--references", type=Path, default=REFERENCES)
    args = parser.parse_args()
    names = args.scenarios or list(SCENARIOS)
    if unknown := set(names) - set(SCENARIOS):
        parser.error(f"unknown scenarios: {', '.join(sorted(unknown))}")
    # A fresh process each: a run replaces the clock and the hardware.
    with multiprocessing.get_context("spawn").Pool(args.jobs, maxtasksperchild=1) as pool:
        waiting = [pool.apply_async(run_scenario, (name, args.out),
                                    {"seed": args.seed, "references": args.references}) for name in names]
        results = [one.get(timeout=900) for one in waiting]
    print(as_table(results))


if __name__ == "__main__":
    main()
