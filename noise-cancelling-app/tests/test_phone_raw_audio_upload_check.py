from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_raw_audio_upload_check.py"

spec = importlib.util.spec_from_file_location("run_phone_raw_audio_upload_check", SCRIPT)
assert spec is not None and spec.loader is not None
raw_upload_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw_upload_check)


def test_raw_capture_status_from_phone_status_reads_nested_meter_state() -> None:
    status = {
        "mic_meter": {
            "raw_audio_capture": {
                "capture_id": "raw_123",
                "uploaded": True,
                "error": None,
            },
        },
    }

    raw_capture = raw_upload_check.raw_capture_status_from_phone_status(status)

    assert raw_capture == {
        "capture_id": "raw_123",
        "uploaded": True,
        "error": None,
    }


def test_raw_capture_status_from_phone_status_returns_none_when_missing() -> None:
    assert raw_upload_check.raw_capture_status_from_phone_status({}) is None
    assert raw_upload_check.raw_capture_status_from_phone_status({"mic_meter": {}}) is None
    assert raw_upload_check.raw_capture_status_from_phone_status(None) is None


def test_build_upload_check_tone_command_uses_tone_asset(tmp_path: Path) -> None:
    command = raw_upload_check.build_upload_check_tone_command(
        run_dir=tmp_path,
        base_url="http://127.0.0.1:8765",
        sample_rate=48000,
        frequency_hz=180.0,
        amplitude=0.04,
        duration_sec=1.5,
    )

    assert command["kind"] == "play_tone"
    assert command["frequency_hz"] == 180.0
    assert command["amplitude"] == 0.04
    assert command["duration_sec"] == 1.5
    assert command["sample_rate"] == 48000
    assert command["audio_url"] == "http://127.0.0.1:8765/artifacts/" + command["audio_file"]
    assert command["audio_file"].endswith(".wav")
