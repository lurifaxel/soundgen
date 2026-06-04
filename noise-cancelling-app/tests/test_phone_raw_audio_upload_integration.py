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


@pytest.mark.skipif(
    os.environ.get("ANC_RUN_PHONE_INTEGRATION") != "1",
    reason="set ANC_RUN_PHONE_INTEGRATION=1 to run the real-phone raw audio upload integration test",
)
def test_phone_raw_audio_upload_check_records_and_inspects_real_audio(tmp_path: Path) -> None:
    output_dir = tmp_path / "raw_audio_upload_check"
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "run_phone_raw_audio_upload_check.py"),
        "--output-dir",
        str(output_dir),
        "--capture-sec",
        "0.1",
        "--wait-sec",
        "75",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(
            "raw audio upload check failed\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )

    run_dirs = [path for path in output_dir.iterdir() if path.is_dir()]
    assert run_dirs, "expected the upload check to create a run directory"
    run_dir = max(run_dirs, key=lambda path: path.stat().st_mtime)
    report_path = run_dir / "report.json"
    assert report_path.exists(), "expected the upload check to write report.json"

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is True

    wav_path = Path(report["artifacts"]["capture_wav"])
    json_path = Path(report["artifacts"]["capture_json"])
    assert wav_path.exists()
    assert json_path.exists()

    sample_rate, samples = wavfile.read(wav_path)
    metadata = json.loads(json_path.read_text(encoding="utf-8"))
    assert sample_rate > 0
    assert samples.size > 0
    assert samples.ndim == 1
    assert np.isfinite(samples).all()
    assert metadata["capture_id"] == report["command"]["raw_capture"]["capture_id"]
    assert metadata["sample_rate"] == sample_rate
    assert metadata["sample_count"] == int(samples.shape[0])
    assert metadata["duration_sec"] > 0
