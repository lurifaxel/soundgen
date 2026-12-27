"""Cancel a hum at your ears with no phone and nothing measured there: you say what sounds quieter. See `ByEar`.

The MacBook finds the hum, plays its short speaker test and then offers a new setting of the anti-tone at a time.
Space switches between the best so far and the new one, as often as you like. y says the new one is quieter, n
that it is not. `KnobSearch` (`solve/by_ear_search.py`) chooses what to try next; about ten answers are enough
where it works at all. Both speakers play the same anti-tone. The MacBook microphone follows the noise, as in ear
mode, so what was found stays. The runaway stop of ear mode (`first_run/checks.py`) silences everything if the noise
seems to grow. What was found is kept, and offered first the next time at that pitch.

In simulation this gains 6 dB or more at both ears in the median room at 100 and 150 Hz, not at 200 Hz and up
(`docs/experiments/2026-12-26_22-55_find_the_anti_tone_by_ear.md`). It has not been tried with sound.
"""

from __future__ import annotations

import json
import time
from argparse import Namespace
from collections.abc import Callable
from pathlib import Path

import numpy as np

from noise_cancelling.ear_session import follow, learn_speakers, tune_in
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.session_log import encode
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.by_ear_search import KnobSearch
from noise_cancelling.solve.steady_follow import SteadyFollower

FOREVER_SEC = 10 * 3600.0
HELP = ("space: hear the best so far / the new one   y: the new one is quieter   n: it is not   "
        "s: next tone   o: off / on   q: stop")
ENOUGH = 10  # answers, after which there is little left to gain (simulated)
SAME_PITCH_HZ = 2.0


class _Stop(Exception):
    pass


class ByEar:
    def __init__(self, rig, args: Namespace, *, tones: int = 1, read: Callable[[], str | None],
                 say: Callable[[str], object] = print, clock: Callable[[], float] = time.monotonic,
                 store: Path | None = None, references: list | None = None) -> None:
        self.rig, self.args, self.max_tones = rig, args, tones
        self.read, self.say, self.clock = read, say, clock
        self.searches: list[KnobSearch | None] = []
        self.followers: list[SteadyFollower] = []
        self.tone, self.new, self.off = 0, True, False  # which tone, whether the new setting plays, all silent
        self.history: list[dict] = []
        self.references = references  # the speaker test's, where one has just been made
        self.store = store  # where what was found is kept, as so many times the setting that cancels at the Mac

    def run(self) -> None:
        frequencies, references = self._test_speakers()
        limit = self.args.max_anti_amplitude
        self.followers = [SteadyFollower(one, np.zeros(2, dtype=complex), limit) for one in references]
        self.searches = [None] * len(frequencies)
        self.note("start", frequencies_hz=list(frequencies), speakers=[one.paths for one in references])
        self.say(HELP)
        try:
            follow(self._followed_rig(), self.followers, FOREVER_SEC, RunawayGuard(self.rig, self._steer))
            self._stopped(self.followers[0].lost)
        except (Runaway, Spoiled) as stop:  # the guard has silenced the speakers, or `finally` does
            self._stopped(str(stop))
        except _Stop:
            pass
        finally:
            self._keep()
            self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))

    def _followed_rig(self):
        """The rig that `follow` waits on. A way that must act between readings gives another."""
        return self.rig

    def _test_speakers(self) -> tuple[list, list]:
        """The tones and how the MacBook hears the speakers: as just measured, or found and tested now."""
        if self.references and len(self.references) == len(self.rig.frequencies):
            getattr(self.rig, "watch", lambda: None)()  # a stall while waiting has spoiled nothing
            return list(self.rig.frequencies), self.references
        self.say("Sit as you will sit. The MacBook listens, then the speakers play short test tones.")
        frequencies = self.rig.find_tones(self.args.listen_sec, self.max_tones)
        self.say("the MacBook hears " + ", ".join(f"{f:.1f} Hz" for f in frequencies))
        return frequencies, tune_in(self.rig, learn_speakers(self.args, self.rig, len(frequencies)))

    def _stopped(self, why: str) -> None:
        self.say(f"the anti-tone is off: {why}. Start again.")
        self.note("lost", why=why)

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
        if (found := self._starting_point(tone)) is None:
            return None
        at_mac, largest, first = found
        self.searches[tone] = KnobSearch(min(largest, abs(at_mac)), largest, first)
        self.new = True
        self.say(f"tone {tone + 1} of {len(self.searches)}. Is the new setting quieter?"
                 + (" It is what was found last time." if first is not None else ""))
        return self.searches[tone]

    def _starting_point(self, tone: int) -> tuple[complex, float, complex | None] | None:
        """The knob that would cancel at the MacBook, the largest knob, and what was found last time."""
        heard = self.followers[tone].heard_level
        if heard <= 0.0:
            return None
        largest, at_mac = self.args.max_anti_amplitude / heard, self._at_mac(tone)
        pitch = self.rig.frequencies[tone]
        kept = next((found for hz, found in self._kept() if abs(hz - pitch) <= SAME_PITCH_HZ), None)
        return at_mac, largest, None if kept is None else kept * at_mac

    def _at_mac(self, tone: int) -> complex:
        """The knob that would cancel at the MacBook microphone, per unit of noise there."""
        return complex(-1.0 / self.followers[tone].reference.paths.sum())

    def _kept(self) -> list[tuple[float, complex]]:
        if not (self.store and self.store.is_file()):
            return []
        return [(hz, complex(*found)) for hz, found in json.loads(self.store.read_text(encoding="utf-8"))]

    def _keep(self) -> None:
        """Save what was found, against the setting that cancels at the Mac: that holds through a new delay."""
        if not self.store:
            return
        found = self._kept()
        for i, search in enumerate(self.searches):
            cut_short = getattr(search, "at_limit", False) or getattr(self, "faint", False)  # says little next time
            if search is None or not search.worth_keeping or cut_short:
                continue
            hz, times = self.rig.frequencies[i], complex(search.best[0]) / self._at_mac(i)
            found = [(hz, times), *((old, one) for old, one in found if abs(old - hz) > SAME_PITCH_HZ)]
        self.store.parent.mkdir(parents=True, exist_ok=True)
        self.store.write_text(json.dumps([[hz, [one.real, one.imag]] for hz, one in found]), encoding="utf-8")

    def _take(self, key: str, search: KnobSearch) -> None:
        if key == "q":
            raise _Stop
        if key == TOGGLE:
            self.new = not self.new
            self.say("new" if self.new else "best so far")
        elif key in ("y", "n") and not self.off:
            self.note("answer", tone=self.tone, quieter=key == "y", best=search.best, tried=search.candidate())
            search.answer(key == "y")
            self.new = True
            self.say("Now this one.")
            if search.answers == ENOUGH:
                self.say(f"{ENOUGH} answers, which is usually enough. Press o a few times to hear it off and on.")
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
                getattr(follower, "turn", lambda: None)()  # heard at once: the slider is being moved
