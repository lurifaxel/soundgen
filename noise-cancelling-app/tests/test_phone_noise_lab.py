from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.phone_noise_lab import (
    build_phone_tone_command,
    generate_tone_wave,
    render_phone_noise_lab_summary_svg,
    summarize_phone_noise_windows,
)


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
