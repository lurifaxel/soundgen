"""The phone resting on a shoulder as a second reference while you listen (`--phone-spot`, off unless asked for).

The anti-tones are sized from the noise at the MacBook microphone, and how that compares with the noise at the
ears drifts. The phone at a fixed spot is measured there once, and from then on says how much the noise at the
spot has changed against the Mac's, which scales the aim for both ears:
`share = (phone - its speaker paths x commands) / (calibrated ratio x Mac noise)`.
Only the share's level is used: with the phone still, the measured ratio drifted mostly in level, and a clock
that is slightly off turns the share's angle (docs/experiments/2026-12-25_14-20_drift_is_mostly_level.md).

`phone_on_shoulder` measures the spot. Main class: `PhoneSpot`, called after each correction. Whenever the
phone cannot be trusted (silent, readings that disagree or keep turning, a share far from 1) the aim goes back to
the MacBook microphone's alone.

The phone's clock runs at its own rate, which was measured: -12.4 ppm, the same within 2 ppm over two days
(docs/experiments/2026-12-25_14-00_phone_clock_against_the_mac.md). See
docs/experiments/2026-12-25_13-38_phone_as_a_second_reference_simulated.md for what to expect of it.
"""

from __future__ import annotations

import cmath
import math
from collections import deque

import numpy as np

from noise_cancelling.ear_session import MAX_MISFIT, hush, learn_ear
from noise_cancelling.solve.ear_aim import EarResponse

CLOCK_PPM = -12.4  # the phone's sample clock against the MacBook's
AVERAGED = 8  # phone readings, about 5 s
FEWEST = 4  # readings before the phone is believed
SPREAD = 0.3  # of the mean share: readings that differ more than this disagree
SMALLEST, LARGEST, MOST_TURNED = 0.5, 1.5, 0.3  # the share's size, and its angle in radians: a moved phone turns it
TREND_SEC, TREND_LEAST_SEC = 30.0, 15.0
MOST_TURNING = 0.004  # rad/s at 100 Hz: a share turning faster means the clock or the desk is not as measured
STEADY_COMMANDS = 0.15  # change over the last corrections up to which a phone window saw what is assumed
QUIET_CORRECTIONS = 6  # without a new phone reading, about 4 s, the aim goes back to the Mac's alone


def clock_rates(frequencies: list[float], ppm: float) -> list[float]:
    """How fast each tone turns on the phone's clock against the Mac's, in rad/s."""
    return [2.0 * math.pi * frequency * ppm * 1e-6 for frequency in frequencies]


class PhoneSpot:
    def __init__(self, rig, spot: list[EarResponse], rates: list[float]) -> None:
        """`spot` is each tone as measured where the phone now lies, `rates` what `clock_rates` gives."""
        self.rig = rig
        self.spot = spot
        self.rates = rates
        self.calibrated: list[np.ndarray] | None = None
        self.shares: deque[np.ndarray] = deque(maxlen=AVERAGED)
        self.turns: deque[tuple[float, np.ndarray]] = deque()
        self.held: deque[np.ndarray] = deque(maxlen=3)
        self.seen = 0.0  # time of the latest phone reading used
        self.quiet = 0  # corrections without one
        self.off = ""  # why the phone's help ended for good
        self.helped = self.alone = 0  # corrections

    def __call__(self, followers: list) -> None:
        if self.calibrated is None:
            self.calibrated = [np.array(f.aim) for f in followers]
        self._take_reading(followers)
        share = self._trusted_share()
        for follower, aim, one in zip(followers, self.calibrated, share, strict=True):
            follower.aim = aim * one
        if np.all(share == 1.0):
            self.alone += 1
        else:
            self.helped += 1

    def report(self) -> dict:
        return {"corrections_with_the_phone": self.helped, "corrections_on_the_mac_alone": self.alone,
                "off": self.off}

    def in_words(self) -> str:
        share = self.helped / max(self.helped + self.alone, 1)
        said = f"The phone on your shoulder helped {share:.0%} of the time the anti-tones played"
        return f"{said}, until {self.off}." if self.off else f"{said}."

    def _take_reading(self, followers: list) -> None:
        if self.off:
            return
        try:
            latest = self.rig.phone_latest()
        except RuntimeError as problem:  # its microphone restarted, so what was measured at the spot is gone
            self.off = str(problem)
            self.shares.clear()
            return
        if all(f.previous for f in followers):  # as they sounded at the latest Mac reading
            self.held.append(np.array([f.commands(f.previous[0]) for f in followers]))
        if latest is None or latest[1] <= self.seen:
            self.quiet += 1
            if self.quiet > QUIET_CORRECTIONS:
                self._forget()
            return
        heard, at = latest
        self.seen, self.quiet = at, 0
        if not self._as_assumed(followers):
            return
        then = [f.previous[0] for f in followers]
        noise = np.array([f.previous[1] * cmath.exp(1j * f.drift * t) for f, t in zip(followers, then, strict=True)])
        played = np.array([f.commands(t) for f, t in zip(followers, then, strict=True)])
        expected = np.array([one.noise for one in self.spot]) * noise
        if np.any(np.abs(expected) == 0.0):
            return
        turned = heard * np.exp(-1j * np.array(self.rates) * at)
        share = (turned - np.array([one.paths @ c for one, c in zip(self.spot, played, strict=True)])) / expected
        self.shares.append(share)
        self.turns.append((at, share))
        while self.turns[0][0] < at - TREND_SEC:
            self.turns.popleft()

    def _as_assumed(self, followers: list) -> bool:
        """Is every tone being followed, and has what plays stayed much the same?"""
        if any(f.state != "following" or f.previous is None for f in followers) or len(self.held) < self.held.maxlen:
            return False
        now = self.held[-1]
        return all(np.abs(now - before).max() <= STEADY_COMMANDS * np.abs(now).max() for before in self.held)

    def _forget(self) -> None:
        self.shares.clear()
        self.turns.clear()

    def _trusted_share(self) -> np.ndarray:
        """What to scale each tone's aim by: ones, unless the phone can be believed."""
        ones = np.ones(len(self.spot), dtype=complex)
        if self.off or len(self.shares) < FEWEST:
            return ones
        shares = np.array(self.shares)
        mean = shares.mean(axis=0)
        spread = np.sqrt(np.mean(np.abs(shares - mean) ** 2, axis=0)) / np.maximum(np.abs(mean), 1e-12)
        odd = ((spread > SPREAD) | (np.abs(mean) < SMALLEST) | (np.abs(mean) > LARGEST)
               | (np.abs(np.angle(mean)) > MOST_TURNED) | self._turning())
        return np.where(odd, ones, np.abs(mean))

    def _turning(self) -> np.ndarray:
        """For each tone, whether its share keeps turning."""
        times = np.array([t for t, _ in self.turns])
        if len(times) < FEWEST or times[-1] - times[0] < TREND_LEAST_SEC:
            return np.zeros(len(self.spot), dtype=bool)
        angles = np.unwrap(np.angle(np.array([s for _, s in self.turns])), axis=0)
        slopes = np.abs(np.polyfit(times, angles, 1)[0])
        return slopes > MOST_TURNING * np.array(self.rig.frequencies) / 100.0


def phone_on_shoulder(session, cancelling, keep_volume: str) -> PhoneSpot | None:
    """Measure the phone where it now rests, to help while listening. None if the Mac has to do alone."""
    args, rig = session.args, session.rig
    session.prompt("Rest the phone on your shoulder, where it can stay without moving, and press Enter. You will "
                   f"hear faint test tones once more. Sit still until they end. {keep_volume}")
    rates = clock_rates(rig.frequencies, session.phone_clock_ppm)

    def measure(followers: list) -> list:
        hush(rig, followers)
        return learn_ear(args, rig, cancelling.references, rates)

    try:
        spot = cancelling.run(measure)
    except (RuntimeError, OSError) as problem:
        session.tell(f"The phone's help is off: {problem}. The Mac's microphone does it alone.")
        return None
    if max(tone.misfit for tone in spot) > MAX_MISFIT:
        session.tell("The phone's help is off: its readings on your shoulder were unsteady. The Mac's microphone "
                     "does it alone.")
        return None
    session.log.event("phone_spot", noise=[t.noise for t in spot], paths=[t.paths for t in spot], rates=rates)
    return PhoneSpot(rig, spot, rates)
