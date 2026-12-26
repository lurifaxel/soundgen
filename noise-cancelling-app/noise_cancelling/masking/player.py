"""Plays the loops: fades, the volume keys and switching between sounds. Start at `Player`.

Its loudness comes from the keys alone. It never listens, so it cannot chase its own sound.
"""

from __future__ import annotations

import numpy as np

RATE = 48_000
# A-weighted level of the digital signal, in dB under full scale.
START_DB, MIN_DB, MAX_DB, STEP_DB = -32.0, -50.0, -14.0, 3.0
PEAK = 0.8  # no sample goes beyond this, whatever a loop holds
FADE_IN_SEC, ON_OFF_SEC, CHANGE_SEC = 5.0, 0.6, 0.4


class Player:
    def __init__(self, sounds: dict[str, np.ndarray]) -> None:
        self.names = list(sounds)
        self.loops = list(sounds.values())
        self.level_db = START_DB
        self.chosen = 0
        self.on = True
        self.stopping = False
        self.at = 0
        self.gain = 0.0  # amplitude being played now
        self.mix = np.eye(len(self.loops))[0]  # each sound's share of the power
        self._fade_sec = FADE_IN_SEC
        self._span = self.wanted  # the swing the current fade covers

    def key(self, key: str) -> bool:
        """Act on a key. False if it means nothing."""
        before = self.wanted
        if key == "t":  # space
            self.on = not self.on
            self._fade_sec = ON_OFF_SEC
        elif key in ("+", "=", "-", "_"):
            step = STEP_DB if key in "+=" else -STEP_DB
            self.level_db = float(np.clip(self.level_db + step, MIN_DB, MAX_DB))
            self._fade_sec = CHANGE_SEC
        elif key.isdigit() and 1 <= int(key) <= len(self.loops):
            self.chosen = int(key) - 1
        elif key == "q":
            self.stopping = True
            self._fade_sec = ON_OFF_SEC
        else:
            return False
        if self.wanted != before:
            self._span = max(self.gain, before, self.wanted)
        return True

    @property
    def wanted(self) -> float:
        return 10 ** (self.level_db / 20) if self.on and not self.stopping else 0.0

    @property
    def silent(self) -> bool:
        return self.stopping and self.gain == 0.0

    def __call__(self, outdata: np.ndarray, frames: int, _time=None, _status=None) -> None:
        wanted = self.wanted
        most = self._span * frames / (self._fade_sec * RATE)  # a steady ramp
        gain = self.gain + float(np.clip(wanted - self.gain, -most, most))
        ramp = np.linspace(self.gain, gain, frames, endpoint=False)[:, None]
        goal = np.eye(len(self.loops))[self.chosen]
        mix = self.mix + np.clip(goal - self.mix, -frames / RATE, frames / RATE)
        where = (self.at + np.arange(frames)) % len(self.loops[0])
        out = np.zeros((frames, 2))
        for loop, before, after in zip(self.loops, self.mix, mix, strict=True):
            if before or after:
                out += np.sqrt(np.linspace(before, after, frames, endpoint=False))[:, None] * loop[where]
        outdata[:] = np.clip(out * ramp, -PEAK, PEAK)
        self.gain, self.mix, self.at = gain, mix, (self.at + frames) % len(self.loops[0])
