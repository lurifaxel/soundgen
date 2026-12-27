"""Find the quietest setting of a knob with a slider, one property of the setting at a time. See `Slides`.

A knob is one complex number: the anti-tone's level and timing against the noise. The listener slides its timing,
then its level, and stops each time where it is quietest. The sound changes as they move, so they need no memory
of how loud another setting was.

The sliders start where the setting is likeliest: so much stronger and later than what cancels at the MacBook
microphone. In 35 measurements at axel's ears at 100 and 150 Hz the best timing was 30 to 57 degrees from it and
the level 2.5 to 14 dB over it (`docs/experiments/2026-12-27_15-00_start_the_slider_where_it_is_likely.md`). One
desk and one person, and made-up rooms vary far more: so a slide can be searched wider, and one left at its end
is shown again around there.
"""

from __future__ import annotations

import cmath
import math

import numpy as np

START_DB, START_DEG = 8.0, 45.0  # against what cancels at the MacBook microphone
# Each slide: what it changes, and how far to either side, in radians of timing or times the level.
SLIDES = (("timing", math.pi / 4), ("strength", 2.8))
MORE = (("timing", math.pi / 9), ("strength", 1.6))  # asked for again
WIDE = {"timing": math.pi, "strength": 10.0}
END = 0.03  # of the slider: left this close to either end, the best is probably further on


class Slides:
    def __init__(self, at_mac: complex, largest: float, first: complex | None = None) -> None:
        """`at_mac` is the knob that would cancel at the MacBook microphone. No knob is turned further than
        `largest`. `first` is a setting that was good before, where the sliders then start."""
        self.largest = largest
        likely = at_mac * cmath.rect(10.0 ** (START_DB / 20.0), math.radians(START_DEG))
        self.knob = self._held(likely if first is None or first == 0 else first)
        self.slides = list(SLIDES)
        self.done = 0  # slides confirmed
        self.shown = 1  # counts each slider put up, so that the window knows a new one
        self.position = 0.5  # of the slider, from 0 to 1; the middle leaves the setting as it was

    @property
    def over(self) -> bool:
        return self.done >= len(self.slides)

    @property
    def worth_keeping(self) -> bool:
        return self.done >= len(SLIDES)

    @property
    def wide(self) -> bool:
        what, reach = self.slides[min(self.done, len(self.slides) - 1)]
        return reach >= WIDE[what]

    @property
    def best(self) -> np.ndarray:
        return np.array([self.knob])

    def candidate(self) -> np.ndarray:
        """The setting where the slider now stands."""
        if self.over:
            return self.best
        what, reach = self.slides[self.done]
        off = 2.0 * self.position - 1.0
        if what == "timing":
            return np.array([self._held(self.knob * cmath.exp(1j * off * reach))])
        return np.array([self._held(self.knob * reach**off)])

    def confirm(self) -> None:
        """Stay where the slider stands. Left at an end, the same slide is put up again around there."""
        what, _ = self.slides[self.done]
        at_end = not END < self.position < 1.0 - END
        chosen = complex(self.candidate()[0])
        further = at_end and (what == "timing" or abs(chosen - self.knob) > 1e-3 * abs(self.knob))
        self.knob, self.position = chosen, 0.5
        self.done += not further
        self.shown += 1

    def widen(self) -> None:
        """Search all the way for the slide now up."""
        what, _ = self.slides[self.done]
        self.slides[self.done] = (what, WIDE[what])
        self.position = 0.5
        self.shown += 1

    def ask_more(self) -> None:
        self.slides += MORE
        self.shown += 1

    def _held(self, knob: complex) -> complex:
        return complex(knob / max(1.0, abs(knob) / self.largest))
