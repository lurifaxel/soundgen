from __future__ import annotations

import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.phone import readiness
from noise_cancelling.phone.commands import (
    build_media_volume_command,
    build_mic_meter_command,
    build_phone_tone_command,
)
from noise_cancelling.phone.readiness import phone_app_is_ready
from noise_cancelling.phone.tone_asset import generate_tone_wave


def test_generate_tone_wave_is_deterministic_and_bounded() -> None:
    wave_a = generate_tone_wave(48_000, 120.0, 0.25, 0.1)
    wave_b = generate_tone_wave(48_000, 120.0, 0.25, 0.1)

    assert wave_a.shape == (4_800,)
    assert np.allclose(wave_a, wave_b)
    assert float(np.max(np.abs(wave_a))) <= 0.25 + 1e-6


def test_build_phone_tone_command_writes_audio_asset(tmp_path: Path) -> None:
    command = build_phone_tone_command(
        tmp_path,
        base_url="http://127.0.0.1:8765",
        frequency_hz=120.0,
        amplitude=0.2,
        duration_sec=0.5,
        sample_rate=48_000,
        command_id="tone_test",
    )

    audio_path = tmp_path / "tone_test.wav"
    assert command["kind"] == "play_tone"
    assert command["audio_url"] == "http://127.0.0.1:8765/artifacts/tone_test.wav"
    assert audio_path.exists()

    read_sr, tone = wavfile.read(audio_path)
    assert read_sr == 48_000
    assert tone.size > 0


def test_build_mic_meter_command_includes_mic_config() -> None:
    command = build_mic_meter_command(
        True,
        mic_config={"audio_source": "unprocessed"},
        raw_capture={"enabled": True, "capture_id": "test_id"},
        target_tone_frequency_hz=180.0,
    )

    assert command["kind"] == "enable_mic_meter"
    assert command["enabled"] is True
    assert command["mic_config"] == {"audio_source": "unprocessed"}
    assert command["raw_capture"]["capture_id"] == "test_id"
    assert command["target_tone_frequency_hz"] == 180.0


def test_build_mic_meter_command_handles_missing_mic_config() -> None:
    command = build_mic_meter_command(False)
    assert command["kind"] == "disable_mic_meter"
    assert command["enabled"] is False
    assert command["mic_config"] is None


def test_phone_mic_meter_is_fresh_uses_phone_freshness_flag() -> None:
    assert (
        readiness.phone_mic_meter_is_fresh(
            {
                "mic_meter": {
                    "ok": True,
                    "freshness_ok": True,
                }
            }
        )
        is True
    )


def test_phone_mic_meter_is_fresh_falls_back_to_recent_activity_when_flag_is_false() -> None:
    now_ms = time.time() * 1000.0

    assert (
        readiness.phone_mic_meter_is_fresh(
            {
                "mic_meter": {
                    "ok": True,
                    "freshness_ok": False,
                    "updated_at_ms": now_ms,
                    "stream_heartbeat": {
                        "last_buffer_at_ms": now_ms,
                        "last_buffer_age_ms": 250.0,
                    },
                }
            }
        )
        is True
    )


def test_phone_mic_meter_is_fresh_rejects_stale_activity() -> None:
    stale_ms = (time.time() - 20.0) * 1000.0

    assert (
        readiness.phone_mic_meter_is_fresh(
            {
                "mic_meter": {
                    "ok": True,
                    "freshness_ok": False,
                    "updated_at_ms": stale_ms,
                    "stream_heartbeat": {
                        "last_buffer_at_ms": stale_ms,
                        "last_buffer_age_ms": 20_000.0,
                    },
                }
            }
        )
        is False
    )


def test_build_media_volume_command_includes_requested_steps() -> None:
    command = build_media_volume_command(10, settle_ms=150, command_id="media_test")

    assert command["kind"] == "set_media_volume_steps_from_min"
    assert command["stream"] == "STREAM_MUSIC"
    assert command["steps_from_min"] == 10
    assert command["settle_ms"] == 150
    assert command["command_id"] == "media_test"


def test_phone_app_is_ready_requires_screen_connection_audio_and_meter() -> None:
    assert (
        phone_app_is_ready(
            {
                "screen": "phone-noise-source",
                "connection_state": "connected",
                "audio_primed": True,
                "mic_meter": {"ok": True},
            }
        )
        is True
    )
    assert (
        phone_app_is_ready(
            {
                "screen": "phone-noise-source",
                "connection_state": "connected",
                "audio_primed": False,
                "mic_meter": {"ok": True},
            }
        )
        is False
    )
