"""The stall probe tells a jumping stamp from lost sound."""

import runpy
from pathlib import Path

import numpy as np

probe = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "stall_probe.py"))


def blocks(jump_at: int = 10**9, jump_sec: float = 0.015) -> list[tuple]:
    step = 480 / 48_000
    return [(n * step, 480, n * step + (jump_sec if n >= jump_at else 0.0), n * step + 0.2, False) for n in range(600)]


def test_steady_stamps() -> None:
    found = probe["findings"](blocks(), 0)

    assert found["input_jump_ms"] == found["delay_changed_ms"] == found["behind_the_clock_ms"] == 0.0


def test_an_input_stamp_that_jumps_with_no_sound_lost() -> None:
    found = probe["findings"](blocks(jump_at=300), 1)

    assert found["input_jump_ms"] == found["input_moved_ms"] == 15.0
    assert found["delay_changed_ms"] == -15.0 and found["behind_the_clock_ms"] == 0.0


def test_a_lost_stretch_moves_the_heard_phase_and_a_stamp_alone_does_not() -> None:
    tone = np.sin(2 * np.pi * 173 * np.arange(3 * 48_000) / 48_000)
    lost = np.concatenate([tone[:72_000], tone[72_000 + 960 :]])  # 20 ms gone

    assert probe["phase_steps"](tone, 173.0, [72_000]) == [0.0]
    assert abs(abs(probe["phase_steps"](lost, 173.0, [72_000])[0]) - 165.6) < 1.0  # 3.46 cycles
