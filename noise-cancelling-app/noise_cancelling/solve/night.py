"""How loud the anti-tones may be while someone sleeps. Start at `NightLevel`, which bed mode calls at every reading.

The anti-tones fade in slowly, fade down for a while when the MacBook hears something that is not a hum
(rustling, a voice, a door), since the sleeper may be moving, and never play more than `MOST` times what the
measurement asked for, so a hum that is misread as louder cannot make them much louder.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

import numpy as np

from noise_cancelling.solve.ear_follow import FOLLOWING, TRY
from noise_cancelling.solve.steady_follow import SteadyFollower

MOST = 1.5  # times the measured anti-tone: +3.5 dB
START = TRY  # of the full anti-tone, after a silence
DUCKED = 0.5  # while something else is heard: -6 dB, which leaves 6 dB of quiet if the head has not moved
FADE_IN_SEC = 30.0  # from silent to full
FADE_OUT_SEC = 1.5  # and from full to silent
HOLD_SEC = 5.0  # stays ducked this long after the latest other sound
BAND_HZ = (1000.0, 8000.0)  # above every hum that is cancelled
RUSTLE = 3.0  # times the usual level in that band
USUAL_READINGS, LEAST_READINGS = 100, 10


def band_level(samples: np.ndarray, rate: int) -> float:
    """The size of what is heard in `BAND_HZ`."""
    spectrum = np.fft.rfft(samples * np.hanning(samples.size))
    hz = np.fft.rfftfreq(samples.size, 1.0 / rate)
    inside = spectrum[(hz >= BAND_HZ[0]) & (hz <= BAND_HZ[1])]
    return float(np.sqrt(np.sum(np.abs(inside) ** 2)) / samples.size)


class NightFollower(SteadyFollower):
    """A follower whose anti-tone is also scaled by `night_gain`."""

    night_gain = START

    def _play(self, wanted: np.ndarray, share: float = 1.0) -> None:
        share = min(share, self.night_gain) if share == TRY else share * self.night_gain
        super()._play(wanted, share)


class NightLevel:
    def __init__(self, clock: Callable[[], float]) -> None:
        self.clock = clock
        self.gain = START
        self.rustles = 0  # times it faded down
        self._usual: deque[float] = deque(maxlen=USUAL_READINGS)
        self._until = 0.0  # ducked until then
        self._last: float | None = None

    def limit(self, followers: list, levels: np.ndarray) -> None:
        """Hold each speaker to `MOST` times what the aim asks for at the noise's measured `levels`."""
        for follower, level in zip(followers, levels, strict=True):
            if asked := float(np.abs(follower.aim).max() * level):
                follower.limit = min(follower.limit, MOST * asked)

    def step(self, followers: list, other: float | None) -> None:
        """`other` is the latest `band_level` at the MacBook, or None where it cannot be heard."""
        now = self.clock()
        passed = 0.0 if self._last is None else now - self._last
        self._last = now
        if other is not None:
            self._hear(now, other)
        target = DUCKED if now < self._until else 1.0
        if self.gain > target:
            self.gain = max(target, self.gain - passed / FADE_OUT_SEC)
        else:
            self.gain = min(target, self.gain + passed / FADE_IN_SEC)
        if not any(follower.state == FOLLOWING for follower in followers):
            self.gain = min(self.gain, START)  # after a silence it fades in again
        for follower in followers:
            follower.night_gain = self.gain

    def _hear(self, now: float, other: float) -> None:
        if len(self._usual) >= LEAST_READINGS and other > RUSTLE * float(np.median(self._usual)):
            self.rustles += now >= self._until
            self._until = now + HOLD_SEC
        self._usual.append(other)  # a sound that stays becomes the usual one
