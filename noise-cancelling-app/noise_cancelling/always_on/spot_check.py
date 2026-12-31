"""Do the speakers still sound as they were measured? A mixin for `live.Live`: start at `SpotChecks._spot_check`.

With a short delay a path that has become a little wrong (the Mac was nudged) settles quietly into less quiet, and
nothing else notices. So now and then one anti-tone is turned down a little for a moment, the hum held meanwhile: the
microphone must change by what the path says that took away. Read before, during and after, so that a hum that drifts
steadily does not count against the path. Two failures running, and the speakers are checked anew.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.always_on.decide import Tone
from noise_cancelling.always_on.follow import reading
from noise_cancelling.always_on.refine import GLIDE_SEC, TAIL
from noise_cancelling.play.mac_audio import SAMPLE_RATE

DIP = 0.8  # of the anti-tone, while it checks: for two seconds a hum 10 dB quieter is only about 6 dB quieter
FIRST_SEC, MOST_SEC = 15.0, 60.0  # between checks: doubling while they pass
SETTLE_AGAIN_SEC = 25.0  # after a hum was lost
OFF = 0.6  # how far the change heard may be from the change expected, as a share of it
CLEAR = 8.0  # the change expected is this far above the sound beside the pitch, or the check says nothing
LONGEST_DELAY_SEC = 0.5  # with a longer delay a wrong path swings, and gets noticed by that


@dataclass
class Spot:
    tone: Tone
    command: complex  # before
    before: complex
    during: complex = 0j
    change: complex = 0j  # of the command
    others: float = 0.0  # the most power beside the pitch in any of the readings
    heard_at: float | None = None  # when the latest change of the dip reaches the microphone


class SpotChecks:
    spot: Spot | None = None
    spot_due, spot_every, spot_failed = FIRST_SEC, FIRST_SEC, 0

    def _spot_check(self, heard: np.ndarray, start: int) -> None:
        now = self.at / SAMPLE_RATE
        if self.delay_sec > LONGEST_DELAY_SEC or heard.size < TAIL:
            return
        if any(t.hum.lost for t in self.app.tones):  # something changed by itself: let the hums settle first
            self.spot_due = max(self.spot_due, now + SETTLE_AGAIN_SEC)
        if self.spot is None:
            self._spot_begin(now, heard, start)
            return
        spot, tone = self.spot, self.spot.tone
        if tone not in self.app.tones or not tone.share or tone.hum.lost or self.guard.wary:
            self._spot_end(now)
            return
        if spot.heard_at is None:  # the command now holds the change, and is played at the end of this step
            spot.heard_at = now + self.delay_sec + GLIDE_SEC
            return
        if (start + heard.size - TAIL) / SAMPLE_RATE < spot.heard_at:
            return
        read, others = self._read_end(heard, start, tone.hum.hz)
        spot.others = max(spot.others, others)
        if tone.dip < 1.0:
            spot.during, spot.change, tone.dip, spot.heard_at = read, tone.command - spot.command, 1.0, None
            return
        self._spot_judge(now, spot, read)

    def _spot_begin(self, now: float, heard: np.ndarray, start: int) -> None:
        if now < self.spot_due or self.refining or self.guard.wary:
            return
        ready = [t for t in self.app.tones
                 if t.command and t.share == 1.0 and not (t.frozen or t.checking or t.hum.lost)
                 and self._tested(t.hum.hz) is not None
                 and start + heard.size - TAIL >= (self.changed_sec + GLIDE_SEC) * SAMPLE_RATE]
        if not ready:
            return
        tone = max(ready, key=lambda t: abs(t.command))
        read, others = self._read_end(heard, start, tone.hum.hz)
        self.spot = Spot(tone, tone.command, read, others=others)
        tone.dip, tone.checking = DIP, True

    def _spot_judge(self, now: float, spot: Spot, after: complex) -> None:
        path = self.app.path(spot.tone.hum.hz)
        expected = path * spot.change
        seen = spot.during - (spot.before + after) / 2.0
        # A reading that does not come back afterwards is the loop swinging on a wrong path.
        unsteady = abs(after - spot.before) / 2.0 / abs(expected) if expected else 0.0
        wrong = max(abs(seen / expected - 1.0), unsteady) if expected else 0.0
        clear = abs(expected) > CLEAR * spot.others**0.5
        self._log("spot check", hz=spot.tone.hum.hz, off=float(wrong), clear=bool(clear))
        self._spot_end(now)
        if wrong <= OFF or not clear:
            self.spot_failed, self.spot_every = 0, min(2.0 * self.spot_every, MOST_SEC)
            self.spot_due = now + self.spot_every
            return
        self.spot_failed += 1
        self.spot_due, self.spot_every = now, FIRST_SEC  # again at once
        if self.spot_failed >= 2:
            self.spot_failed, self.spot_due = 0, now + FIRST_SEC
            self._check_anew(spot.tone.hum.hz)

    def _spot_end(self, now: float) -> None:
        self.spot.tone.dip, self.spot.tone.checking = 1.0, False
        self.spot, self.spot_due = None, now + self.spot_every

    def _read_end(self, heard: np.ndarray, start: int, hz: float) -> tuple[complex, float]:
        return reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, hz)
