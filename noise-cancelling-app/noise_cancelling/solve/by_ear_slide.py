"""Find the quietest setting of a knob with a slider, one property of the setting at a time. See `Slides`.

A knob is one complex number: the anti-tone's level and timing against the noise. The listener slides its timing
all the way round, then its level, then its timing again more finely, and stops each time where it is quietest.
The sound changes as they move, so they need no memory of how loud another setting was. In simulation three such
slides do as well as 10 to 20 yes/no answers (`solve/by_ear_search.py`), and much better for a listener who only
notices a 3 dB step (`docs/experiments/2026-12-27_13-30_slide_instead_of_answering.md`).
"""

from __future__ import annotations

import numpy as np

START = 2.0  # times `scale`: at the ears about this much is usually needed
# Each slide: what it changes, and how far to either side, in radians of timing or times the level.
SLIDES = (("timing", np.pi), ("strength", 10.0), ("timing", np.pi / 4))
MORE = (("strength", 2.0), ("timing", np.pi / 4))  # asked for again


class Slides:
    def __init__(self, scale: float, largest: float, first: complex | None = None) -> None:
        """`scale` is the size that would cancel at the MacBook microphone. No knob is turned further than
        `largest`. `first` is a setting that was good before, where the sliders then start."""
        self.largest = largest
        self.knob = complex(min(START * scale, largest)) if first is None or first == 0 else self._held(first)
        self.slides = list(SLIDES)
        self.done = 0  # slides confirmed
        self.position = 0.5  # of the slider, from 0 to 1; the middle leaves the setting as it was

    @property
    def over(self) -> bool:
        return self.done >= len(self.slides)

    @property
    def worth_keeping(self) -> bool:
        return self.done >= len(SLIDES)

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
            return np.array([self._held(self.knob * np.exp(1j * off * reach))])
        return np.array([self._held(self.knob * reach**off)])

    def confirm(self) -> None:
        self.knob, self.position = complex(self.candidate()[0]), 0.5
        self.done += 1

    def ask_more(self) -> None:
        self.slides += MORE

    def _held(self, knob: complex) -> complex:
        return complex(knob / max(1.0, abs(knob) / self.largest))
