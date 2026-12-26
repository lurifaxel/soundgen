"""Follow the noise by its turning alone, at the level it had in silence. Start at `SteadyFollower`.

`EarFollower` corrects its level and what it knows of the speakers' paths at every reading. The anti-tone is
louder at the MacBook microphone than the noise, so each misreading moves the command, and at 100 Hz that cost
8 dB in three minutes where `scripts/hold_test.py`, which only turns a fixed command, lost 3. This one does the
same: after the first try has shown the speakers are heard as calibrated, the level and the paths are left as
they are, and only the noise's turn, fitted over the last seconds, is followed.

The level cannot grow, so it cannot run away. A noise that stays much louder or quieter for a few seconds is
listened to in silence again, which sets the level anew.

The pitch is only corrected by that fit. `EarFollower` also corrects it from one reading to the next, counting
whole turns in between by how fast the noise turned within a window. In live mode a window with the sound
fading in made that wild: on the Macs the pitch jumped by 0.35 Hz after switching back on, and the anti-tone
came out at any phase. `LiveFollower` is `EarFollower` without that counting, and with a narrow range.
"""

from __future__ import annotations

import cmath
import math
from collections import deque

import numpy as np

from noise_cancelling.solve.ear_follow import EarFollower

FIT_SEC = 10.0  # the noise's turning is fitted over this much, and carried forward
FIT_LEAST_SEC = 4.0  # before this much has been heard, the pitch is kept as it was
LOW, HIGH = 0.6, 1.6  # of the level heard in silence: outside these for a while, listen again
AWAY_READINGS = 5
# Of the paths' power. On a measured head at 150 Hz an exact aim sat at the speakers' ceiling; this takes about
# three quarters of that output, gives up a dB or so on paper and loses less to a path 10% off.
LIVE_CAUTION = 0.03
LIVE_GONE_SHARE = 0.3  # of the noise at the start: a quiet room is above a tenth of a tone that has stopped
GONE_READINGS = 2  # in a row this low, and it falls silent at once
# rad/s from the calibrated pitch, in live mode. The noise's own pitch moved a few hundredths of this.
LIVE_DRIFT_CHANGE = 0.5


class LiveFollower(EarFollower):
    max_drift_change = LIVE_DRIFT_CHANGE
    caution = LIVE_CAUTION
    gone_share = LIVE_GONE_SHARE

    def _note_turning(self, time_sec: float, heard: complex, late: tuple[float, complex] | None) -> None:
        """Nothing: readings in live mode are too close together for whole turns to hide between them."""


class SteadyFollower(LiveFollower):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._turns: deque[tuple[float, float]] = deque()  # time, the noise's phase, unwrapped
        self._levels: deque[float] = deque(maxlen=AWAY_READINGS)  # of the noise, as a share of that in silence

    def _trim_drift(self, time_sec: float, turned_back: complex) -> None:
        """Nothing: the pitch follows from `_fit` alone."""

    def _keep_following(self) -> None:
        latest = self._readings[-1]
        noise = self.paths.noise(latest.heard, latest.played)
        self._levels.append(abs(noise) / self.heard_level)
        lately = list(self._levels)[-GONE_READINGS:]
        if len(lately) == GONE_READINGS and max(lately) * self.heard_level <= self.gone_share * self.level:
            self._fall_silent()
            return
        if len(self._levels) == AWAY_READINGS and not LOW < float(np.median(self._levels)) < HIGH:
            self._fall_silent()
            return
        phase = self._fit(latest.time, noise)
        turned_back = self.heard_level * cmath.exp(1j * (phase - self.drift * latest.time))
        self.previous = (latest.time, turned_back)
        self._play(self.aim * turned_back)

    def _fit(self, time_sec: float, noise: complex) -> float:
        """The noise's phase now, from a straight line through the last readings, whose slope is the pitch."""
        phase = cmath.phase(noise)
        if self._turns:
            then, last = self._turns[-1]
            expected = last + self.drift * (time_sec - then)
            phase = expected + (phase - expected + math.pi) % (2.0 * math.pi) - math.pi
        self._turns.append((time_sec, phase))
        while self._turns[0][0] < time_sec - FIT_SEC:
            self._turns.popleft()
        times, phases = (np.array(column) for column in zip(*self._turns, strict=True))
        if times[-1] - times[0] < FIT_LEAST_SEC:
            return float(np.mean(phases + self.drift * (time_sec - times)))
        slope, at_now = np.polyfit(times - time_sec, phases, 1)
        lowest, highest = (self.reference.drift + sign * self.max_drift_change for sign in (-1.0, 1.0))
        self.drift = float(np.clip(slope, lowest, highest))
        return float(at_now)

    def _fall_silent(self, wait: int = 0) -> None:
        self._turns.clear()
        self._levels.clear()
        super()._fall_silent(wait)

