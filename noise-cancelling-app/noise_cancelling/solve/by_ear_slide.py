"""Find the quietest setting of a knob with a slider, one property of the setting at a time. See `Slides`.

A knob is one complex number: the anti-tone's level and timing against the noise. The listener slides its timing,
then its level, and stops each time where it is quietest. The sound changes as they move, so they need no memory
of how loud another setting was.

The setting they start at is played at once: a listener who finds it quieter says so and needs no slider
(`accept`).

The sliders start where the setting is likeliest: so much stronger and later than what cancels at the MacBook
microphone, by pitch and Mac model (`solve/start_guess.py`). The timing goes all the way round, since a short range
sounded too alike to find the quietest in, with the likely part in the middle stretched out
(`docs/experiments/2026-12-27_15-30_follow_the_slider_at_once.md`). The strength goes from next to nothing to the
speakers' limit on a loudness scale, since what cancels at the MacBook can be far too little for the ears: its
microphone may sit in a dip of the hum. After a level far from where it began, the two slides come once more.

Where nothing is heard to change (`start_blind`), a slide of the level comes first, until the hum does change
(`docs/experiments/2026-12-27_19-10_200_hz_in_a_dip.md`).
"""

from __future__ import annotations

import cmath
import math

import numpy as np

from noise_cancelling.solve.start_guess import start_guess

# Each slide: what it changes, and how far to either side, in radians of timing or times the level.
ALL = math.inf  # of a strength or level slide: from next to nothing to the limit
SLIDES = (("timing", math.pi), ("strength", ALL))
BLIND = (("level", ALL), *SLIDES)  # for when nothing was heard to change
MORE = (("timing", math.pi / 9), ("strength", 1.6))  # asked for again
WIDE = {"timing": math.pi, "strength": ALL, "level": ALL}
RANGE_DB = 50.0  # of a full strength slide, below the limit
FINE_MIDDLE = 0.35  # of an all-round timing slide: how fast it turns at the middle, against evenly
REDO = 2.0  # times: a level this far from the one the timing was found at, and the timing is asked again
END = 0.03  # of the slider: left this close to either end, the best is probably further on


class Slides:
    def __init__(self, at_mac: complex, largest: float, first: complex | None = None,
                 guess: complex | None = None) -> None:
        """`at_mac` is the knob that would cancel at the MacBook microphone. No knob is turned further than
        `largest`. `first` is a setting that was good before, where the sliders then start; failing that,
        `guess` times `at_mac` (`solve/start_guess.py`)."""
        self.largest = largest
        likely = at_mac * (start_guess(150.0) if guess is None else guess)
        self.too_loud = first is None and abs(likely) > largest  # the likely setting is past the speakers' limit
        self.knob = self._held(likely if first is None or first == 0 else first)
        self.slides = list(SLIDES)
        self.done = 0  # slides confirmed
        self.timed_at = abs(self.knob)  # the level at which the timing was last chosen
        self.redone = False
        self.accepted = False  # the start was said to be quieter, with no slider
        self.blind = False
        self.shown = 1  # counts each slider put up, so that the window knows a new one
        self.position = self.start_position  # of the slider, from 0 to 1; here it leaves the setting as it was

    @property
    def over(self) -> bool:
        return self.done >= len(self.slides)

    @property
    def worth_keeping(self) -> bool:
        return self.accepted or self.done >= len(BLIND if self.blind else SLIDES)

    @property
    def wide(self) -> bool:
        what, reach = self.slides[min(self.done, len(self.slides) - 1)]
        return reach >= WIDE[what]

    @property
    def at_limit(self) -> bool:
        """The setting is as strong as the speakers may play it."""
        return abs(self.knob) >= self.largest * (1.0 - 1e-3)

    def _levels(self) -> tuple[float, float]:
        """The weakest and strongest the strength slide now up goes: never past the limit, so that all of it works."""
        reach = self.slides[self.done][1]
        if reach == ALL:
            return self.largest * 10.0 ** (-RANGE_DB / 20.0), self.largest
        return abs(self.knob) / reach, min(abs(self.knob) * reach, self.largest)

    @property
    def start_position(self) -> float:
        if self.over or self.slides[self.done][0] == "timing" or self.knob == 0:
            return 0.5
        low, high = self._levels()
        return min(1.0, max(0.0, math.log(abs(self.knob) / low) / math.log(high / low)))

    @property
    def best(self) -> np.ndarray:
        return np.array([self.knob])

    def candidate(self) -> np.ndarray:
        """The setting where the slider now stands."""
        if self.over:
            return self.best
        what, reach = self.slides[self.done]
        if what == "timing":
            off = 2.0 * self.position - 1.0
            if reach >= math.pi:  # all the way round, with the likely part in the middle stretched out
                off = FINE_MIDDLE * off + (1.0 - FINE_MIDDLE) * off**3
            return np.array([self._held(self.knob * cmath.exp(1j * off * reach))])
        low, high = self._levels()
        return np.array([self._held(self.knob / abs(self.knob) * low * (high / low) ** self.position)])

    def confirm(self) -> None:
        """Stay where the slider stands. Left at an end, the same slide is put up again around there."""
        what, reach = self.slides[self.done]
        at_end = not END < self.position < 1.0 - END
        chosen = complex(self.candidate()[0])
        moved = abs(chosen - self.knob) > 1e-3 * abs(self.knob) and abs(chosen) < self.largest * (1.0 - 1e-3)
        further = at_end and (what == "timing" or (reach < ALL and moved))
        self.knob = chosen
        self.done += not further
        self.shown += 1
        if what == "timing":
            self.timed_at = abs(chosen)
        elif self.over and not self.redone and not 1.0 / REDO <= abs(chosen) / self.timed_at <= REDO:
            self.redone = True  # at a level far off, the timing's quiet spot was too faint to hear
            self.slides += SLIDES
        self.position = self.start_position

    def widen(self) -> None:
        """Search all the way for the slide now up."""
        what, _ = self.slides[self.done]
        self.slides[self.done] = (what, WIDE[what])
        self.position = self.start_position
        self.shown += 1

    def start_blind(self) -> None:
        """Nothing is heard to change: find a level that is heard first, then the timing and strength at it."""
        self.slides, self.done, self.blind = list(BLIND), 0, True
        self.position = self.start_position
        self.shown += 1

    def accept(self) -> None:
        """Stay at the start, with no slider."""
        self.slides, self.accepted = [], True

    def ask_more(self) -> None:
        self.slides += MORE if self.slides else SLIDES
        self.position = self.start_position
        self.shown += 1

    def _held(self, knob: complex) -> complex:
        return complex(knob / max(1.0, abs(knob) / self.largest))
