import numpy as np
import pytest

from noise_cancelling.always_on.decide import CAUTIOUS, TRUSTED, AlwaysOn, Context, Tone, in_a_dip
from noise_cancelling.always_on.follow import Hum
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.rehearse import HUM, rehearse
from noise_cancelling.always_on.take import clean_hum
from noise_cancelling.simulate_always_on import left, recording_changes


def test_always_on_keeps_a_hum_through_other_sound_and_fades_when_it_should():
    rows = rehearse()
    part = {name: [r for r in rows if r["part"] == name] for name in {r["part"] for r in rows}}
    assert not any(r["commands"] for r in part["quiet room"] + part["after worse"][9:])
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


def test_a_yes_is_about_the_hum_that_was_playing_and_no_other():
    app = AlwaysOn(path=lambda hz: 0.5 + 0j, largest=1.0)
    app.tones = [Tone(Hum(100.0, 0.1 + 0j, 0.0), share=1.0)]
    app.step(np.zeros(48_000), Context(quieter=True))
    assert app.confirmed == [100.0]
    app.tones = [Tone(Hum(hz, 0.1 + 0j, 0.0), share=1.0) for hz in (100.0, 140.0)]  # that one again, and another
    other = app.tones[1]
    app._set(app.tones[0], 1.0)
    app._set(other, 1.0)
    full, soft = (abs(t.command) / abs(predicted_knob("stand-in", t.hum.hz) * t.hum.z / 0.5) for t in app.tones)
    assert full == pytest.approx(TRUSTED) and soft == pytest.approx(CAUTIOUS)


def test_no_moves_on_through_four_settings_and_then_leaves_the_hum():
    app = AlwaysOn(path=lambda hz: 0.5 + 0j, largest=1.0)
    app.tones = [Tone(Hum(100.0, 0.1 + 0j, 0.0), share=1.0)]
    app.step(np.zeros(48_000), Context(worse=True))  # the first "no" starts on one hum at a time
    assert app.trying == 100.0 and app.setting(100.0) == 0
    turned = []
    for answer in range(4):
        app.tones = [Tone(Hum(100.0, 0.1 + 0j, 0.0), share=1.0)]
        app._set(app.tones[0], 1.0)
        turned.append(np.angle(app.tones[0].command / -predicted_knob("stand-in", 100.0), deg=True))
        app.step(np.zeros(48_000), Context(worse=True))
        assert bool(app.refused) == (answer == 3)
    assert turned == pytest.approx([0.0, 90.0, -90.0, 180.0]) or turned == pytest.approx([0.0, 90.0, -90.0, -180.0])


def test_hums_are_tried_one_at_a_time_loudest_first_and_each_keeps_its_answer():
    app = AlwaysOn(path=lambda hz: 0.5 + 0j, largest=1.0, model="MacBookPro18,3")
    app.tones = [Tone(Hum(hz, level + 0j, 0.0), share=1.0, frozen=True) for hz, level in ((120.0, 0.02), (100.0, 0.1))]
    quiet = np.zeros(48_000)

    def playing() -> list[float]:
        return sorted(t.hum.hz for t in app.tones if t.command)

    app.step(quiet, Context(worse=True))
    assert app.trying == 100.0 and playing() == [100.0]
    app.step(quiet, Context(worse=True))
    assert app.setting(100.0) == 1 and app.setting(120.0) == 0
    app.step(quiet, Context(quieter=True))
    for _ in range(8):
        app.step(quiet, Context())
    assert app.confirmed == [100.0] and app.trying == 120.0 and playing() == [100.0, 120.0]
    app.step(quiet, Context(quieter=True))
    assert not app.tuning and app.trying is None and app.setting(100.0) == 1 and app.setting(120.0) == 0


def test_rejected_phase_updates_preserve_confidence_until_normal_reading() -> None:
    level = 0.0028
    variance = (0.2 * level) ** 2
    hum = Hum(120.0, level + 0j, variance)
    for _ in range(15):
        hum.follow_phase(level * np.exp(0.25j), 1e-12, 1.3, 0.0, 0.5)
    assert hum.variance == variance and abs(hum.z) == level
    samples = np.arange(4000)
    hum.hear(level * np.cos(2 * np.pi * 120 * samples / 4000), 0, 4000, 0.5)
    assert not hum.lost and abs(hum.z) == pytest.approx(level)


def test_a_hum_with_overtones_counts_as_the_only_thing_there() -> None:
    rate = 4000
    t = np.arange(4 * rate) / rate
    hum = sum(level * np.cos(2 * np.pi * times * 100.0 * t) for times, level in ((1, 0.01), (2, 0.006), (3, 0.004)))
    found = clean_hum(hum, 0, rate)
    assert found is not None and abs(found.hz - 100.0) < 0.1
    assert clean_hum(hum + 0.008 * np.cos(2 * np.pi * 247.0 * t), 0, rate) is None


def test_a_louder_hum_out_of_reach_does_not_hide_a_saved_one() -> None:
    t = np.arange(2 * 4000) / 4000
    noise = 0.004 * np.cos(2 * np.pi * 110.0 * t) + 0.01 * np.cos(2 * np.pi * 210.0 * t)
    hum = clean_hum(noise, 0, 4000, lambda hz: abs(hz - 110.0) <= 1.0 or None)
    assert hum is not None and abs(hum.hz - 110.0) < 0.1
