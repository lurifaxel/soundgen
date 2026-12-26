"""A made-up listener who hears both ears of the made-up room finds an anti-tone that quiets them."""

from __future__ import annotations

import numpy as np
import pytest

from noise_cancelling import ear_session
from noise_cancelling.by_ear import ByEar
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.solve.by_ear_search import KnobSearch


class Listener:
    """Hears the new setting, switches back to the old one, and says which was quieter."""

    def __init__(self, rig: SimulatedRig, answers: int) -> None:
        self.rig, self.left, self.heard, self.keys = rig, answers, [], ["n"]
        self.waits = 0
        self.at_end, self.idle, self.idle_levels = np.ones(2), 300, []

    def level(self) -> np.ndarray:
        """What is left at each ear, as a share of the noise there."""
        noise, paths = self.rig.ears(0)[:, 0], self.rig.ears(0)[:, 1:]
        playing = self.rig.commands[0] * np.exp(1j * self.rig.drifts[0] * self.rig.now)
        return np.abs(noise * self.turn() + paths @ playing) / np.abs(noise)

    def turn(self) -> complex:
        """The noise as it stands now against the Mac, read off the made-up room's Mac microphone."""
        heard = self.rig._heard(0)[0] - self.rig._paths[0][0, 1:] @ (
            self.rig.commands[0] * np.exp(1j * self.rig.drifts[0] * self.rig.now))
        return complex(heard / self.rig._paths[0][0, 0])

    def read(self) -> str | None:
        self.waits += 1
        if self.waits % 3:  # listen for a few readings
            return None
        if self.left == 0:  # go back to the setting before, which is the best, and stop
            self.left = -1
            return "t"
        if self.left < 0:
            self.at_end = self.level()
            self.idle -= 1
            if self.idle > 0:  # nobody presses anything for a while: what was found has to stay
                self.idle_levels.append(float(np.linalg.norm(self.at_end)))
                return None
            return "q"
        self.heard.append(self.level())
        if len(self.heard) == 1:
            return "t"  # hear the old one
        self.left -= 1
        new, old = self.heard
        self.heard = []
        return "y" if np.linalg.norm(new) < 0.97 * np.linalg.norm(old) else "n"


def test_the_made_up_listener_gets_both_ears_quieter() -> None:
    rig = SimulatedRig()
    listener = Listener(rig, answers=60)
    session = ByEar(rig, ear_session.parse_args([]), read=listener.read, say=lambda words: None,
                    clock=lambda: rig.now)
    session.run()
    gained = -20.0 * np.log10(listener.at_end)
    assert not session.followers[0].lost
    assert min(gained) > 6.0, gained
    assert max(listener.idle_levels) < 1.0  # left alone, it is never louder than the noise
    assert np.abs(rig.commands).max() == 0.0  # silent at the end


def test_a_second_tone_is_tuned_without_losing_the_first() -> None:
    rig = SimulatedRig()
    keys = [None] * 5 + ["y"] + [None] * 5 + ["s"] + [None] * 5 + ["y", "o", "y", "o"] + [None] * 5 + ["q"]
    session = ByEar(rig, ear_session.parse_args([]), tones=2, read=lambda: keys.pop(0), say=lambda words: None,
                    clock=lambda: rig.now)
    session.run()
    first, second = session.searches
    assert abs(first.best[0]) > 0.0 and abs(second.best[0]) > 0.0
    assert [one["kind"] for one in session.history] == ["start", "answer", "answer", "off", "on"]


def test_the_search_stays_within_its_largest_setting() -> None:
    search = KnobSearch(step=1.0, largest=1.5)
    for _ in range(10):
        search.answer(True)
    assert abs(search.best[0]) == pytest.approx(1.5)
