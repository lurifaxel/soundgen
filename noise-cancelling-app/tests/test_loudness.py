import pytest

from noise_cancelling import ear_rig
from noise_cancelling.first_run.loudness import TooQuiet, louder, turn_up_if_weak


def test_the_volume_rises_only_as_far_as_needed_and_never_past_the_ceiling():
    assert louder(40, 1.6) is None
    assert louder(40, 1.4) == 51
    assert louder(40, 0.9) == 64  # about what the 100 Hz room tone needed
    assert louder(40, 0.1) == 75
    assert louder(75, 0.5) is None
    assert louder(40, 0.0) is None  # nothing heard at all is no reason to turn up


def test_a_rig_turns_up_once_allowed_and_keeps_the_new_volume(monkeypatch):
    volume = [40]
    monkeypatch.setattr(ear_rig, "get_macos_output_volume", lambda: {"volume": volume[-1]})
    monkeypatch.setattr(ear_rig, "ensure_macos_output_volume", lambda v: volume.append(v) or {"ok": True})
    monkeypatch.setattr(ear_rig, "lower_output_volume", lambda limit: volume.append(min(volume[-1], limit)))
    rig = ear_rig.Rig(type("Mac", (), {"slips": 0})(), None)
    rig.watch()
    turn_up_if_weak(rig, 1.0)  # not allowed
    rig.may_turn_up = True

    with pytest.raises(TooQuiet, match="from 40 to 61"):
        turn_up_if_weak(rig, 1.0)
    rig.watch()

    assert volume[-1] == 61 and rig.spoiled() == ""
