"""Hold the anti-tone on the noise heard in silence, and move it only when the noise surely has. `SteadyFollower`.

`EarFollower` corrects its level and what it knows of the speakers' paths at every reading. The anti-tone is
louder at the MacBook microphone than the noise, so each misreading moves the command, and at 100 Hz that cost
8 dB in three minutes where `scripts/hold_test.py`, which only turns a fixed command, lost 3. This one keeps
the level heard in silence and, as that script does, turns it at the noise's pitch.

What the microphone hears while the speakers play tells the noise's phase only roughly: 0.1 to 0.3 rad off on
the Macs, which cost about 10 dB at a propped phone. So the offset seen in the first seconds is taken off, and
the phase is moved only when what is heard stays `MOVED` from the held one. The pitch comes from the silences
it has heard, or else from a fit at such a move.

A noise that swells and turns faster than that can be followed would be made louder by its anti-tone. So each
reading says how well the held tone fits the noise, and where the fit is poor it plays less, down to nothing.

The MacBook does not hear its speakers quite alike at every loudness, and it hears them far louder than a faint
tone's noise: a path a fifth off made such a noise read as 1.8 times too loud, so its anti-tone cut out, tried
again and cut out (axel's buzz, 2026-12-26). So each try after a silence says how the speakers are heard now,
and a level counts as changed only beyond what a path still a little off would explain. `why` says what
silenced a tone.

The level cannot grow, so it cannot run away. A noise that stays much louder or quieter for a few seconds is
listened to in silence again, which sets the level anew.

A hum of near tones, or a recorded one, changes by itself between a silence and the try after it, which looked
like speakers not heard as calibrated: the anti-tone came and went (axel's Mac, 2026-12-27). So a try is allowed
to be off by as much as the noise has changed from one silence to the next, up to `WANDER_MOST`.

The pitch is not corrected from one reading to the next. `EarFollower` does that, counting whole turns in
between by how fast the noise turned within a window. In live mode a window with the sound fading in made that
wild: on the Macs the pitch jumped by 0.35 Hz after switching back on, and the anti-tone came out at any phase.
`LiveFollower` is `EarFollower` without that counting, and with a narrow range.
"""

from __future__ import annotations

import cmath
import math
from collections import deque

import numpy as np

from noise_cancelling.solve.ear_follow import FOLLOWING, TRYING, EarFollower

LEARN_SEC = 2.5  # of following, in which the offset of what is heard from the silence is learnt
MOVED = 0.25  # rad from the held phase, for `RECENT_SEC`, and the noise is taken to have moved
RECENT_SEC = 3.0
# Times the noise that the anti-tone may be at the MacBook microphone for the noise still to be read under it. At 16
# times, what was left after taking its own sound away was mostly error, and the timing jumped about (axel, 100 Hz).
FOLLOW_AT_MOST = 3.0
MOVE_MOST = 1.0  # rad: a move further than this, where `slew` is set, is taken for a misreading
FIT_SEC = 10.0  # at a move, the noise's turning is fitted over this much
FIT_LEAST_SEC = 4.0  # before this much has been heard, the pitch is kept as it was
LEVELS = 9  # silent readings, the middle one of which is the level played: one louder moment does not set it
SILENCES_SEC = 60.0  # silences this recent give the pitch,
APART_SEC = 5.0  # once the first and last of them are this far apart
SILENT_RIPPLE = 0.2  # rad at most that they may be off a straight line,
SILENT_CHANGE = 0.1  # and rad/s at most that their pitch may be from the calibrated one
RESTARTED = 0.8  # rad from where the silences before put it: a new tone, so they are forgotten
LOW, HIGH = 0.6, 1.6  # of the level heard in silence: outside these for a while, listen again
AWAY_READINGS = 5
# Of the paths' power. On a measured head at 150 Hz an exact aim sat at the speakers' ceiling; this takes about
# three quarters of that output, gives up a dB or so on paper and loses less to a path 10% off.
LIVE_CAUTION = 0.03
LIVE_GONE_SHARE = 0.3  # of the noise at the start: a quiet room is above a tenth of a tone that has stopped
GONE_READINGS = 2  # in a row this low, and it falls silent at once
# rad/s from the calibrated pitch, in live mode. The noise's own pitch moved a few hundredths of this.
LIVE_DRIFT_CHANGE = 0.5
FIT_READINGS = 10  # how well the held tone fits the noise is judged over this many,
FULL_FIT = 0.85  # and from this fit up it is played in full: a misread phase alone takes a steady tone to 0.9
LEAST_FIT = 0.4  # below this it is not played
HEARD_TRUST = 0.4  # how far from the speaker test a try may say the speakers are heard, and be believed
TRIES_KEPT = 5  # whose middle is taken
PATH_DOUBT = 0.1  # of what the speakers add, that a reading of the noise may be off by while they play
WANDER_MOST = 0.25  # of the noise's level: how far a try may be off because the noise changes by itself
WANDER_APART_SEC = 3.0  # silences this close say how much it does,
WANDER_KEPT = 9  # the middle of this many of them


# Listened to in silence where the hum is heard badly, to know its pitch well enough to play against it unheard.
SILENT_READINGS, SILENT_APART_SEC, SILENT_WINDOW_SEC = 20, 0.5, 0.3
PITCH_DOUBT_HZ, LISTEN_MORE = 0.0005, 2  # a pitch less sure than this is listened to again, at most so often
SLEW = math.radians(8.0)  # per second, of a correction while the person listens
FAINT_AT_MAC = 10.0 ** (-70.0 / 20.0)  # amplitude, of full scale


def silent_readings(rig, followers: list, tone: int, count: int) -> tuple[np.ndarray, np.ndarray]:
    """Silence every speaker, then `count` readings of the noise alone: when, and what."""
    rig.play(np.zeros((len(followers), 2), dtype=complex))
    times, heard = [], []
    for _ in range(count + 2):
        rig.sleep(SILENT_APART_SEC)
        phasors, at = rig.mac_tones(SILENT_WINDOW_SEC)
        times.append(at)
        heard.append(phasors[tone])
    return np.array(times[2:]), np.array(heard[2:])  # not the sound still dying away


def listen_in_silence(rig, followers: list, tone: int) -> None:
    """Have the follower hold the noise as heard in silence, listening longer while its pitch is unsure."""
    follower = followers[tone]
    follower.hold_from(*silent_readings(rig, followers, tone, SILENT_READINGS))
    for _ in range(LISTEN_MORE):
        if follower.pitch_doubt_hz() <= PITCH_DOUBT_HZ:
            break
        follower.hear_again(*silent_readings(rig, followers, tone, SILENT_READINGS))


class LiveFollower(EarFollower):
    max_drift_change = LIVE_DRIFT_CHANGE
    caution = LIVE_CAUTION
    gone_share = LIVE_GONE_SHARE

    def _note_turning(self, time_sec: float, heard: complex, late: tuple[float, complex] | None) -> None:
        """Nothing: readings in live mode are too close together for whole turns to hide between them."""


class SteadyFollower(LiveFollower):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._silences: list[tuple[float, float]] = []  # time, the noise's phase, unwrapped
        self._loudness: deque[float] = deque(maxlen=LEVELS)  # of the noise in the latest silences
        self._lock = (0.0, 0.0)  # time, and the phase held from then on at the pitch `drift`
        self._since: float | None = None  # when following began
        self._offsets: list[float] = []  # of what is heard from the held phase, at the start
        self._turns: deque[tuple[float, float]] = deque()  # time, the noise's phase, unwrapped, offset taken off
        self._levels: deque[float] = deque(maxlen=AWAY_READINGS)  # of the noise, as a share of that in silence
        # Of the held tone, the share that would have left least of each latest reading of the noise.
        self._fits: deque[float] = deque(maxlen=FIT_READINGS)
        self._heard_as: deque[complex] = deque(maxlen=TRIES_KEPT)  # of the speaker test's paths, as tries said
        self.why = ""  # what silenced it last, or "" while it plays
        self.holding = False  # someone is moving the aim by hand (`aim_to`): play it, and judge nothing
        self._listened: list[tuple[float, float]] = []  # time, phase: what `hold_from` and `hear_again` heard
        self.slew = math.inf  # rad/s at most that the timing of what plays is corrected
        self._played: tuple[float, float] | None = None  # time and timing last played
        self._silent_before = None  # the latest reading of the noise alone
        self._wander: deque[float] = deque(maxlen=WANDER_KEPT)  # changes from one silence to the next

    def _trim_drift(self, time_sec: float, turned_back: complex) -> None:
        """Nothing: the pitch follows from the silences and `_move` alone."""

    def _held(self, time_sec: float) -> float:
        then, phase = self._lock
        return phase + self.drift * (time_sec - then)

    def _near(self, phase: float, expected: float) -> float:
        return expected + (phase - expected + math.pi) % (2.0 * math.pi) - math.pi

    def _heard_in_silence(self) -> None:
        if not self._dying_away:
            self._note_wander()
            self._note_silence(self._readings[-1].time, self._readings[-1].heard)
        super()._heard_in_silence()

    def _note_wander(self) -> None:
        now, before = self._readings[-1], self._silent_before
        self._silent_before = now
        if before and self.level and 0.0 < now.time - before.time <= WANDER_APART_SEC:
            change = now.turned_back(self.drift).heard - before.turned_back(self.drift).heard
            self._wander.append(abs(change) / self.level)

    def _as_calibrated(self, played: np.ndarray, added: complex, slack: float) -> bool:
        """A try after a silence may also be off by what the noise changes by itself."""
        if self.state == TRYING and self._wander:
            slack += min(WANDER_MOST, float(np.median(self._wander))) * self.level
        return super()._as_calibrated(played, added, slack)

    def _note_silence(self, time_sec: float, heard: complex) -> None:
        """What is heard now is the noise alone: hold its phase, and take the pitch from the silences so far."""
        if abs(heard) <= self.gone_share * self.level:
            return
        self._note_loudness(abs(heard))
        phase = cmath.phase(heard)
        while self._silences and self._silences[0][0] < time_sec - SILENCES_SEC:
            self._silences.pop(0)
        if self._silences:
            then, last = self._silences[-1]
            expected = last + self.drift * (time_sec - then)
            phase = self._near(phase, expected)
            if abs(phase - expected) > RESTARTED:
                self._silences.clear()
        self._silences.append((time_sec, phase))
        self._lock = (time_sec, phase)
        times, phases = (np.array(column) for column in zip(*self._silences, strict=True))
        if times[-1] - times[0] >= APART_SEC:
            slope, at_now = np.polyfit(times - time_sec, phases, 1)
            if np.std(phases - at_now - slope * (times - time_sec)) <= SILENT_RIPPLE:
                change = np.clip(slope - self.reference.drift, -SILENT_CHANGE, SILENT_CHANGE)
                self.drift = self._within(self.reference.drift + float(change))

    def _note_loudness(self, loudness: float) -> None:
        if self._loudness and not LOW < loudness / float(np.median(self._loudness)) < HIGH:
            self._loudness.clear()  # a new level, not a louder moment
        self._loudness.append(loudness)

    def _within(self, drift: float) -> float:
        lowest, highest = (self.reference.drift + sign * self.max_drift_change for sign in (-1.0, 1.0))
        return float(np.clip(drift, lowest, highest))

    def _learn_how_heard(self) -> None:
        """What the try added, against what the speaker test says it would: the paths are turned by that."""
        before, now = (reading.turned_back(self.drift) for reading in list(self._readings)[-2:])
        expected = now.played @ self.reference.paths
        if abs(expected) > 0.0 and abs((ratio := (now.heard - before.heard) / expected) - 1.0) <= HEARD_TRUST:
            self._heard_as.append(complex(ratio))
        if self._heard_as:
            middle = complex(np.median(np.real(self._heard_as)), np.median(np.imag(self._heard_as)))
            self.paths.calibrated = self.reference.paths * middle
            self.paths.now = self.paths.calibrated.copy()

    def _heard_at_part_strength(self) -> None:
        self._learn_how_heard()
        super()._heard_at_part_strength()
        if self.state != FOLLOWING:
            self.why = "the speakers were not heard as at the speaker test"
        else:
            self._play_at(self._readings[-1].time, self._held(self._readings[-1].time))

    def _play_at(self, time_sec: float, phase: float) -> None:
        level = float(np.median(self._loudness)) if self._loudness else self.heard_level
        self.why = "" if self._worth() else "the tone does not fit the noise"
        if math.isfinite(self.slew) and self._played:
            then, last = self._played
            expected = last + self.drift * (time_sec - then)
            step = self.slew * max(0.0, time_sec - then)
            phase = expected + max(-step, min(step, self._near(phase, expected) - expected))
        self._played = (time_sec, phase)
        turned_back = level * cmath.exp(1j * (phase - self.drift * time_sec))
        self.previous = (time_sec, turned_back)
        self._play(self.aim * turned_back, self._worth())

    def _share(self) -> float:
        return self._worth()

    def _worth(self) -> float:
        """How much of the held tone is worth playing: all of it where it fits the noise, none where it does not."""
        if not self._fits:
            return 1.0
        fit = float(np.mean(self._fits))
        if fit < LEAST_FIT:
            return 0.0
        return 1.0 if fit >= FULL_FIT else fit

    def _keep_following(self) -> None:
        latest = self._readings[-1]
        if self.holding:  # the command is being changed within readings, so they say nothing about the noise
            self._levels.clear()
            self._play_at(latest.time, self._held(latest.time))
            return
        noise = self.paths.noise(latest.heard, latest.played)
        self._levels.append(abs(noise) / self.heard_level)
        lately = list(self._levels)[-GONE_READINGS:]
        if len(lately) == GONE_READINGS and max(lately) * self.heard_level <= self.gone_share * self.level:
            self.why = "the noise has gone"
            self._fall_silent()
            return
        doubt = PATH_DOUBT * abs(latest.played @ self.paths.now) / self.heard_level
        if len(self._levels) == AWAY_READINGS and not LOW - doubt < float(np.median(self._levels)) < HIGH + doubt:
            self.why = f"the noise reads {float(np.median(self._levels)):.1f} times as loud as in silence"
            self._fall_silent()
            return
        self._note_fit(latest.time, noise)  # against what was playing, so before the held phase moves
        self._judge_phase(latest.time, cmath.phase(noise))
        self._play_at(latest.time, self._held(latest.time))

    def _judge_phase(self, time_sec: float, phase: float) -> None:
        """Move the held phase if what is heard has stayed away from it."""
        held = self._held(time_sec)
        phase = self._near(phase, held)
        self._since = time_sec if self._since is None else self._since
        if time_sec - self._since < LEARN_SEC:
            self._offsets.append(phase - held)
            return
        self._turns.append((time_sec, phase - float(np.median(self._offsets))))
        while self._turns[0][0] < time_sec - FIT_SEC:
            self._turns.popleft()
        recent = [heard - self._held(then) for then, heard in self._turns if then > time_sec - RECENT_SEC]
        if time_sec - self._turns[0][0] >= RECENT_SEC * 0.6 and abs(float(np.median(recent))) > MOVED:
            self._move(time_sec, float(np.median(recent)))

    def _note_fit(self, time_sec: float, noise: complex) -> None:
        """How much of the tone as held would have been best against this reading of the noise."""
        held = float(np.median(self._loudness)) if self._loudness else self.heard_level
        offset = float(np.median(self._offsets)) if self._offsets else 0.0  # 0 until learnt: it costs a few percent
        self._fits.append(abs(noise) / held * math.cos(cmath.phase(noise) - offset - self._held(time_sec)))

    def _move(self, time_sec: float, away: float) -> None:
        """Take up the noise where it is now heard, and its pitch if enough has been heard to tell."""
        if math.isfinite(self.slew) and abs(away) > MOVE_MOST:
            self._turns.clear()
            return
        times, phases = (np.array(column) for column in zip(*self._turns, strict=True))
        if times[-1] - times[0] < FIT_LEAST_SEC:
            self._lock = (time_sec, self._held(time_sec) + away)
            return
        slope, at_now = np.polyfit(times - time_sec, phases, 1)
        self.drift = self._within(slope)
        self._lock = (time_sec, float(at_now))

    def hold_from(self, times: np.ndarray, heard: np.ndarray) -> None:
        """Take the noise's pitch, timing and level from readings in silence, and from here play against them without
        listening (`holding`). For a microphone that cannot read the noise while the speakers play."""
        phases = np.unwrap(np.angle(heard))
        slope, at_last = np.polyfit(times - times[-1], phases, 1)
        self.drift = self._within(float(slope))
        self._lock = (float(times[-1]), float(at_last))
        self.heard_level = float(np.median(np.abs(heard)))
        self._loudness.clear()
        self._loudness.append(self.heard_level)
        self.previous = (float(times[-1]), self.heard_level * cmath.exp(1j * (at_last - self.drift * times[-1])))
        self.state, self.holding = FOLLOWING, True
        self._listened = list(zip(times.tolist(), phases.tolist(), strict=True))

    def hear_again(self, times: np.ndarray, heard: np.ndarray) -> float:
        """Further readings in silence while `holding`. Returns how far the noise had slipped from the held phase,
        in rad, and takes pitch and timing from everything heard so far: the longer apart, the truer."""
        expected = np.array([self._held(at) for at in times])
        slipped = np.angle(heard * np.exp(-1j * expected))
        self._listened += zip(times.tolist(), (expected + slipped).tolist(), strict=True)
        at, phases = (np.array(column) for column in zip(*self._listened, strict=True))
        slope, at_last = np.polyfit(at - at[-1], phases, 1)
        self.drift = self._within(float(slope))
        self._lock = (float(at[-1]), float(at_last))
        return float(np.median(slipped))

    def drowns(self) -> bool:
        """Whether the anti-tone is so much louder than the noise at the MacBook that nothing read under it can be
        trusted."""
        return bool(abs(np.dot(self.aim, self.paths.now)) > FOLLOW_AT_MOST)

    def pitch_doubt_hz(self) -> float:
        """How far off the pitch from the silences may well be: the standard error of its fit."""
        at, phases = (np.array(column) for column in zip(*self._listened, strict=True))
        spread = at - at.mean()
        left = phases - phases.mean() - spread * np.dot(spread, phases) / np.dot(spread, spread)
        return float(np.sqrt(np.sum(left**2) / (len(at) - 2) / np.dot(spread, spread)) / (2.0 * math.pi))

    def followed_phase(self, time_sec: float) -> float:
        """The phase the noise is taken to have at `time_sec`, in rad."""
        return float(np.angle(np.exp(1j * self._held(time_sec))))

    def aim_to(self, aim: np.ndarray) -> None:
        """Another aim while following: it changes what is heard, so the offset of that is learnt anew."""
        self.aim = aim
        self._offsets.clear()
        self._turns.clear()
        self._since = None

    def _fall_silent(self, wait: int = 0) -> None:
        self._turns.clear()
        self._levels.clear()
        self._offsets.clear()
        self._since = None
        super()._fall_silent(wait)
