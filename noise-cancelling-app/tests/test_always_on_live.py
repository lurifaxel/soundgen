import numpy as np

from noise_cancelling.always_on.decide import Context
from noise_cancelling.always_on.rehearse_live import at_ears_db, looped, made_up


def run(live, seconds: int, **context) -> None:
    for _ in range(seconds):
        live.step(Context(**context))


def test_live_quiets_a_hum_and_leaves_one_in_a_dead_spot() -> None:
    live = made_up()
    run(live, 45)
    assert at_ears_db(live, 100.0) < -3
    assert at_ears_db(live, 150.0) == 0.0
    assert len(live.tested) == 2
    assert np.abs(live.rig.played).max() < 0.5  # test tones and all
    live.rig.other = looped(np.random.default_rng(1).standard_normal(8000), 0.02)
    run(live, 10)
    assert at_ears_db(live, 100.0) < -3 and not live.stopped
    live.step(Context(off=True))
    assert not np.abs(live.rig.played[live.rig.mac.heard_samples - 4800 : live.rig.mac.heard_samples]).max() > 1e-3 \
        or at_ears_db(live, 100.0) == 0.0


def test_live_stops_if_its_own_sound_makes_the_noise_grow() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    run(live, 40)
    assert at_ears_db(live, 100.0) < -3
    live.rig.moved = (1.8, 92)
    run(live, 30)
    assert live.stopped or at_ears_db(live, 100.0) == 0.0


def test_the_script_runs_keys_and_stops(monkeypatch, tmp_path) -> None:
    import scripts.always_on as script

    live = made_up({100.0: 0.01}, dead_hz=None)
    keys = [None] * 30 + ["y"] + [None] * 8 + ["n"] + [None] * 3 + ["q"]
    script.run(live, lambda: keys.pop(0), 600)
    assert not keys and live.app.strength == 1.0 and at_ears_db(live, 100.0) == 0.0


def test_other_sound_during_the_speaker_test_and_a_stall() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    loud = looped(np.random.default_rng(2).standard_normal(8000), 0.3)
    live.say = lambda words: setattr(live.rig, "other", loud) if "testing" in words else None  # it starts with the test
    run(live, 18)
    assert not live.tested and any(e["kind"] == "test spoiled" for e in live.history)
    live.say = lambda words: None
    live.rig.other = looped(np.random.default_rng(2).standard_normal(8000), 1e-5)
    run(live, 70)
    assert live.tested and at_ears_db(live, 100.0) < -3
    live.rig.trouble = "the Mac's sound stalled"
    live.step()
    assert not live.tested
    run(live, 40)
    assert at_ears_db(live, 100.0) < -3
