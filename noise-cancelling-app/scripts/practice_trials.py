"""Run the plain first run and the quick mode many times on practice desks that differ, and count.

    python scripts/practice_trials.py --runs 100

See `noise_cancelling/practice/trials.py` for what varies. Each trial leaves its screen and report in `--out`.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.practice.run import REFERENCES  # noqa: E402
from noise_cancelling.practice.trials import GOAL_DB, MODES, run_trial  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--out", type=Path, default=Path("runs/practice_trials"))
    parser.add_argument("--modes", nargs="+", choices=list(MODES), default=list(MODES))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--references", type=Path, default=REFERENCES)
    args = parser.parse_args()
    wanted = [(mode, seed, args.out, args.references) for mode in args.modes for seed in range(1, args.runs + 1)]
    with multiprocessing.get_context("spawn").Pool(args.jobs, maxtasksperchild=1) as pool:
        results = pool.starmap(run_trial, wanted, chunksize=1)  # a process each: a trial changes the module
    (args.out / "trials.json").write_text(json.dumps(results, indent=1))
    for mode in args.modes:
        mine = [r for r in results if r["mode"] == mode]
        print(f"{mode}: reached cancelling {sum(r['reached_cancelling'] for r in mine)}/{len(mine)}, "
              f"{GOAL_DB:.0f} dB at both ears {sum(r['success'] for r in mine)}/{len(mine)}")


if __name__ == "__main__":
    main()
