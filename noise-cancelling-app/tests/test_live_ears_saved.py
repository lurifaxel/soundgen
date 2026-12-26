"""The ears are measured once, and a later run uses that, turned by what the speaker test hears."""

from __future__ import annotations

import numpy as np
from test_live_ears import Room

from noise_cancelling import live_ears_saved
from noise_cancelling.first_run.rehearsal import SimulatedRig


def measure_and_keep(tmp_path) -> None:
    room = Room(["e", "q"], camera=False)
    room.session.store = tmp_path / "ears.json"
    room.session.run()
    assert room.session.store.is_file()


def later(tmp_path, rig: SimulatedRig, keys=("e", "c", "q")) -> Room:
    """A later run: the sound system's delay is another one."""
    room = Room(list(keys), camera=False)
    room.rig = room.session.rig = rig
    room.session.store = tmp_path / "ears.json"
    room.session.run()
    return room


class Restarted(SimulatedRig):
    """Everything from the speakers arrives later than in the first run."""

    change = np.exp(-0.9j)

    def _hear(self, frequency_hz: float) -> np.ndarray:
        sound = super()._hear(frequency_hz)
        sound[:, 1:] *= self.change
        return sound


def test_a_later_run_needs_no_holds(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = later(tmp_path, Restarted())
    assert sum("Hold the phone" in words for words in room.asked) == 2, room.asked  # only `c`'s two ears
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_an_old_measurement_is_not_used(tmp_path, monkeypatch) -> None:
    measure_and_keep(tmp_path)
    monkeypatch.setattr(live_ears_saved, "MAX_AGE_SEC", -1.0)
    room = later(tmp_path, Restarted())
    assert any("long ago" in words for words in room.said), room.said
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()
