"""Look for the quietest setting of a knob from one answer at a time: "is this quieter than before?"

A knob is one complex number: the anti-tone's level and timing against the noise. `KnobSearch` offers the best
setting so far changed by a step (stronger, weaker, later or earlier), and takes the answer. A move that helped
is made again; after all of them failed the step is halved.
"""

from __future__ import annotations

import numpy as np

MOVES = (1, -1, 1j, -1j)  # stronger, weaker, later, earlier, seen from a setting on the positive side
FINEST = 16.0  # the step is not halved below the first one by this much


class KnobSearch:
    def __init__(self, step: float, largest: float, knobs: int = 1) -> None:
        self.first_step = self.step = step
        self.largest = largest  # no knob is turned further than this
        self.best = np.zeros(knobs, dtype=complex)
        self.moves = [(knob, move) for knob in range(knobs) for move in MOVES]
        self.next, self.failed = 0, 0

    def candidate(self) -> np.ndarray:
        knob, move = self.moves[self.next]
        tried = self.best.copy()
        tried[knob] += move * self.step
        tried[knob] /= max(1.0, abs(tried[knob]) / self.largest)
        return tried

    def answer(self, quieter: bool) -> None:
        """Whether `candidate()` sounded quieter than `best`."""
        if quieter:
            self.best, self.failed = self.candidate(), 0
            return
        self.failed, self.next = self.failed + 1, (self.next + 1) % len(self.moves)
        if self.failed == len(self.moves):
            self.step, self.failed = max(self.step / 2.0, self.first_step / FINEST), 0
