from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from noise_canceller import (  # noqa: E402
    append_ring_buffer,
    build_tone_sweep_candidates,
    estimate_anti_phase_from_latency,
    estimate_delay,
    parse_float_list,
    snapshot_ring_buffer,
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


def test_ring_buffer_snapshot_preserves_order_across_wrap() -> None:
    buffer = np.zeros(5, dtype=np.float32)
    write_pos, filled = append_ring_buffer(buffer, 0, 0, np.array([1, 2, 3], dtype=np.float32))
    write_pos, filled = append_ring_buffer(buffer, write_pos, filled, np.array([4, 5, 6], dtype=np.float32))
    assert (write_pos, filled) == (1, 5)
    assert snapshot_ring_buffer(buffer, write_pos, filled).tolist() == [2.0, 3.0, 4.0, 5.0, 6.0]
