"""Still hear it on saved ears? Two slides turn what is playing until it is quietest. See `FineTune`.

After the Mac has moved a little, what was measured still passes the speaker test but is several dB worse. One
slide of the anti-tone's timing and one of its strength win most of that back in simulation, with no phone
(`docs/experiments/2026-12-27_14-30_two_slides_after_the_mac_moved.md`). The sliders start at what is playing.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.solve.by_ear_slide import Slides

SLIDES = (("timing", np.pi / 2), ("strength", 3.0))
MOST = 4.0  # times what was playing


class FineTune:
    def __init__(self) -> None:
        self.slides = Slides(1.0, MOST, first=1 + 0j)  # the knob multiplies the measured aim
        self.slides.slides = list(SLIDES)
        self.measured: list = []  # each tone's aim as measured
        self.set: list = []  # and as this last set it

    def slid(self, position: float) -> None:
        if not self.slides.over:
            self.slides.position = min(1.0, max(0.0, position))

    def turn(self, followers: list) -> None:
        """Call after the aim has been pointed: a follower aimed anew there is turned from that."""
        if len(self.set) != len(followers):
            self.measured, self.set = [None] * len(followers), [None] * len(followers)
        factor = complex(self.slides.candidate()[0])
        for i, follower in enumerate(followers):
            if follower.aim is not self.set[i]:
                self.measured[i] = follower.aim
            aim = self.measured[i] * factor
            if not np.array_equal(aim, follower.aim):
                follower.aim_to(aim)
                getattr(follower, "turn", lambda: None)()
            self.set[i] = follower.aim
