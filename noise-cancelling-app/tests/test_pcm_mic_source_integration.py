from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_pcm_mic_source_smoke.py"


def _pick_run_dir(output_dir: Path) -> Path:
    run_dirs = [path for path in output_dir.iterdir() if path.is_dir()]
    assert run_dirs, f"expected the smoke to create a run directory under {output_dir}"
    return max(run_dirs, key=lambda path: path.stat().st_mtime)


@pytest.mark.skipif(
    os.environ.get("ANC_RUN_PHONE_INTEGRATION") != "1",
    reason="set ANC_RUN_PHONE_INTEGRATION=1 to run the real-phone pcm-mic-source integration test",
)
def test_pcm_mic_source_module_round_trips_each_source_on_real_phone(tmp_path: Path) -> None:
    """Run the 1x5x1 on-device smoke for the new expo-pcm-mic-source module.

    For each of the five MediaRecorder.AudioSource values the module exposes,
    the phone app must:
      1. accept an `enable_mic_meter` with `mic_config.audio_source = <source>`,
      2. capture ~1 second of audio on the new native module,
      3. upload it via the existing `phone_raw_audio` path.

    We then assert, per source, that the WAV decodes at the requested rate, the
    label carries the source name, the duration matches the requested window,
    and the recorded RMS is above a small floor. No spectral diff and no
    silence-vs-signal comparison; this test is the cheap round-trip, not the
    ADR's full confirmation.
    """
    output_dir = tmp_path / "pcm_mic_source_smoke"
    sources_env = os.environ.get("ANC_PCM_MIC_SOURCES")
    if sources_env:
        smoke_sources = sources_env.split()
    else:
        smoke_sources = [
            "default",
            "unprocessed",
            "voice_recognition",
            "voice_communication",
            "voice_performance",
        ]
    cmd = [
        sys.executable,
        str(SCRIPT),
        "--output-dir",
        str(output_dir),
        "--timeout-sec",
        "60",
        "--reset-phone",
        "--sources",
        *smoke_sources,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(
            "pcm mic source smoke failed\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )

    run_dir = _pick_run_dir(output_dir)
    report_path = run_dir / "report.json"
    assert report_path.exists(), f"expected {report_path} to exist"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is True

    expected_sources = set(smoke_sources)
    actual_sources = {entry["source"] for entry in report["sources"]}
    assert actual_sources == expected_sources, (
        f"smoke missed sources: {expected_sources - actual_sources}"
    )

    rms_floor = float(report["rms_floor"])
    sample_rate_expected = int(report["capture_sample_rate"])
    duration_expected = float(report["capture_duration_sec"])

    for entry in report["sources"]:
        source = entry["source"]
        wav_path = Path(entry["wav_path"])
        meta_path = Path(entry["metadata_path"])
        assert wav_path.exists(), f"missing WAV for {source}: {wav_path}"
        assert meta_path.exists(), f"missing metadata sidecar for {source}: {meta_path}"

        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        assert metadata["label"] == f"pcm_mic_source_smoke/{source}", (
            f"label does not carry source for {source}: {metadata.get('label')!r}"
        )
        assert metadata["sample_rate"] == sample_rate_expected

        actual_rate, frames = wavfile.read(wav_path)
        assert actual_rate == sample_rate_expected, (
            f"{source}: WAV sample rate {actual_rate} != requested {sample_rate_expected}"
        )
        assert frames.size > 0, f"{source}: WAV is empty"
        # WAVs written by the server are float32 in [-1, 1]; RMS is the cheap
        # "not silence" check. -80 dBFS ~= 1e-4, the report's floor.
        rms = float(np.sqrt(np.mean(np.asarray(frames, dtype=np.float64) ** 2)))
        assert rms > rms_floor, (
            f"{source}: recorded RMS {rms:.3e} is at or below the silence floor {rms_floor:.3e}"
        )

        # The phone's capture is float32; duration is sample_count / sample_rate.
        # Allow a small fudge for any float32 quantization at the boundary.
        duration_sec = float(frames.size) / float(actual_rate)
        assert duration_sec == pytest.approx(duration_expected, abs=0.1), (
            f"{source}: captured duration {duration_sec:.3f}s != expected {duration_expected:.3f}s"
        )
