#!/usr/bin/env python3
"""Say what limited a saved run and what to try next. Makes no sound.

    ./.venv/bin/python scripts/review_run.py                          # the latest run
    ./.venv/bin/python scripts/review_run.py runs/sessions/<folder>

`main` finds the run, rebuilds its room on the practice desk (about half a minute) and prints the review,
which it also saves as `review.txt` in the run's folder. See noise_cancelling/practice/review.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.first_run.session_log import SESSIONS  # noqa: E402
from noise_cancelling.practice.from_run import read_run  # noqa: E402
from noise_cancelling.practice.review import review  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--seeds", type=int, default=3, help="practice runs per variant; fewer is faster")
    args = parser.parse_args(argv)
    folder = args.folder or max((f for f in SESSIONS.glob("*") if (f / "events.jsonl").exists()), default=None)
    if folder is None or not (folder / "events.jsonl").exists():
        print(f"no saved run in {folder or SESSIONS}")
        return 1
    said = review(read_run(folder), args.seeds)
    print(said)
    (folder / "review.txt").write_text(said + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
