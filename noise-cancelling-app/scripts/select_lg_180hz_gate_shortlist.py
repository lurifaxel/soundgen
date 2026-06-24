#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from audit_lg_180hz_hardware_calibrated_gate import summarize_artifact


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Select a single promotable LG 180 Hz summary using the calibrated gate"
    )
    p.add_argument("summary_json", nargs="+", type=Path)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    artifacts = [summarize_artifact(path) for path in args.summary_json]
    promotable = [artifact for artifact in artifacts if not artifact["reject_reasons"]]
    selected = promotable[0] if len(promotable) == 1 else None
    payload = {
        "artifact_count": len(artifacts),
        "promotable_count": len(promotable),
        "selected": selected,
        "artifacts": artifacts,
    }
    print(json.dumps(payload, indent=2))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
