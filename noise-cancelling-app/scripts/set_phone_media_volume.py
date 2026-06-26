#!/usr/bin/env python3
"""Set the phone's media volume to a repeatable step count from minimum."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_lab_setup import set_phone_media_volume, wait_for_http_health


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--steps-from-min", type=int, required=True)
    parser.add_argument("--settle-ms", type=int, default=100)
    parser.add_argument("--timeout-sec", type=float, default=10.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not wait_for_http_health(args.server_url, path="/api/health", timeout_sec=args.timeout_sec, poll_sec=args.poll_sec):
        print(json.dumps({"ok": False, "detail": "phone server did not become healthy"}, indent=2), flush=True)
        return 1

    result = set_phone_media_volume(
        args.server_url,
        steps_from_min=args.steps_from_min,
        settle_ms=args.settle_ms,
        timeout_sec=args.timeout_sec,
        poll_sec=args.poll_sec,
    )
    print(json.dumps(result, indent=2), flush=True)

    if not bool(result.get("ok")):
        return 1
    if result.get("final_volume") != result.get("target_volume"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
