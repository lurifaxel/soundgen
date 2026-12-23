"""Keep checking how the MacBook microphone hears the speakers, while they play the anti-tone.

What the microphone hears is `noise + commands @ paths`. With commands that never change, no one
can tell a louder noise from a changed path. When the commands change by a known amount and the
noise does not, the change in what is heard shows the paths. So `SpeakerPaths` is given such
changes, and corrects itself by as much as each one can be trusted (a Kalman filter).
"""

from __future__ import annotations

import math

import numpy as np

CALIBRATED_ERROR = 0.015  # of each path, right after the calibration
CREEP = 0.0005  # how much each path may change by itself between corrections
READING_ERROR = 0.03  # of the noise, until the readings themselves show it

TURNED = 0.2  # how much the noise may turn between two readings, in radians, while its pitch is not yet followed
MOST_MISREAD = 0.1  # however unsteady the readings look
MEMORY = 0.95  # of surprises, from one correction to the next
CLEAR = 3.0  # times what chance would make of them: then the paths did change
FORGOTTEN = 0.1  # by about this share


class SpeakerPaths:
    def __init__(self, calibrated: np.ndarray) -> None:
        self.calibrated = np.asarray(calibrated, dtype=complex)
        self.now = self.calibrated.copy()
        self.size = np.abs(self.calibrated) ** 2
        self.spread = np.diag(CALIBRATED_ERROR**2 * self.size).astype(complex)  # what is not known about `now`
        self.trend, self.trend_size = np.zeros(2, dtype=complex), 0.0  # of recent surprises, and of the ripples then
        self.reading_error = 0.0  # of one reading, squared, in the microphone's units

    def noise(self, heard: complex, played: np.ndarray) -> complex:
        return complex(heard - played @ self.now)

    def apart(self, played: np.ndarray) -> float:
        """What the speakers add at the microphone as calibrated, each on its own: they may cancel each other."""
        return float(np.abs(played) @ np.abs(self.calibrated))

    def misread(self, level: float) -> float:
        """The error of one reading of a noise of this level, as a share of it."""
        return min(math.sqrt(self.reading_error) / level, MOST_MISREAD) if self.reading_error else READING_ERROR

    def learn_from_try(self, played: np.ndarray, added: complex, level: float) -> None:
        """The speakers fell in, and this is what that added. The noise, of `level`, turned a little meanwhile."""
        self._correct(played, added - played @ self.now, (TURNED * level) ** 2)

    def learn_from_dip(self, played: np.ndarray, heard: complex, level: float) -> None:
        """The speakers played less for one reading, and this is what that took away."""
        self._correct(played, heard - played @ self.now, (TURNED * level / 2.0) ** 2)

    def learn_from_ripple(self, played: np.ndarray, heard: complex, ripple: np.ndarray, level: float) -> None:
        """A small change in what was played, and how what was heard changed with it.

        `ripple` is the part of the change made only to learn from. The rest answers earlier
        readings, their errors included, and would teach those errors.
        """
        self.reading_error = self.reading_error or (READING_ERROR * level) ** 2
        self.spread = self.spread + np.diag(CREEP**2 * self.size)
        surprise = heard - played @ self.now
        self._notice_trend(ripple, surprise)
        doubt = self._correct(ripple, surprise, self.reading_error)
        self.reading_error += 0.05 * (max(abs(surprise) ** 2 - doubt, 0.0) - self.reading_error)
        self.reading_error = max(self.reading_error, (0.003 * level) ** 2)

    def _notice_trend(self, ripple: np.ndarray, surprise: complex) -> None:
        """Surprises that keep pointing the same way are not reading errors: the paths have changed."""
        self.trend = MEMORY * self.trend + surprise * ripple.conj()
        self.trend_size = MEMORY * self.trend_size + float(np.linalg.norm(ripple)) ** 2
        chance = math.sqrt(self.reading_error * self.trend_size)
        if np.linalg.norm(self.trend) > CLEAR * chance:
            self.forget(FORGOTTEN)

    def _correct(self, played: np.ndarray, surprise: complex, error: float) -> float:
        """A Kalman correction. Returns how much of the squared surprise the paths' own spread explains."""
        shared = self.spread @ played.conj()
        doubt = float((played @ shared).real)
        self.now = self.now + shared * surprise / (doubt + error)
        self.spread = self.spread - np.outer(shared, shared.conj()) / (doubt + error)
        return doubt

    def forget(self, share: float) -> None:
        """Something changed: each path may now be off by this share of its size."""
        self.spread = np.diag(share**2 * self.size).astype(complex)
        self.trend, self.trend_size = np.zeros(2, dtype=complex), 0.0
