from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from noise_canceller import estimate_delay  # noqa: E402


def test_estimate_delay_detects_simple_lag() -> None:
    reference = np.zeros(128, dtype=np.float32)
    reference[16] = 1.0
    response = np.zeros(128, dtype=np.float32)
    response[22] = 1.0
    assert estimate_delay(reference, response, max_lag=32) == 6

