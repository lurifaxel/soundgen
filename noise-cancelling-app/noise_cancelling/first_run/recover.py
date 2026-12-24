"""Cancelling that survives a stall or a volume change. Start at `Cancelling.run`.

Either one spoils what the calibration knows of the speakers, so everything falls silent. A stall
only makes all sound from the speakers later, and a volume that is put back leaves it as it was. The
MacBook microphone alone can measure that: the speaker test is played again, and if both speakers
changed by the same factor, the ears' speaker paths are turned by it. The phone stays where it is.
Any other change needs the ear holds again.

A runaway, or speakers that are no longer heard as calibrated, still stops the run.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace

import numpy as np

from noise_cancelling.ear_session import learn_speakers, start_following
from noise_cancelling.first_run.checks import Stopped
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

MAX_RECOVERIES = 4  # in one run, before something is clearly wrong with the Mac
SAME_FACTOR = 0.15  # how far the two speakers' paths may be from one common factor
SIZE_CHANGE = 1.25  # that factor's size, either way: a stall changes none, a rounded volume little
VOLUME_CHANGE = re.compile(r"volume changed from (\d+) to (\d+)")


class Cancelling:
    """The calibration as it stands, and the followers built from it."""

    def __init__(self, session, references: list, positions: list[MeasuredPosition],
                 calibrate: Callable[[], tuple], start: Callable[[Cancelling, list], None]) -> None:
        self.session = session
        self.references = references
        self.positions = positions
        self.calibrate = calibrate  # the speaker test and ear holds again
        self.start = start  # what follows the followers being made: the distortion test
        self.recoveries: list[str] = []
        self._followers: list | None = None

    def followers(self) -> list:
        if self._followers is None:
            positions = self.positions
            # With several positions, begin with what they say about the seat, which need not be one of them.
            seated = ears_at(positions, np.zeros(3)) if len(positions) > 1 else positions[0].tones
            followers = start_following(self.session.args, self.session.rig, self.references, seated)
            self.start(self, followers)
            self._followers = followers
        return self._followers

    def run(self, step: Callable[[list], object]) -> object:
        """Do `step` with the followers, again after anything that spoiled it has been made good."""
        while True:
            try:
                return step(self.followers())
            except Spoiled as problem:
                self._recover_until_done(str(problem))

    def _recover_until_done(self, problem: str) -> None:
        while problem:
            try:
                self._recover(problem)
                problem = ""
            except Spoiled as again:
                problem = str(again)

    def _recover(self, problem: str) -> None:
        session, rig = self.session, self.session.rig
        rig.play(np.zeros((len(rig.frequencies), 2), dtype=complex))
        self._followers = None
        self.recoveries.append(problem)
        session.log.event("problem", step="cancelling", problem=problem)
        if len(self.recoveries) > MAX_RECOVERIES:
            session.tell(f"Stopped, and the anti-tones are off: {problem}. That happened {len(self.recoveries)} "
                         "times in one run. Close other programs and run again.")
            raise Stopped(problem)
        self._ask_for_volume(problem)
        session.tell(f"The anti-tones are off for a moment: {problem}. The speakers play their short test again, "
                     "then cancelling goes on. Leave the phone where it is.")
        rig.watch()  # turns a volume that went up back down
        fresh = learn_speakers(session.args, rig, len(rig.frequencies))
        factors = [_common_factor(old.paths, new.paths) for old, new in zip(self.references, fresh, strict=True)]
        if all(factor is not None for factor in factors):
            self.references = fresh
            self.positions = [_turned(position, factors) for position in self.positions]
            return
        session.tell("The speakers now sound different in a way the short test cannot make up for, so the ear "
                     "holds are needed again.")
        self.references, _, self.positions = self.calibrate()

    def _ask_for_volume(self, problem: str) -> None:
        """A volume that was turned down is for the user to put back: the app never turns it up."""
        found = VOLUME_CHANGE.search(problem)
        if found and int(found[2]) < int(found[1]):
            if self.session.prompt(f"The anti-tones are off: {problem}. Set it back to {found[1]} with the volume "
                                   "keys and press Enter, or q to stop.") == "q":
                raise Stopped(problem)


def _common_factor(old: np.ndarray, new: np.ndarray) -> complex | None:
    """What both speakers' paths were multiplied by, or None if they did not change alike."""
    factor = complex(np.vdot(old, new) / max(float(np.vdot(old, old).real), 1e-24))
    apart = np.linalg.norm(new - factor * old) / max(float(np.linalg.norm(new)), 1e-12)
    return factor if apart <= SAME_FACTOR and 1 / SIZE_CHANGE <= abs(factor) <= SIZE_CHANGE else None


def _turned(position: MeasuredPosition, factors: list[complex]) -> MeasuredPosition:
    """The ears at one place, with the speakers as they sound now. What they hear of the noise is unchanged."""
    tones = [[replace(ear, paths=ear.paths * factor) for ear in ears]
             for ears, factor in zip(position.tones, factors, strict=True)]
    return replace(position, tones=tones)
