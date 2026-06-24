#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lg_180hz_gate import screen_artifacts  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Audit saved LG 180 Hz promotion summaries with the hardware-calibrated gate"
    )
    p.add_argument("summary_json", nargs="+", type=Path)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    payload = screen_artifacts(list(args.summary_json))
    print(json.dumps(payload, indent=2))
    return 0 if payload["passes"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
