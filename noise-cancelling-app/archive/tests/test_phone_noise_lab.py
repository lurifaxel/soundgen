from __future__ import annotations

import json
from pathlib import Path
import time

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]

import src.phone_noise_lab as phone_noise_lab
from src.phone_noise_lab import (
    build_mic_meter_command,
    build_media_volume_command,
    build_phone_tone_command,
    generate_tone_wave,
    phone_app_is_ready,
    summarize_raw_audio_band,
    summarize_raw_audio_window,
    render_phone_noise_lab_summary_svg,
    summarize_phone_noise_windows,
)
import pytest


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


def test_summarize_phone_noise_windows_reports_tone_energy_change() -> None:
    sample_rate = 48_000
    pre = np.zeros(int(sample_rate * 0.25), dtype=np.float32)
    tone = generate_tone_wave(sample_rate, 120.0, 0.2, 0.25)
    post = np.zeros(int(sample_rate * 0.25), dtype=np.float32)
    mic = np.concatenate([pre, tone, post])

    stats = summarize_phone_noise_windows(
        mic,
        sample_rate=sample_rate,
        frequency_hz=120.0,
        pre_samples=pre.size,
        tone_samples=tone.size,
        post_samples=post.size,
    )

    assert "before" in stats
    assert "during" in stats
    assert "after" in stats
    assert stats["tone_mag_delta_db"] > 0.0


def test_render_phone_noise_lab_summary_svg_writes_artifact(tmp_path: Path) -> None:
    sample_rate = 48_000
    mic = np.concatenate(
        [
            np.zeros(int(sample_rate * 0.25), dtype=np.float32),
            generate_tone_wave(sample_rate, 120.0, 0.2, 0.25),
            np.zeros(int(sample_rate * 0.25), dtype=np.float32),
        ]
    )
    wavfile.write(tmp_path / "mic_recording.wav", sample_rate, mic.astype(np.float32))

    report = {
        "config": {"sample_rate": sample_rate, "input_device": 1},
        "phone_command": {
            "command_id": "tone_test",
            "kind": "play_tone",
            "frequency_hz": 120.0,
            "amplitude": 0.2,
            "duration_sec": 0.25,
            "sample_rate": sample_rate,
            "audio_file": "tone_test.wav",
            "audio_url": "http://127.0.0.1:8765/artifacts/tone_test.wav",
            "created_utc": "2026-05-23T00:00:00Z",
        },
        "summary": {
            "tone_mag_delta_db": 10.0,
            "wideband_delta_db": 3.0,
            "before": {"tone_mag_db": 1.0},
            "during": {"tone_mag_db": 11.0},
            "after": {"tone_mag_db": 2.0},
        },
        "timing": {
            "pre_tone_samples": int(sample_rate * 0.25),
            "tone_samples": int(sample_rate * 0.25),
            "post_tone_samples": int(sample_rate * 0.25),
        },
        "mic_recording_file": "mic_recording.wav",
        "phone_command_log_file": "phone_command_log.jsonl",
        "report_file": "report.json",
        "summary_svg": "phone_noise_lab_summary.svg",
        "config_file": "config.json",
    }

    svg_path = render_phone_noise_lab_summary_svg(report, tmp_path)
    assert svg_path is not None
    assert svg_path.exists()


@pytest.mark.recordings(
    "runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260604-133120_d353f081_baseline_1_180hz.wav",
)
def test_summarize_raw_audio_band_uses_real_recorded_waveforms() -> None:
    baseline_path = ROOT / "runs" / "phone_sine_null_sweep" / "20260604-112018_phone_sine_null_sweep" / "prep" / "20260604-112019_phone_testbed_setup" / "phone_raw_audio" / "raw_20260604-133120_d353f081_baseline_1_180hz.wav"
    authority_path = ROOT / "runs" / "phone_sine_null_sweep" / "20260604-112018_phone_sine_null_sweep" / "prep" / "20260604-112019_phone_testbed_setup" / "phone_raw_audio" / "raw_20260604-133151_59860c40_authority_0_06_180hz.wav"

    baseline = summarize_raw_audio_band(baseline_path, frequency_hz=180.0)
    authority = summarize_raw_audio_band(authority_path, frequency_hz=180.0)

    assert baseline["band_source"] == "raw_audio"
    assert authority["band_source"] == "raw_audio"
    assert baseline["sample_rate"] == 48_000
    assert authority["sample_rate"] == 48_000
    assert baseline["sample_count"] == 19_200
    assert authority["sample_count"] == 19_200
    assert np.isfinite(baseline["tone_mag_dbfs"])
    assert np.isfinite(authority["tone_mag_dbfs"])
    assert np.isfinite(baseline["wideband_rms_dbfs"])
    assert np.isfinite(authority["wideband_rms_dbfs"])
    assert baseline["tone_mag_dbfs"] != authority["tone_mag_dbfs"]


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_summarize_raw_audio_window_extracts_stable_real_tone_windows() -> None:
    raw_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"
    report = json.loads(raw_path.read_text(encoding="utf-8"))
    wav_path = Path(report["final_score"]["raw_audio_score"]["wav_path"])

    first_window = summarize_raw_audio_window(
        wav_path,
        frequency_hz=180.0,
        start_sec=0.2,
        duration_sec=0.2,
    )
    later_window = summarize_raw_audio_window(
        wav_path,
        frequency_hz=180.0,
        start_sec=1.2,
        duration_sec=0.2,
    )

    assert first_window["band_source"] == "raw_audio"
    assert later_window["band_source"] == "raw_audio"
    assert first_window["sample_count"] == later_window["sample_count"]
    assert np.isfinite(first_window["tone_mag_dbfs"])
    assert np.isfinite(later_window["tone_mag_dbfs"])
    assert np.isfinite(first_window["tone_complex_real"])
    assert np.isfinite(first_window["tone_complex_imag"])
    assert np.isfinite(later_window["tone_complex_real"])
    assert np.isfinite(later_window["tone_complex_imag"])
    assert np.isfinite(first_window["tone_complex_phase_deg"])
    assert np.isfinite(later_window["tone_complex_phase_deg"])
    assert abs(float(first_window["tone_mag_dbfs"]) - float(later_window["tone_mag_dbfs"])) < 6.0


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
        phone_noise_lab.phone_mic_meter_is_fresh(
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
        phone_noise_lab.phone_mic_meter_is_fresh(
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
        phone_noise_lab.phone_mic_meter_is_fresh(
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
