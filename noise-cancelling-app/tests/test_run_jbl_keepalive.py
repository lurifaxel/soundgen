from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_jbl_keepalive.py"

spec = importlib.util.spec_from_file_location("run_jbl_keepalive", SCRIPT)
assert spec is not None and spec.loader is not None
keepalive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(keepalive)


def test_build_keepalive_schedule_uses_requested_interval() -> None:
    started_at = datetime(2026, 6, 5, 9, 0, 0, tzinfo=timezone.utc)

    schedule = keepalive.build_keepalive_schedule(started_at, interval_sec=300.0, cycles=3)

    assert [item["cycle"] for item in schedule] == ["1", "2", "3"]
    assert schedule[0]["scheduled_start_utc"] == "2026-06-05T09:00:00+00:00"
    assert schedule[1]["scheduled_start_utc"] == "2026-06-05T09:05:00+00:00"
    assert schedule[2]["scheduled_start_utc"] == "2026-06-05T09:10:00+00:00"


def test_build_keepalive_tone_asset_writes_quiet_burst(tmp_path: Path) -> None:
    asset = keepalive.build_keepalive_tone_asset(
        tmp_path,
        sample_rate=44100,
        frequency_hz=180.0,
        amplitude=0.005,
        burst_sec=2.0,
    )

    audio_path = Path(asset["audio_path"])
    assert audio_path.exists()
    assert audio_path.suffix == ".wav"
    assert asset["frequency_hz"] == 180.0
    assert asset["amplitude"] == 0.005
    assert asset["burst_sec"] == 2.0
