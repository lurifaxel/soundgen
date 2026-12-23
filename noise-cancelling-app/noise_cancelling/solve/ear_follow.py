"""Keep the anti-tone on the ears, listening with the MacBook microphone only."""

from __future__ import annotations

import cmath

import numpy as np

from noise_cancelling.solve.ear_aim import Reference

QUIET_SHARE = 0.3  # of the level at the start: below this there is no pitch to follow
MAX_DRIFT_CHANGE = 2.0 * np.pi * 1.0  # rad/s from the calibrated pitch; corrections 0.4 s apart can tell 1.25 Hz


class EarFollower:
    """Feed it each new window; it returns what the speakers should play from then on.

    The commands turn with the noise: at time `t` they are `held * exp(1j * drift * t)`.
    They never exceed `limit`, so what is subtracted from the microphone is what was played.

    A noise that stops leaves nothing to follow: the anti-tone fades with it, and the pitch
    is kept as it was until the noise is back.
    """

    def __init__(self, reference: Reference, aim: np.ndarray, limit: float, *, step_size: float = 0.7,
                 drift_gain: float = 0.3) -> None:
        self.reference = reference
        self.aim = aim
        self.limit = limit
        self.step_size = step_size
        self.drift_gain = drift_gain
        self.drift = reference.drift
        self.level = 0.0  # of the noise when following began
        self.held = np.zeros(2, dtype=complex)
        self.previous: tuple[float, complex] | None = None  # time and noise, turned back by the drift

    def commands(self, time_sec: float) -> np.ndarray:
        wanted = self.held * cmath.exp(1j * self.drift * time_sec)
        return wanted * np.minimum(1.0, self.limit / np.maximum(np.abs(wanted), 1e-12))

    def update(self, time_sec: float, heard: complex) -> None:
        noise = complex(self.reference.noise(heard, self.commands(time_sec)))
        self.level = self.level or abs(noise)
        self._trim_drift(time_sec, noise * cmath.exp(-1j * self.drift * time_sec))
        wanted = self.aim * noise * cmath.exp(-1j * self.drift * time_sec)
        if self.previous is None:
            self.held = wanted
        else:
            self.held = self.held + self.step_size * (wanted - self.held)
        self.previous = (time_sec, noise * cmath.exp(-1j * self.drift * time_sec))

    def _trim_drift(self, time_sec: float, turned_back: complex) -> None:
        """Noise that keeps turning after the drift is taken out means the drift is off."""
        if self.previous is None:
            return
        then, before = self.previous
        if min(abs(before), abs(turned_back)) < QUIET_SHARE * self.level:
            return
        change = self.drift_gain * cmath.phase(turned_back / before) / (time_sec - then)
        lowest, highest = (self.reference.drift + sign * MAX_DRIFT_CHANGE for sign in (-1.0, 1.0))
        change = float(np.clip(self.drift + change, lowest, highest)) - self.drift
        self.drift += change
        self.held = self.held * cmath.exp(-1j * change * time_sec)  # no jump in what plays now
