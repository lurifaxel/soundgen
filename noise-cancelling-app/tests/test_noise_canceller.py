from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from noise_canceller import estimate_anti_phase_from_latency, estimate_delay  # noqa: E402


def test_estimate_delay_detects_simple_lag() -> None:
    reference = np.zeros(128, dtype=np.float32)
    reference[16] = 1.0
    response = np.zeros(128, dtype=np.float32)
    response[22] = 1.0
    assert estimate_delay(reference, response, max_lag=32) == 6


def test_estimate_anti_phase_from_latency_changes_with_delay() -> None:
    phase_a = estimate_anti_phase_from_latency(0, 44100, 120.0)
    phase_b = estimate_anti_phase_from_latency(3000, 44100, 120.0)
    assert phase_a == 180.0
    assert phase_b != phase_a
