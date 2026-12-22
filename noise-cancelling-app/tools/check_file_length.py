"""Fail if a source file is longer than a person wants to read. Tests are exempt."""

from __future__ import annotations

import sys
from pathlib import Path

LIMIT = 500
ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("noise_cancelling", "scripts", "tools")


def too_long() -> list[tuple[Path, int]]:
    files = (path for name in SOURCE_DIRS for path in sorted((ROOT / name).rglob("*.py")))
    lengths = ((path, len(path.read_text().splitlines())) for path in files)
    return [(path, lines) for path, lines in lengths if lines > LIMIT]


def main() -> int:
    offenders = too_long()
    for path, lines in offenders:
        print(f"{path.relative_to(ROOT)}: {lines} lines, the limit is {LIMIT}")
    return 1 if offenders else 0


if __name__ == "__main__":
    sys.exit(main())
