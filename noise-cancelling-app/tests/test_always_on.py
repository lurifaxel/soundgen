import numpy as np

from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.rehearse import HUM, rehearse
from noise_cancelling.simulate_always_on import left, recording_changes


def test_always_on_plays_only_when_it_should_and_fades_out():
    rows = rehearse()
    part = {name: [r for r in rows if r["part"] == name] for name in {r["part"] for r in rows}}
    for name in ("quiet room", "music", "call", "talk in the room", "after worse"):
        assert not any(r["commands"] for r in part[name][5 if name == "talk in the room" else 1:]), name
    for name in ("hum", "hum again", "hum after talk", "back", "hum back"):
        assert len(part[name][-1]["commands"]) == len(HUM), name
        assert all(db < -3 for db in part[name][-1]["change_db"].values()), name
    assert part["chair empty"][5]["commands"] and not part["chair empty"][-1]["commands"]
    assert not part["hum gone"][-1]["commands"]


def test_nothing_is_guessed_above_the_low_hums():
    assert predicted_knob("any", 100.0) is not None
    assert predicted_knob("any", 300.0) is None


def test_a_half_strength_guess_can_only_add_a_little():
    assert left(np.array([-1.0, -1e9]), 0.5).max() < 1.95  # ears needing the opposite of the guess, and none
    whole, tone = recording_changes([(100.0, 0.5)], np.array([[0.1, 0.1]]))
    assert -3.1 < whole < -2.9 and tone < -15
