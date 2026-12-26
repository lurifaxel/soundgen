"""Plays the loops: fades, the volume keys and each sound on or off. Start at `Player`.

Its loudness comes from the keys alone. It never listens, so it cannot chase its own sound.
"""

from __future__ import annotations

import numpy as np

RATE = 48_000
# A-weighted level of the digital signal, in dB under full scale.
START_DB, MIN_DB, MAX_DB, STEP_DB = -46.0, -61.0, -22.0, 3.0
PEAK = 0.8  # no sample goes beyond this, whatever a loop holds
FADE_IN_SEC, ON_OFF_SEC, CHANGE_SEC = 5.0, 0.6, 0.4


class Player:
    def __init__(self, sounds: dict[str, np.ndarray]) -> None:
        self.names = list(sounds)
        self.loops = list(sounds.values())
        self.level_db = START_DB
        self.playing = {0}  # which sounds are on
        self.paused: set[int] = set()  # what space turned off, to bring back
        self.stopping = False
        self.at = 0
        self.gain = 0.0  # amplitude being played now
        self.mix = np.eye(len(self.loops))[0]  # each sound's share of the power
        self._fade_sec = FADE_IN_SEC
        self._span = self.wanted  # the swing the current fade covers

    def key(self, key: str) -> bool:
        """Act on a key. False if it means nothing."""
        before = self.wanted
        if key == "t":  # space: everything off, or back again
            if self.playing:
                self.paused, self.playing = self.playing, set()
            else:
                self.playing = self.paused or {0}
        elif key.isdigit() and 1 <= int(key) <= len(self.loops):
            self.playing = self.playing ^ {int(key) - 1}
        elif key in ("+", "=", "-", "_"):
            step = STEP_DB if key in "+=" else -STEP_DB
            self.level_db = float(np.clip(self.level_db + step, MIN_DB, MAX_DB))
        elif key == "q":
            self.stopping = True
        else:
            return False
        if self.wanted != before:
            self._span = max(self.gain, before, self.wanted)
            self._fade_sec = CHANGE_SEC if key in "+=-_" else ON_OFF_SEC
        return True

    @property
    def wanted(self) -> float:
        return 10 ** (self.level_db / 20) if self.playing and not self.stopping else 0.0

    @property
    def silent(self) -> bool:
        return self.stopping and self.gain == 0.0

    def __call__(self, outdata: np.ndarray, frames: int, _time=None, _status=None) -> None:
        wanted = self.wanted
        most = self._span * frames / (self._fade_sec * RATE)  # a steady ramp
        gain = self.gain + float(np.clip(wanted - self.gain, -most, most))
        ramp = np.linspace(self.gain, gain, frames, endpoint=False)[:, None]
        # Sounds that are on share the same power, so that two are no louder than one.
        playing = self.playing
        goal = self.mix
        if playing:
            goal = np.array([(i in playing) / len(playing) for i in range(len(self.loops))])
        # From silence there is nothing to cross-fade from.
        mix = goal if self.gain == 0 else self.mix + np.clip(goal - self.mix, -frames / RATE, frames / RATE)
        start = mix if self.gain == 0 else self.mix
        where = (self.at + np.arange(frames)) % len(self.loops[0])
        out = np.zeros((frames, 2))
        for loop, before, after in zip(self.loops, start, mix, strict=True):
            if before or after:
                out += np.sqrt(np.linspace(before, after, frames, endpoint=False))[:, None] * loop[where]
        outdata[:] = np.clip(out * ramp, -PEAK, PEAK)
        self.gain, self.mix, self.at = gain, mix, (self.at + frames) % len(self.loops[0])
