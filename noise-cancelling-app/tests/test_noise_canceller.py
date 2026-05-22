from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from noise_canceller import (  # noqa: E402
    build_tone_sweep_candidates,
    estimate_anti_phase_from_latency,
    estimate_delay,
    parse_float_list,
    update_tone_controller,
)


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


def test_tone_sweep_candidates_cover_phase_and_amplitude_grid() -> None:
    candidates = build_tone_sweep_candidates(180.0, 0.1, [-15.0, 0.0, 15.0], [0.5, 1.0])
    assert candidates[0] == (165.0, 0.05)
    assert candidates[-1] == (195.0, 0.1)
    assert len(candidates) == 6


def test_parse_float_list_handles_commas_and_spaces() -> None:
    assert parse_float_list(" -15, 0, 15 ") == [-15.0, 0.0, 15.0]


def test_update_tone_controller_moves_toward_cancellation() -> None:
    w_sin, w_cos = update_tone_controller(0.12, 0.0, 0.08, -0.04, 0.5)
    assert w_sin < 0.12
    assert w_cos > 0.0
