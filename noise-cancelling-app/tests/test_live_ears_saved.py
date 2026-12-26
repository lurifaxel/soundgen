"""The ears are measured once, and a later run uses that, turned by what the speaker test hears."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
from test_live_ears import Room

from noise_cancelling import live_ears_saved
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.live_ears_saved import by_level, changed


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


def test_a_moved_mac_is_told_apart_from_a_new_volume_or_delay() -> None:
    paths = [np.array([0.08 + 0.01j, 0.02 - 0.03j])]
    assert changed(paths, [paths[0] * 0.95 * np.exp(1.2j)]) is not None
    assert changed(paths, [paths[0] * 1.65]) is not None  # the volume was turned up
    assert changed(paths, [paths[0] * np.array([1.0, 1.25 * np.exp(0.3j)])]) is None


def test_one_speaker_that_only_got_louder_is_corrected_without_a_second_test() -> None:
    paths = [np.array([0.08 + 0.01j, 0.02 - 0.03j])]
    louder = [paths[0] * np.array([0.97, 1.2]) * np.exp(0.8j)]
    assert changed(paths, louder) is None
    assert np.allclose(by_level(paths, louder)[0] * paths[0], louder[0])
    assert by_level(paths, [paths[0] * np.array([1.0, 1.16 * np.exp(0.23j)])]) is None  # the Mac slid 20 cm


def test_one_measurement_is_kept_for_each_pitch(tmp_path) -> None:
    measure_and_keep(tmp_path)
    path = tmp_path / "ears.json"
    session = SimpleNamespace(head=None, rig=SimpleNamespace(frequencies=[220.0], play=lambda *a: None,
                                                             mac_tones=lambda s: (np.array([1.0]), 0.0)),
                              sleep=lambda s: None, references=[SimpleNamespace(paths=np.array([0.1, 0.1]))],
                              positions=[])
    live_ears_saved.save(path, session)
    live_ears_saved.save(path, session)
    assert [round(one["frequencies"][0]) for one in live_ears_saved._kept(path)][0] == 220
    assert len(live_ears_saved._kept(path)) == 2
    room = later(tmp_path, Restarted())  # the first pitch again: still no holds
    assert sum("Hold the phone" in words for words in room.asked) == 2, room.asked


def test_one_speaker_test_that_is_off_does_not_cost_the_measurement(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = Room(["e", "c", "q"], camera=False)
    room.rig = room.session.rig = Restarted()
    room.session.store = tmp_path / "ears.json"
    test_speakers, tests = room.session._test_speakers, []

    def first_one_off(quiet: bool = False) -> list:
        tests.append(quiet)
        found = test_speakers(quiet)
        return [replace(one, paths=one.paths * np.array([1.0, 1.5])) for one in found] if len(tests) == 1 else found

    room.session._test_speakers = first_one_off
    room.session.run()
    assert [e["kind"] for e in room.session.history if e["kind"] in ("speakers differ", "reused", "not reused")] == [
        "speakers differ", "reused"], room.said
    assert tests == [True, False]
    assert any(words.startswith("Sit as you will sit") for words in room.said), room.said


def test_a_start_on_what_is_saved_asks_nothing_and_plays_no_loud_test(tmp_path) -> None:
    measure_and_keep(tmp_path)
    room = Room(["e", "q"], camera=False)
    room.rig = room.session.rig = Restarted()
    room.session.store = tmp_path / "ears.json"
    room.session.run()
    assert any(e["kind"] == "reused" for e in room.session.history), room.said
    assert not any("test tones" in words for words in room.said), room.said
