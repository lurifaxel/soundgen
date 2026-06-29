from __future__ import annotations

import importlib.util
import json
import sys
from argparse import Namespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_source_visibility.py"
sys.path.insert(0, str(ROOT / "scripts"))

spec = importlib.util.spec_from_file_location("run_phone_source_visibility", SCRIPT)
assert spec is not None and spec.loader is not None
source_visibility = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = source_visibility
spec.loader.exec_module(source_visibility)


class _FakeStream:
    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        self.args = args
        self.kwargs = kwargs

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001, ANN002, ANN003
        return False


def test_source_visibility_enables_and_disables_mic_meter(tmp_path: Path, monkeypatch) -> None:
    calls: list[dict[str, object]] = []

    def fake_post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:  # noqa: ANN001, ARG001
        calls.append(payload)
        return {"ok": True, "command": payload, "state": {}}

    def fake_collect_score(**kwargs):  # noqa: ANN001
        phase = kwargs["phase"]
        if phase == "ambient":
            return {
                "rms_mean_dbfs": -40.0,
                "tone_mag_mean_dbfs": -35.0,
                "tone_confidence_mean_db": 12.0,
                "tone_telemetry_frequency_hz": 180.0,
                "tone_telemetry_updated_at_ms_unique_count": 2,
                "mic_meter_updated_at_ms_unique_count": 2,
                "samples": [{"phase": phase}],
            }
        return {
            "rms_mean_dbfs": -32.0,
            "tone_mag_mean_dbfs": -24.0,
            "tone_confidence_mean_db": 12.0,
            "tone_telemetry_frequency_hz": 180.0,
            "tone_telemetry_updated_at_ms_unique_count": 2,
            "mic_meter_updated_at_ms_unique_count": 2,
            "samples": [{"phase": phase}],
        }

    monkeypatch.setattr(source_visibility, "post_phone_command", fake_post_phone_command)
    monkeypatch.setattr(
        source_visibility,
        "fetch_heartbeat",
        lambda *_args, **_kwargs: {
            "screen": "phone-noise-source",
            "connection_state": "connected",
            "audio_primed": True,
            "mic_meter": {"ok": True},
            "updated_utc": "2026-06-05T08:37:10Z",
        },
    )
    monkeypatch.setattr(source_visibility, "phone_app_is_ready", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(source_visibility, "phone_heartbeat_is_fresh", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(source_visibility, "wait_for_phone_app_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source", "connection_state": "connected", "audio_primed": True, "mic_meter": {"ok": True}, "updated_utc": "2026-06-05T08:37:10Z"})  # noqa: E501
    monkeypatch.setattr(source_visibility, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source", "mic_meter": {"ok": True}, "updated_utc": "2026-06-05T08:37:10Z"})
    monkeypatch.setattr(source_visibility, "collect_score", fake_collect_score)
    monkeypatch.setattr(source_visibility, "resolve_sounddevice_output_device_spec", lambda *_args, **_kwargs: (3, "JBL Flip 5"))
    monkeypatch.setattr(source_visibility, "ensure_macos_output_volume", lambda volume: {"ok": True, "volume": volume})
    monkeypatch.setattr(source_visibility.sd, "OutputStream", _FakeStream)
    monkeypatch.setattr(source_visibility.time, "sleep", lambda *_args, **_kwargs: None)

    report = source_visibility.run(
        Namespace(
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            source_frequency_hz=180.0,
            source_amplitudes="0.04",
            source_sample_rate=44_100,
            mac_output_volume=70,
            warmup_sec=0.0,
            measure_sec=0.0,
            poll_sec=0.0,
            min_tone_delta_db=6.0,
            min_confidence_db=6.0,
            max_frequency_error_hz=5.0,
            output_dir=str(tmp_path),
        )
    )

    assert calls[0]["kind"] == "enable_mic_meter"
    assert calls[0]["target_tone_frequency_hz"] == 180.0
    assert calls[-1]["kind"] == "disable_mic_meter"
    assert report["results"][0]["visible"] is True
    report_path = Path(report["artifacts"]["report"])
    assert report_path.exists()
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["results"][0]["tone_delta_db"] == 11.0


def test_source_visibility_rejects_low_confidence_or_stale_telemetry(tmp_path: Path, monkeypatch) -> None:
    calls: list[dict[str, object]] = []

    def fake_post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:  # noqa: ANN001, ARG001
        calls.append(payload)
        return {"ok": True, "command": payload, "state": {}}

    def fake_collect_score(**kwargs):  # noqa: ANN001
        phase = kwargs["phase"]
        return {
            "rms_mean_dbfs": -32.0 if phase != "ambient" else -40.0,
            "tone_mag_mean_dbfs": -24.0 if phase != "ambient" else -35.0,
            "tone_confidence_mean_db": 0.5,
            "tone_telemetry_frequency_hz": 189.0,
            "tone_telemetry_updated_at_ms_unique_count": 1,
            "mic_meter_updated_at_ms_unique_count": 1,
            "samples": [{"phase": phase}],
        }

    monkeypatch.setattr(source_visibility, "post_phone_command", fake_post_phone_command)
    monkeypatch.setattr(source_visibility, "fetch_heartbeat", lambda *_args, **_kwargs: {"screen": "phone-noise-source", "connection_state": "connected", "audio_primed": True, "mic_meter": {"ok": True}, "updated_utc": "2026-06-05T08:37:10Z"})  # noqa: E501
    monkeypatch.setattr(source_visibility, "phone_app_is_ready", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(source_visibility, "phone_heartbeat_is_fresh", lambda status: True)  # noqa: ARG005
    monkeypatch.setattr(source_visibility, "wait_for_phone_app_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source", "connection_state": "connected", "audio_primed": True, "mic_meter": {"ok": True}, "updated_utc": "2026-06-05T08:37:10Z"})  # noqa: E501
    monkeypatch.setattr(source_visibility, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source", "mic_meter": {"ok": True}, "updated_utc": "2026-06-05T08:37:10Z"})
    monkeypatch.setattr(source_visibility, "collect_score", fake_collect_score)
    monkeypatch.setattr(source_visibility, "resolve_sounddevice_output_device_spec", lambda *_args, **_kwargs: (3, "JBL Flip 5"))
    monkeypatch.setattr(source_visibility, "ensure_macos_output_volume", lambda volume: {"ok": True, "volume": volume})
    monkeypatch.setattr(source_visibility.sd, "OutputStream", _FakeStream)
    monkeypatch.setattr(source_visibility.time, "sleep", lambda *_args, **_kwargs: None)

    report = source_visibility.run(
        Namespace(
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            source_frequency_hz=180.0,
            source_amplitudes="0.04",
            source_sample_rate=44_100,
            mac_output_volume=70,
            warmup_sec=0.0,
            measure_sec=0.0,
            poll_sec=0.0,
            min_tone_delta_db=6.0,
            min_confidence_db=6.0,
            max_frequency_error_hz=5.0,
            output_dir=str(tmp_path),
        )
    )

    assert calls[0]["kind"] == "enable_mic_meter"
    assert report["results"][0]["visible"] is False
    assert "tone_confidence_below_6_db" in report["results"][0]["reject_reasons"]
    assert "frequency_error_above_5_hz" in report["results"][0]["reject_reasons"]
    assert "telemetry_not_fresh" in report["results"][0]["reject_reasons"]
