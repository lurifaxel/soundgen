"""Keep the anti-tone on the ears, listening with the MacBook microphone only."""

from __future__ import annotations

import cmath

import numpy as np

from noise_cancelling.solve.ear_aim import Reference


class EarFollower:
    """Feed it each new window; it returns what the speakers should play from then on.

    The commands turn with the noise: at time `t` they are `held * exp(1j * drift * t)`.
    They never exceed `limit`, so what is subtracted from the microphone is what was played.
    """

    def __init__(self, reference: Reference, aim: np.ndarray, limit: float, *, step_size: float = 0.7,
                 drift_gain: float = 0.3) -> None:
        self.reference = reference
        self.aim = aim
        self.limit = limit
        self.step_size = step_size
        self.drift_gain = drift_gain
        self.drift = reference.drift
        self.held = np.zeros(2, dtype=complex)
        self.previous: tuple[float, complex] | None = None  # time and noise, turned back by the drift

    def commands(self, time_sec: float) -> np.ndarray:
        wanted = self.held * cmath.exp(1j * self.drift * time_sec)
        return wanted * np.minimum(1.0, self.limit / np.maximum(np.abs(wanted), 1e-12))

    def update(self, time_sec: float, heard: complex) -> None:
        noise = complex(self.reference.noise(heard, self.commands(time_sec)))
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
        change = self.drift_gain * cmath.phase(turned_back / before) / (time_sec - then)
        self.drift += change
        self.held = self.held * cmath.exp(-1j * change * time_sec)  # no jump in what plays now
