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
