"""Is a hum louder because of its anti-tone, or did it swell by itself? Start at `Guard.grown`.

A hum "seems to grow" when, with its anti-tone taken off, the microphone hears it `RUNAWAY_RATIO` louder than it
has ever been by itself, several seconds running. Then everything is silenced at once, as before, and listened to
alone. Still loud: the room's own sound. Gone: either the anti-tone did it, or a swell that has passed. The first
time the tone fades back in; the second time that tone is left alone for good; after `ALL_STRIKES` of these the app
ends. The loudness limit of the speakers is elsewhere and is not touched.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from noise_cancelling.always_on.decide import SAME_HZ, Tone
from noise_cancelling.always_on.follow import reading
from noise_cancelling.first_run.checks import RUNAWAY_RATIO, RUNAWAY_UPDATES

TONE_STRIKES = 2  # this often, and the tone is left alone
ALL_STRIKES = 4  # this often over all tones, and the app ends: something has changed


@dataclass
class _Hum:
    hz: float
    loudest: float = 0.0  # heard by itself, or when first played against
    played: bool = False
    louder: int = 0  # seconds running
    strikes: int = 0


@dataclass
class Guard:
    hums: list[_Hum] = field(default_factory=list)

    def _hum(self, hz: float) -> _Hum:
        found = next((h for h in self.hums if abs(h.hz - hz) <= SAME_HZ), None)
        if found is None:
            found = _Hum(hz)
            self.hums.append(found)
        found.hz = hz
        return found

    def grown(self, tones: list[Tone], noise, start: int, rate: int) -> list[float]:
        """The pitches that have seemed to grow long enough; `noise` is the last second, our sound taken off."""
        found = []
        for tone in tones:
            hum = self._hum(tone.hum.hz)
            if not tone.command and not tone.before[1]:  # nothing of ours in it: how loud it gets by itself
                hum.loudest = max(hum.loudest, abs(tone.hum.z))
            if not tone.command or tone.frozen or not noise.size:
                hum.louder = 0
                continue
            if not hum.played:
                hum.played, hum.loudest = True, max(hum.loudest, abs(tone.hum.z))
            heard, others = reading(noise, start, rate, tone.hum.hz)
            louder = abs(heard) - 3.0 * others**0.5 > RUNAWAY_RATIO * hum.loudest
            hum.louder = hum.louder + 1 if louder else 0
            if hum.louder >= RUNAWAY_UPDATES:
                found.append(tone.hum.hz)
        return found

    def heard_alone(self, hz: float, level: float) -> bool:
        """With everything silent `hz` is at `level`: whether it is still loud, and so was the room's own sound."""
        hum = self._hum(hz)
        hum.louder = 0
        if level > RUNAWAY_RATIO * hum.loudest:
            hum.loudest = level
            return True
        hum.strikes += 1
        return False

    @property
    def wary(self) -> bool:
        """Some hum seems to be growing just now."""
        return any(h.louder for h in self.hums)

    def strikes(self, hz: float) -> int:
        return self._hum(hz).strikes

    @property
    def give_up(self) -> bool:
        return sum(h.strikes for h in self.hums) >= ALL_STRIKES

    def forget(self) -> None:
        """After a stall or a change of volume, levels may mean something else. Strikes stay."""
        for hum in self.hums:
            hum.loudest, hum.played, hum.louder = 0.0, False, 0
