"""An ear is measured from about a second and a half of raw sound, in a made-up recording with echo, delay and hiss."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import raw_hold  # noqa: E402

RATE, PITCH = 8000, 150.0
NOISE, PATHS = 1.2e-4 * np.exp(0.7j), np.array([2.0e-3 * np.exp(-1.1j), 1.4e-3 * np.exp(2.0j)])
ECHO_SEC, LATE_SEC, STARTS_SEC = 0.058, 0.21, 0.8  # echo's time constant, sound's delay, recording's start


def test_a_second_and_a_half_of_raw_sound_measures_the_ear() -> None:
    switches = np.arange(0.0, 12.0, raw_hold.TURN_SEC)
    commands = np.array([0.06 * np.array(raw_hold.TURNS[i % len(raw_hold.TURNS)], dtype=complex) for i in range(len(switches))])
    times = np.arange(int(8.0 * RATE)) / RATE
    at = np.searchsorted(switches, times + STARTS_SEC - LATE_SEC, side="right") - 1
    wanted = np.where((at >= 0)[:, None], commands[np.maximum(at, 0)], 0)
    share = 1.0 - np.exp(-1.0 / (RATE * ECHO_SEC))
    sounding, now = np.zeros_like(wanted), np.zeros(2, dtype=complex)
    for i, goal in enumerate(wanted):
        now = now + share * (goal - now)
        sounding[i] = now
    tone = (NOISE + sounding @ PATHS) * np.exp(1j * (2 * np.pi * PITCH * times + 0.02 * times))
    audio = tone.real + np.random.default_rng(1).normal(scale=1e-4, size=len(times))

    report = raw_hold.solve(audio, RATE, PITCH, switches, commands)

    assert report["slices"][1]["median_db"] > 20.0, report
    assert report["slices"][2]["worst_tenth_db"] > 20.0, report
