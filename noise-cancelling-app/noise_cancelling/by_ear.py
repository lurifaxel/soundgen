"""Cancel a hum at your ears with no phone and nothing measured there: you say what sounds quieter. See `ByEar`.

The MacBook finds the hum, plays its short speaker test and then offers one change of the anti-tone at a time.
Space switches between the setting from before and the new one, as often as you like. y keeps the new one as
quieter, n goes back. `KnobSearch` (`solve/by_ear_search.py`) chooses what to try next. Both speakers play the
same anti-tone. The MacBook microphone follows the noise, as in ear mode, so what was found stays.

In simulation this gains 6 dB or more at both ears in the median room at 100 and 150 Hz, not at 200 Hz and up
(`docs/experiments/2026-12-26_22-55_find_the_anti_tone_by_ear.md`). It has not been tried with sound.
"""

from __future__ import annotations

import time
from argparse import Namespace
from collections.abc import Callable

import numpy as np

from noise_cancelling.ear_session import follow, learn_speakers, tune_in
from noise_cancelling.first_run.session_log import encode
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.by_ear_search import KnobSearch
from noise_cancelling.solve.steady_follow import SteadyFollower

FOREVER_SEC = 10 * 3600.0
HELP = ("space: hear before / new   y: the new one is quieter   n: it is not   "
        "s: next tone   o: off / on   q: stop")


class _Stop(Exception):
    pass


class ByEar:
    def __init__(self, rig, args: Namespace, *, tones: int = 1, read: Callable[[], str | None],
                 say: Callable[[str], object] = print, clock: Callable[[], float] = time.monotonic) -> None:
        self.rig, self.args, self.max_tones = rig, args, tones
        self.read, self.say, self.clock = read, say, clock
        self.searches: list[KnobSearch | None] = []
        self.followers: list[SteadyFollower] = []
        self.tone, self.new, self.off = 0, True, False  # which tone, whether the new setting plays, all silent
        self.history: list[dict] = []

    def run(self) -> None:
        self.say("Sit as you will sit. The MacBook listens, then the speakers play short test tones.")
        frequencies = self.rig.find_tones(self.args.listen_sec, self.max_tones)
        self.say("the MacBook hears " + ", ".join(f"{f:.1f} Hz" for f in frequencies))
        references = tune_in(self.rig, learn_speakers(self.args, self.rig, len(frequencies)))
        limit = self.args.max_anti_amplitude
        self.followers = [SteadyFollower(one, np.zeros(2, dtype=complex), limit) for one in references]
        self.searches = [None] * len(frequencies)
        self.note("start", frequencies_hz=list(frequencies), speakers=[one.paths for one in references])
        self.say(HELP)
        try:
            follow(self.rig, self.followers, FOREVER_SEC, self._steer)
            self.say(f"the anti-tone is off: {self.followers[0].lost}. Start again.")
            self.note("lost", why=self.followers[0].lost)
        except _Stop:
            pass
        finally:
            self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))

    def note(self, kind: str, **values: object) -> None:
        self.history.append(encode({"t": self.clock(), "kind": kind, **values}))

    def _steer(self, followers: list) -> None:
        """Called after each reading of the MacBook microphone: take a key and set the anti-tones."""
        if (search := self.searches[self.tone]) is None:
            search = self._begin(self.tone)
        if search is not None:
            key = self.read()
            if key is not None:
                self._take(key, search)
        self._aim()

    def _begin(self, tone: int) -> KnobSearch | None:
        """A search for this tone, once the MacBook has heard how loud it is."""
        heard, path = self.followers[tone].heard_level, self.followers[tone].reference.paths.sum()
        if heard <= 0.0:
            return None
        # The step that would cancel at the MacBook: the ears' is not known, but is rarely many times off.
        largest = self.args.max_anti_amplitude / heard
        self.searches[tone] = KnobSearch(min(largest, 1.0 / max(abs(path), 1e-12)), largest)
        self.new = True
        self.say(f"tone {tone + 1} of {len(self.searches)}. Listen: is this quieter than before?")
        return self.searches[tone]

    def _take(self, key: str, search: KnobSearch) -> None:
        if key == "q":
            raise _Stop
        if key == TOGGLE:
            self.new = not self.new
            self.say("new" if self.new else "before")
        elif key in ("y", "n") and not self.off:
            self.note("answer", tone=self.tone, quieter=key == "y", best=search.best, tried=search.candidate())
            search.answer(key == "y")
            self.new = True
            self.say("kept. Now this one." if key == "y" else "back. Now this one.")
        elif key == "o":
            self.off = not self.off
            self.say("anti-tones OFF" if self.off else "anti-tones on")
            self.note("off" if self.off else "on")
        elif key == "s":
            self.new = False  # the tone being left stays at its best
            self._aim()
            self.tone, self.new = (self.tone + 1) % len(self.searches), True
            self.say(f"tone {self.tone + 1} of {len(self.searches)}")
        else:
            self.say(HELP)

    def _aim(self) -> None:
        for i, (follower, search) in enumerate(zip(self.followers, self.searches, strict=True)):
            if search is None:
                continue
            knob = search.candidate() if self.new and i == self.tone else search.best
            aim = np.zeros(2, dtype=complex) if self.off else np.repeat(knob, 2)
            if not np.array_equal(aim, follower.aim):
                follower.aim_to(aim)
