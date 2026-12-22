#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import build_mic_meter_command, build_stop_command


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Send a small control command to the phone noise lab server")
    p.add_argument("--server-url", default="http://127.0.0.1:8765")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--enable-mic-meter", action="store_true")
    group.add_argument("--disable-mic-meter", action="store_true")
    group.add_argument("--stop", action="store_true")
    return p.parse_args()


def post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10.0) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    args = parse_args()
    if args.enable_mic_meter:
        payload = build_mic_meter_command(True)
    elif args.disable_mic_meter:
        payload = build_mic_meter_command(False)
    else:
        payload = build_stop_command()
    response = post_json(args.server_url.rstrip("/") + "/api/command", payload)
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
