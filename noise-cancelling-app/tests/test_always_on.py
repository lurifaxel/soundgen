import numpy as np

from noise_cancelling.always_on.decide import in_a_dip
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.rehearse import HUM, rehearse
from noise_cancelling.simulate_always_on import left, recording_changes


def test_always_on_keeps_a_hum_through_other_sound_and_fades_when_it_should():
    rows = rehearse()
    part = {name: [r for r in rows if r["part"] == name] for name in {r["part"] for r in rows}}
    assert not any(r["commands"] for r in part["quiet room"] + part["after worse"][1:])
    for name in ("hum", "music", "hum again", "back", "hum back"):
        assert len(part[name][-1]["commands"]) == len(HUM), name
    for row in part["music"] + part["hum again"]:
        assert len(row["commands"]) == len(HUM) and all(db < -3 for db in row["change_db"].values()), row
    assert part["chair empty"][5]["commands"] and not part["chair empty"][-1]["commands"]
    assert all(abs(c) < 1e-3 for c in part["hum gone"][-1]["commands"].values())


def test_a_tone_where_the_speakers_hardly_reach_the_microphone_is_left_alone():
    assert in_a_dip(lambda hz: 0.05 if 140 < hz < 160 else 1.0, 150.0)
    assert not in_a_dip(lambda hz: 0.05 if 140 < hz < 160 else 1.0, 100.0)


def test_nothing_is_guessed_above_the_low_hums():
    assert predicted_knob("any", 100.0) is not None
    assert predicted_knob("any", 300.0) is None


def test_a_half_strength_guess_can_only_add_a_little():
    assert left(np.array([-1.0, -1e9]), 0.5).max() < 1.95  # ears needing the opposite of the guess, and none
    whole, tone = recording_changes([(100.0, 0.5)], np.array([[0.1, 0.1]]))
    assert -3.1 < whole < -2.9 and tone < -15
