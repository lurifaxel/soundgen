"""What the quiet test plays: short sweeps to time the sound with, and the tones that show a gain."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.play.players import ToneSet

SWEEP_SEC = 0.25
SWEEP_HZ = (200.0, 4000.0)
SWEEP_AMPLITUDE = 0.04

# A weak tone that never changes shows a microphone's gain. A louder one comes and goes beside it.
# Neither has a harmonic near the other.
WEAK_HZ, LOUD_HZ = 260.0, 610.0
WEAK_AMPLITUDE = 0.01


class TonesAndSweeps(ToneSet):
    """A `ToneSet` that can also play one sweep from one speaker, on top of its tones."""

    def __init__(self, sample_rate: int, count: int) -> None:
        super().__init__(sample_rate, count)
        self._left = np.zeros((0, 2))  # what is left to play of the latest sweep

    def __call__(self, outdata: np.ndarray, frames: int, time: Any, status: Any) -> None:
        super().__call__(outdata, frames, time, status)
        left = self._left
        now = left[:frames]
        outdata[: len(now)] += now
        if len(now) and left is self._left:  # a new sweep may have been asked for meanwhile
            self._left = left[frames:]

    def play_sweep(self, speaker: int) -> None:
        clip = np.zeros((int(SWEEP_SEC * self.sample_rate), 2))
        clip[:, speaker] = sweep()
        self._left = clip


def sweep() -> np.ndarray:
    t = np.arange(int(SWEEP_SEC * SAMPLE_RATE)) / SAMPLE_RATE
    low, high = SWEEP_HZ
    wave = np.sin(2.0 * math.pi * (low * t + (high - low) * t**2 / (2.0 * SWEEP_SEC)))
    return SWEEP_AMPLITUDE * np.hanning(t.size) ** 0.5 * wave
