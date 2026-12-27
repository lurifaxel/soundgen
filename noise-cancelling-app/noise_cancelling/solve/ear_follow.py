"""Keep the anti-tone on the ears, listening with the MacBook microphone only.

The microphone hears the speakers louder than the noise, so a small change in how it hears them
(volume, lid, lost audio) looks like a different noise. Following that would make the anti-tone
grow until the speakers can go no further. `EarFollower` guards against it:

- It plays for a noise only a little louder than the one last heard without the speakers' help.
  When the noise seems to have become louder or quieter than that, it plays at part strength for one
  reading (a dip). That shows how much of what is heard comes from the speakers.
- When the noise seems to jump, or a dip does not add up, it falls silent and listens. It then tries
  at part strength, and only goes on if the microphone hears the speakers much as when calibrating.
- If it twice does not, it stays silent for good: `lost` says why.
- While it plays, its level goes up and down by a few percent. What the microphone makes of that
  shows small changes in the paths, which it corrects for (`speaker_paths.py`).
"""

from __future__ import annotations

import cmath
import math
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.solve.ear_aim import Reference
from noise_cancelling.solve.speaker_paths import SpeakerPaths

QUIET_SHARE = 0.3  # of the level at the start: below this there is no pitch to follow
GONE_SHARE = 0.1  # and below this no noise to cancel
MAX_DRIFT_CHANGE = 2.0 * np.pi * 1.0  # rad/s from the calibrated pitch

LOUDER, QUIETER = 1.1, 0.8  # of the level last heard without the speakers: outside these, check again
CLEARLY = 3.0  # times the error of one reading, which is allowed on top
SUDDEN = 0.5  # change in the noise from one reading to the next, as a share of it. Less cannot run away.
TRY = 0.5  # share of the anti-tone played first after a silence
TRUST = 0.25  # change in what the microphone hears of the speakers that the aim still survives
MISREAD = 0.05  # error in each speaker's path that says nothing: the two may nearly cancel at the microphone
SLACK = 0.1  # of the noise: what readings may be off by before they count against the paths
STEADY = 0.4  # change from the silence before a try to that after it, up to which the noise between them is known
RIPPLE = 0.05  # how far at most the level goes up and down to keep checking the paths
RIPPLE_OF_ERROR, RIPPLE_LEAST = 2.0, 0.01  # less where the readings are better: times the error of one, but no less
DIP = 0.5  # share by which it plays less for one reading, to see whether the noise really changed its level
DIP_AGREES = 0.35  # difference in the noise, worked out with and without the paths, that a dip lets pass
SETTLED = 4  # corrections in a row after which earlier checks are forgotten
FREE_CHECKS, LONGEST_WAIT = 3, 32  # more checks than this without settling double the silence, up to so many readings
LOST = ("the MacBook microphone no longer hears the speakers as it did when calibrating "
        "(volume, lid, something moved, or lost audio). Calibrate again.")

SILENT, TRYING, FOLLOWING, DIPPING = "silent", "trying", "following", "dipping"


@dataclass(frozen=True)
class Reading:
    time: float
    heard: complex
    played: np.ndarray
    ripple: np.ndarray  # the part of it made to test the paths

    def turned_back(self, drift: float) -> Reading:
        turn = cmath.exp(-1j * drift * self.time)
        return Reading(self.time, self.heard * turn, self.played * turn, self.ripple * turn)


class EarFollower:
    """Feed it each new window; it returns what the speakers should play from then on.

    The commands turn with the noise: at time `t` they are `held * exp(1j * drift * t)`.
    They never exceed `limit`, so what is subtracted from the microphone is what was played.

    A noise that stops leaves nothing to follow: the speakers fall silent, and the pitch
    is kept as it was until the noise is back.
    """

    max_drift_change = MAX_DRIFT_CHANGE
    caution = 0.0  # how much the aim holds the speakers back (`ear_aim.aim`)
    gone_share = GONE_SHARE  # of the level at the start: below this there is no noise to cancel

    @classmethod
    def announce(cls, say: Callable[[str], object]) -> None:
        """What is said as following at the ears begins."""
        say("Quiet at your ears. p moves it to the phone, b l r choose the ears, c checks, a aims again, q stops.")

    @staticmethod
    def takes_key(line: str, say: Callable[[str], object]) -> bool:
        """Whether a key pressed while following is the follower's own, and dealt with."""
        return False

    def __init__(self, reference: Reference, aim: np.ndarray, limit: float, *, step_size: float = 0.7,
                 drift_gain: float = 0.3) -> None:
        self.reference = reference
        self.aim = aim
        self.limit = limit
        self.step_size = step_size
        self.drift_gain = drift_gain
        self.drift = reference.drift
        self.level = 0.0  # of the noise when following began
        self.held = np.zeros(len(reference.paths), dtype=complex)
        self.previous: tuple[float, complex] | None = None  # time and noise, turned back by the drift
        self.lost = ""  # why it fell silent for good
        self.muted = False  # left alone from here on, while other tones go on
        self.state = SILENT
        self.paths = SpeakerPaths(reference.paths)
        self.heard_level = 0.0  # of the noise, when last heard without the speakers' help
        self._wanted = np.zeros_like(self.held)  # `held` without the ripple
        self._readings: deque[Reading] = deque(maxlen=4)
        self._turning: deque[float] = deque(maxlen=3)  # rad/s the noise turned within each window
        self._ripple = np.random.default_rng(1)
        self._doubts = 0  # times in a row that the speakers were not heard as calibrated
        self._since_check = 0  # corrections
        self._checks = 0  # in silence, without settling in between
        self._wait = 0  # readings to stay silent for
        self._dying_away = False  # the next reading may still hold the end of what played

    @property
    def checking(self) -> bool:
        """Silent or at part strength for a moment, to listen to the noise. A few more readings end this."""
        return not self.lost and self.state != FOLLOWING and self.heard_level > self.gone_share * self.level

    @property
    def noise_gone(self) -> bool:
        """Silent because there is nothing to cancel any more."""
        return self.state == SILENT and 0.0 < self.level and self.heard_level <= self.gone_share * self.level

    def commands(self, time_sec: float) -> np.ndarray:
        wanted = self.held * cmath.exp(1j * self.drift * time_sec)
        return wanted * np.minimum(1.0, self.limit / np.maximum(np.abs(wanted), 1e-12))

    def turn(self) -> None:
        """Play the aim as it is now, on the noise as last read, without waiting for the next reading.

        Call it between readings: a change within one would be taken for a change in the noise.
        """
        if self.state == FOLLOWING and self.previous and not self.lost:
            self._play(self.aim * self.previous[1], self._share())

    def _share(self) -> float:
        """How much of the aim to play while following."""
        return 1.0

    def pause(self) -> None:
        """Fall silent, and check the paths again before going on. For when nobody will call `update`."""
        self._readings.clear()
        self._turning.clear()
        self.previous = None
        self._fall_silent()

    def stop(self, reason: str) -> None:
        """Fall silent for good."""
        self.lost = self.lost or reason
        self._fall_silent()

    def mute(self) -> None:
        """Play nothing on this tone from here on. Unlike `stop`, it says nothing is wrong with the desk."""
        self.muted = True
        self._play(np.zeros_like(self.held))

    def update(self, time_sec: float, heard: complex, late: tuple[float, complex] | None = None) -> None:
        """`heard` is the tone over a window centred at `time_sec`, `late` the time and tone of its end.

        Readings a time apart cannot tell pitches apart that differ by one turn in that time.
        What the noise did within one window can.
        """
        if self.lost:
            return
        if not cmath.isfinite(heard):
            self.pause()
            return
        self._note_turning(time_sec, heard, late)
        ripple = (self.held - self._wanted) * cmath.exp(1j * self.drift * time_sec)
        self._readings.append(Reading(time_sec, complex(heard), self.commands(time_sec), ripple))
        {
            SILENT: self._heard_in_silence,
            TRYING: self._heard_at_part_strength,
            FOLLOWING: self._keep_following,
            DIPPING: self._heard_in_a_dip,
        }[self.state]()

    def _note_turning(self, time_sec: float, heard: complex, late: tuple[float, complex] | None) -> None:
        if late is None or late[0] <= time_sec or not cmath.isfinite(late[1]):
            return
        first = self.paths.noise(heard, self.commands(time_sec))
        second = self.paths.noise(late[1], self.commands(late[0]))
        if min(abs(first), abs(second)) > 0.0 and min(abs(first), abs(second)) >= QUIET_SHARE * self.level:
            self._turning.append(cmath.phase(second / first) / (late[0] - time_sec))

    def _heard_in_silence(self) -> None:
        """What is heard is the noise and nothing else, once what played before has died away."""
        if self._dying_away:
            self._dying_away = False
            self._readings.pop()
            return
        latest = self._readings[-1]
        self.heard_level = abs(latest.heard)
        self.level = self.level or self.heard_level
        noise = self._note_noise(latest.time, latest.heard)
        if self._wait > 0:
            self._wait -= 1
            return
        self._judge_the_try()
        if not self.lost and self.heard_level > self.gone_share * self.level:
            self._play(self.aim * noise, TRY)
            self.state = TRYING

    def _heard_at_part_strength(self) -> None:
        before, now = (reading.turned_back(self.drift) for reading in list(self._readings)[-2:])
        added = now.heard - before.heard
        if not self._as_calibrated(now.played, added, SLACK * self.heard_level):
            # Or the noise changed meanwhile. Listen to it for two readings, which also show its pitch, then judge.
            self._fall_silent(wait=1)
            return
        self.paths.learn_from_try(now.played, added, self.heard_level)
        self._doubts, self._since_check = 0, 0
        self.state = FOLLOWING
        noise = self._note_noise(now.time, self._noise())
        self._play(self.aim * noise)

    def _judge_the_try(self) -> None:
        """Compare a doubtful try with the noise before and after it, both heard in silence."""
        if len(self._readings) < 4 or [bool(r.played.any()) for r in self._readings] != [False, True, False, False]:
            return
        before, tried, after = (reading.turned_back(self.drift) for reading in list(self._readings)[:3])
        if min(abs(before.heard), abs(after.heard)) < GONE_SHARE * self.level:
            return
        change = after.heard / before.heard
        if abs(change - 1.0) > STEADY:
            return
        between = before.heard * change ** ((tried.time - before.time) / (after.time - before.time))
        slack = (SLACK + abs(change - 1.0) / 2.0) * abs(between)
        self._doubts = 0 if self._as_calibrated(tried.played, tried.heard - between, slack) else self._doubts + 1
        if self._doubts > 1:
            self.stop(LOST)

    def _keep_following(self) -> None:
        self._since_check += 1
        if self._since_check == SETTLED:
            self._checks = 0
        self._learn_from_ripple()
        if self._is_sudden():
            self._check_in_silence()
        elif self._is_far():
            self._play(self._wanted, 1.0 - DIP)
            self.state = DIPPING
        else:
            self._go_on()

    def _heard_in_a_dip(self) -> None:
        """The change to part strength shows what the speakers add, and so what the noise is without them."""
        full, dip = (reading.turned_back(self.drift) for reading in list(self._readings)[-2:])
        noise = dip.heard - (full.heard - dip.heard) * (1.0 - DIP) / DIP
        self.paths.learn_from_dip(full.played - dip.played, full.heard - dip.heard, self.heard_level)
        if abs(noise - self.paths.noise(dip.heard, dip.played)) > DIP_AGREES * abs(noise) or self._is_sudden():
            self._check_in_silence()
            return
        self.heard_level = abs(noise)
        self.state = FOLLOWING
        self._go_on()

    def _go_on(self) -> None:
        noise = self._note_noise(self._readings[-1].time, self._noise())
        misread = RIPPLE_OF_ERROR * self.paths.misread(self.heard_level)
        ripple = min(max(misread, RIPPLE_LEAST), RIPPLE) * self._ripple.choice((-1.0, 1.0))
        self._play(self._wanted + self.step_size * (self.aim * noise - self._wanted), 1.0 + ripple)

    def _check_in_silence(self) -> None:
        self.paths.forget(TRUST)
        self._checks += 1
        self._fall_silent(wait=min(2 ** max(self._checks - FREE_CHECKS, 0), LONGEST_WAIT) - 1)

    def _learn_from_ripple(self) -> None:
        """The middle of three readings against the mean of the others. A noise that changes evenly drops out."""
        if len(self._readings) < 3:
            return
        first, middle, last = (reading.turned_back(self.drift) for reading in list(self._readings)[-3:])
        played, heard, ripple = (getattr(middle, part) - (getattr(first, part) + getattr(last, part)) / 2.0
                                 for part in ("played", "heard", "ripple"))
        self.paths.learn_from_ripple(played, heard, ripple, self.heard_level)

    def _is_sudden(self) -> bool:
        """The noise seems to have jumped since the last reading, or the paths to have left the calibration."""
        latest = self._readings[-1].turned_back(self.drift)
        noise = self.paths.noise(latest.heard, latest.played)
        before = self.previous[1]
        return (abs(noise - before) > SUDDEN * abs(before)
                or not self._as_calibrated(latest.played, latest.played @ self.paths.now, SLACK * abs(noise)))

    def _is_far(self) -> bool:
        """The noise seems to have become louder or quieter since it was last heard without the speakers."""
        level = abs(self._noise()) / self.heard_level
        misread = CLEARLY * self.paths.misread(self.heard_level)
        return not QUIETER - misread < level < LOUDER + misread

    def _as_calibrated(self, played: np.ndarray, added: complex, slack: float) -> bool:
        expected = played @ self.paths.calibrated
        allowed = TRUST * abs(expected) + MISREAD * self.paths.apart(played)
        return abs(added - expected) <= allowed + slack

    def _noise(self) -> complex:
        latest = self._readings[-1]
        return self.paths.noise(latest.heard, latest.played)

    def _note_noise(self, time_sec: float, noise: complex) -> complex:
        """Correct the pitch by this reading and return it turned back by the corrected drift."""
        self._trim_drift(time_sec, noise * cmath.exp(-1j * self.drift * time_sec))
        turned_back = noise * cmath.exp(-1j * self.drift * time_sec)
        self.previous = (time_sec, turned_back)
        return turned_back

    def _trim_drift(self, time_sec: float, turned_back: complex) -> None:
        """Noise that keeps turning after the drift is taken out means the drift is off."""
        if self.previous is None or time_sec <= self.previous[0]:
            return
        then, before = self.previous
        if min(abs(before), abs(turned_back)) == 0.0 or min(abs(before), abs(turned_back)) < QUIET_SHARE * self.level:
            return
        gain = 1.0 if self.state == SILENT else self.drift_gain
        apart = time_sec - then
        turned = cmath.phase(turned_back / before)
        if self._turning:  # whole turns in between, from how fast it turned within the windows
            expected = (float(np.median(self._turning)) - self.drift) * apart
            turned += 2.0 * math.pi * round((expected - turned) / (2.0 * math.pi))
        change = gain * turned / apart
        lowest, highest = (self.reference.drift + sign * self.max_drift_change for sign in (-1.0, 1.0))
        change = float(np.clip(self.drift + change, lowest, highest)) - self.drift
        self.drift += change
        self._wanted = self._wanted * cmath.exp(-1j * change * time_sec)  # no jump in what plays now

    def _play(self, wanted: np.ndarray, share: float = 1.0) -> None:
        room = self.limit / (1.0 + RIPPLE)
        if self.muted:
            wanted = np.zeros_like(self.held)
        self._wanted = wanted * np.minimum(1.0, room / np.maximum(np.abs(wanted), 1e-12))
        self.held = share * self._wanted

    def _fall_silent(self, wait: int = 0) -> None:
        """Stay silent for `wait` readings more than the one needed to hear the noise."""
        self.state = SILENT
        self._wait = wait
        self._dying_away = self._dying_away or bool(self.held.any())
        self._play(np.zeros_like(self.held))
