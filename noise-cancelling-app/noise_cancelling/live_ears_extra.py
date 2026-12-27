"""What `live_ears.py` does about a third speaker (`extra_speaker.py`): take it up, watch it, let it go."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import numpy as np

PROVE_EVERY_SEC = 30.0
FIRST_PROOF_SEC = 5.0


def lock(session) -> None:
    """Before the speaker test: hear the third speaker's pilot, or measure without it."""
    if session.extra.lock():
        session.say("the extra speaker is heard. Its test tones come with the Mac's.")
    else:
        session.say(f"going on without the extra speaker: {session.extra.dropped}. Is it connected and turned up?")
        session.note("extra not used", why=session.extra.dropped)


def without_extra(tones: list) -> list:
    """The measured ears as if the third speaker reached neither, so that no aim uses it."""
    def mute(ear):
        paths = np.array(ear.paths, dtype=complex)
        paths[2:] = 0.0
        return replace(ear, paths=paths)

    return [[mute(ear) for ear in pair] for pair in tones]


def extra_watch(session, leave: Callable[[], Exception]) -> Callable[[list], None]:
    """What to call after each correction. It raises `leave()` once the third speaker has just been dropped."""
    if not session.extra:
        return lambda followers: None
    watch = _Watch(session)

    def call(followers: list) -> None:
        if watch(followers):
            raise leave()

    return call


class _Watch:
    def __init__(self, session) -> None:
        self.session = session
        self.extra = session.extra
        self.gone = bool(session.extra.dropped)
        self.proof_due = session.clock() + FIRST_PROOF_SEC

    def __call__(self, followers: list) -> bool:
        """True once the third speaker has just been dropped."""
        if self.gone:
            return False
        if not self.extra.dropped and self.session.clock() >= self.proof_due and not any(f.checking for f in followers):
            self.proof_due = self.session.clock() + PROVE_EVERY_SEC
            self._prove(followers)
        if not self.extra.dropped:
            return False
        self.gone = True
        self.session.say(f"the extra speaker is off: {self.extra.dropped}. The Mac's two go on alone.")
        self.session.note("extra dropped", why=self.extra.dropped)
        return True

    def _prove(self, followers: list) -> None:
        held = np.array([f.commands(0.0) for f in followers])
        if held.shape[1] < 3:
            return
        drifts = np.array([f.drift for f in followers])
        paths = np.array([f.paths.now[2] for f in followers])
        off = self.extra.prove(held, drifts, paths)
        pilot = self.extra.pilot
        self.session.note("extra proof", off=off, clock_ppm=pilot.rate * 1e6, moved_us=pilot.moved * 1e6,
                          jumps=len(pilot.jumps))
