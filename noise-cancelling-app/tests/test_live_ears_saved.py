"""The ears are measured once, and a later run uses that, after checking that it still fits."""

from __future__ import annotations

import numpy as np
from test_live_ears import Room

from noise_cancelling.first_run.rehearsal import SimulatedRig


def measure_and_keep(tmp_path) -> None:
    room = Room(["e", "q"], camera=False)
    room.session.store = tmp_path / "ears.json"
    room.session.run()
    assert room.session.store.is_file()


def later(tmp_path, rig: SimulatedRig, answer: str = "", keys=("e", "c", "q")) -> Room:
    """A later run: the sound system's delay is another one."""
    room = Room(list(keys), camera=False)
    room.rig = room.session.rig = rig
    room.session.store = tmp_path / "ears.json"
    real_read = room.session.read

    def read():
        if room.answer and "or type s" in room.asked[-1]:
            room.answer = False
            return answer
        return real_read()

    room.session.read = read
    room.session.run()
    return room


class Restarted(SimulatedRig):
    """Everything from the speakers arrives later than in the first run."""

    change = np.exp(-0.9j)

    def _hear(self, frequency_hz: float) -> np.ndarray:
        sound = super()._hear(frequency_hz)
        sound[:, 1:] *= self.change
        return sound


class NoiseMoved(Restarted):
    def _hear(self, frequency_hz: float) -> np.ndarray:
        sound = super()._hear(frequency_hz)
        sound[1:, 0] *= np.exp(2.0j)  # the noise reaches the ears otherwise, and the MacBook as before
        return sound


def test_a_later_run_needs_one_check_and_no_holds(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = later(tmp_path, Restarted())
    assert sum("Hold the phone" in words for words in room.asked) == 3, room.asked  # the check, and `c`'s two ears
    assert "it still fits" in room.said
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_a_later_run_can_go_on_without_the_phone(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = later(tmp_path, Restarted(), answer="s")
    assert any(words.startswith("not checked") for words in room.said)
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_what_no_longer_fits_is_measured_again(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = later(tmp_path, NoiseMoved())
    assert any("no longer fits" in words for words in room.said), room.said
    assert any("RIGHT ear, microphone" in words for words in room.asked), room.asked
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()
