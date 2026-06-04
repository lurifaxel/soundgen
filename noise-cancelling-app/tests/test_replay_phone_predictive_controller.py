from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "replay_phone_140hz_controller.py"

spec = importlib.util.spec_from_file_location("replay_phone_140hz_controller", SCRIPT)
assert spec is not None and spec.loader is not None
replay = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = replay
spec.loader.exec_module(replay)


def test_chunk_phase_samples_groups_by_window() -> None:
    samples = [
        {"elapsed_sec": 0.0, "tone_mag_dbfs": -40.0},
        {"elapsed_sec": 0.3, "tone_mag_dbfs": -39.0},
        {"elapsed_sec": 1.1, "tone_mag_dbfs": -38.0},
        {"elapsed_sec": 1.4, "tone_mag_dbfs": -37.0},
    ]

    chunks = replay.chunk_phase_samples(samples, 1.0)

    assert len(chunks) == 2
    assert [len(chunk) for chunk in chunks] == [2, 2]


def test_pair_window_scores_computes_reduction() -> None:
    control_windows = [
        {"rms_mean_dbfs": -50.0, "tone_mag_mean_dbfs": -35.0, "window_sec": 1.0},
        {"rms_mean_dbfs": -49.0, "tone_mag_mean_dbfs": -34.0, "window_sec": 1.0},
    ]
    candidate_windows = [
        {"rms_mean_dbfs": -52.0, "tone_mag_mean_dbfs": -37.0, "window_sec": 1.0},
        {"rms_mean_dbfs": -48.5, "tone_mag_mean_dbfs": -33.5, "window_sec": 1.0},
    ]

    paired = replay.pair_window_scores(control_windows, candidate_windows)

    assert len(paired) == 2
    assert paired[0]["rms_reduction_db"] == 2.0
    assert paired[0]["tone_reduction_db"] == 2.0
    assert paired[1]["rms_reduction_db"] == -0.5
    assert paired[1]["tone_reduction_db"] == -0.5
