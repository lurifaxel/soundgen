#!/usr/bin/env python3
"""Run the LG default-source cancellation baseline as one bounded command."""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PREP_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"
AUTHORITY_SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=100)
    parser.add_argument("--output-dir", default="runs/lg_default_source_cancellation_baseline")
    return parser.parse_args()


def run_command(cmd: list[str], *, label: str) -> None:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def median_or_none(values: list[float | int | None]) -> float | None:
    filtered = [float(value) for value in values if isinstance(value, (int, float))]
    if not filtered:
        return None
    return float(statistics.median(filtered))


def summarize_authority_report(report: dict[str, Any]) -> dict[str, Any]:
    frequencies = report.get("frequencies")
    rows = frequencies if isinstance(frequencies, list) else []
    source_vs_ambient = [row.get("source_vs_ambient_db") for row in rows if isinstance(row, dict)]
    anti_vs_source = [row.get("anti_vs_source_db") for row in rows if isinstance(row, dict)]
    anti_vs_source_values = [float(value) for value in anti_vs_source if isinstance(value, (int, float))]
    noise_reduction_values = [-value for value in anti_vs_source_values]
    config = report.get("config") if isinstance(report.get("config"), dict) else {}
    return {
        "mic_source": config.get("mic_source"),
        "frequency_count": report.get("frequency_count"),
        "authority_count": report.get("authority_count"),
        "all_have_authority": report.get("all_have_authority"),
        "source_vs_ambient_db_median": median_or_none(source_vs_ambient),
        "anti_vs_source_db_median": median_or_none(anti_vs_source),
        "noise_reduction_db_median": median_or_none(noise_reduction_values),
        "best_anti_vs_source_db": max(anti_vs_source_values, default=None),
        "worst_anti_vs_source_db": min(anti_vs_source_values, default=None),
        "best_noise_reduction_db": max(noise_reduction_values, default=None),
        "worst_noise_reduction_db": min(noise_reduction_values, default=None),
    }


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_lg_default_source_cancellation_baseline")
    run_dir.mkdir(parents=True, exist_ok=True)

    prep_dir = run_dir / "prep"
    prep_dir.mkdir(parents=True, exist_ok=True)
    authority_output_dir = run_dir / "authority"
    authority_output_dir.mkdir(parents=True, exist_ok=True)

    prep_cmd = [
        sys.executable,
        str(PREP_SCRIPT),
        "--run-dir",
        str(prep_dir),
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--mac-output",
        args.mac_output,
        "--mac-output-volume",
        str(args.mac_output_volume),
    ]
    run_command(prep_cmd, label="prepare")

    authority_cmd = [
        sys.executable,
        str(AUTHORITY_SCRIPT),
        "--server-url",
        args.server_url,
        "--mic-source",
        "default",
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--output-dir",
        str(authority_output_dir),
    ]
    run_command(authority_cmd, label="authority")

    latest_pointer = authority_output_dir / "latest_report.json"
    if not latest_pointer.exists():
        raise RuntimeError(f"authority runner did not write latest_report.json: {latest_pointer}")
    latest_payload = read_json(latest_pointer)
    authority_report_path = Path(latest_payload.get("report_path") or "")
    if not authority_report_path.exists():
        raise RuntimeError(f"authority report is missing: {authority_report_path}")
    authority_report = read_json(authority_report_path)

    prep_report_path = prep_dir / "setup_report.json"
    summary = {
        "started_utc": started_at.isoformat(),
        "run_dir": str(run_dir),
        "prep_report_path": str(prep_report_path),
        "authority_report_path": str(authority_report_path),
        "authority_summary": summarize_authority_report(authority_report),
    }
    write_json(run_dir / "summary.json", summary)

    report = {
        **summary,
        "artifacts": {
            "prep_report": str(prep_report_path),
            "authority_output_dir": str(authority_output_dir),
            "authority_report": str(authority_report_path),
            "summary": str(run_dir / "summary.json"),
        },
    }
    write_json(run_dir / "report.json", report)
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
