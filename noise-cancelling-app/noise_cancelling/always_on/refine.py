"""Is the path still right while it plays? A mixin for `live.Live`: start at `Refines._begin_refining`.

A tone about to fade in, or to grow, is held for a few seconds, and what the change of command adds at the microphone
corrects the path the speaker test found.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.always_on.decide import Tone
from noise_cancelling.always_on.follow import reading
from noise_cancelling.always_on.speaker_test import HARDLY, Tested
from noise_cancelling.play.mac_audio import SAMPLE_RATE

GLIDE_SEC = 0.1  # from one command to the next
# A full test less sure than this is corrected while fading in, and then only: the correction holds the hum still for
# `REFINE_SEC`, and on the real Mac a drifting hum moved 70 degrees meanwhile and spoilt both the path and the drop.
HOLD_DOUBT = 0.15
PATH_STEP = 0.15  # of the path's size: the most one reading while playing changes it
REFINE_SEC = 8.0  # of fading in or up, with the hum held, while the path is corrected
TAIL = int(0.6 * SAMPLE_RATE)  # the end of each second, when the latest command is what is heard
SIZE, TURNED = (0.6, 1.6), np.pi / 3  # how far a path read while playing may be from the tested one
FOLLOWED_LEAST = 0.5  # of the way from the tested path to the one read while playing, after an unsure test


@dataclass
class Refining:
    heard: complex  # at the microphone when the hum was held
    command: complex  # and what was playing then
    hz: float
    until: float  # seconds on the sound's clock
    weight: float = 0.0  # of the readings of the path so far
    mean: complex = 0j  # of those readings


class Refines:
    def _begin_refining(self, shares: list[float], heard: np.ndarray, start: int, louder: bool) -> None:
        """A tone about to fade in, or to grow after a yes: hold the hum and watch what the speakers add."""
        for tone, was in zip(self.app.tones, shares, strict=False):
            fading_in = was == 0.0 and tone.share > 0.0
            if not (fading_in or (louder and tone.share > 0.0)):
                continue
            one = self._tested(tone.hum.hz)
            if one is not None and one.anchor is not None and one.spread <= HOLD_DOUBT:
                continue  # just measured: a hum that drifts during a hold would only spoil it
            tone.frozen = True
            hz, command = tone.hum.hz, tone.before[1]
            now = tone.hum.z if fading_in else reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, hz)[0]
            self.refining[id(tone)] = Refining(now, command, hz, self.at / SAMPLE_RATE + REFINE_SEC)

    def _refine(self, heard: np.ndarray, start: int) -> None:
        """While the hum is held, the change in what is heard over the change in command is what the speakers add."""
        for tone in self.app.tones:
            held = self.refining.get(id(tone))
            if held is None:
                continue
            one = self._tested(held.hz)
            steady = start + heard.size - TAIL >= (self.changed_sec + GLIDE_SEC) * SAMPLE_RATE
            step = tone.command - held.command
            if one is not None and steady and heard.size >= TAIL and abs(step * one.path) > HARDLY * abs(held.heard):
                added = (reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, held.hz)[0] - held.heard) / step
                self._correct(one, held, tone, added)
            if not tone.share or self.at / SAMPLE_RATE >= held.until:
                tone.frozen = False
                if one is not None and held.weight and one.anchor is None:
                    one.anchor = one.path  # after a stall: the new path to keep near
                del self.refining[id(tone)]

    def _correct(self, one: Tested, held: Refining, tone: Tone, added: complex) -> None:
        # While playing, the speakers are heard somewhat differently than when tested. A reading far from that is a
        # hum whose pitch moved while it was held. After a stall the path may have turned by any angle.
        turned = added / (one.anchor or one.path)
        if not SIZE[0] < abs(turned) < SIZE[1] or (one.anchor is not None and abs(np.angle(turned)) > TURNED):
            return
        weight = abs(tone.command - held.command) ** 2  # a bigger change shows the path better
        held.weight += weight
        held.mean += (added - held.mean) * weight / held.weight
        # A wavering hum is in every reading of a hold: the less sure the test, the less a tested path follows them.
        follow = max(FOLLOWED_LEAST, 1.0 - 4.0 * one.spread)
        wanted = held.mean if one.anchor is None else one.anchor + follow * (held.mean - one.anchor)
        most = PATH_STEP * abs(one.path)  # no big jump, but after a stall: any angle then
        if one.anchor is not None and abs(wanted - one.path) > most:
            wanted = one.path + (wanted - one.path) / abs(wanted - one.path) * most
        one.path = wanted
        tone.hum.z = held.heard - one.path * held.command  # the hum without what we played then
        self._log("path", hz=held.hz, path=complex(one.path))
