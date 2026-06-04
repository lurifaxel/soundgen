#!/usr/bin/env python3
"""Reload the phone testbed with a clean Metro cache and deterministic prep."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"


def main() -> int:
    cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--clear-phone-metro-cache",
        *sys.argv[1:],
    ]
    result = subprocess.run(cmd)
    return int(result.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
