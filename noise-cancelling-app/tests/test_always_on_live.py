import json
from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.always_on import made_up_mac, recover, rehearse_live, tune
from noise_cancelling.always_on.buffers import Buffers
from noise_cancelling.always_on.decide import Context
from noise_cancelling.always_on.live import Live
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.rehearse_live import at_ears_db, looped, made_up
from noise_cancelling.always_on.tune import Store, Tuning
from noise_cancelling.always_on.ui import Report
from noise_cancelling.always_on.verdict import verdict


def run(live, seconds: int, **context) -> list[float]:
    """Step for `seconds`, and the change at the 100 Hz hum's ears after each."""
    changes = []
    for i in range(seconds):
        live.step(Context(**{key: value if key == "away_m" else value and (key == "off" or i == 0) for key, value in context.items()}))
        changes.append(at_ears_db(live, 100.0))
    return changes


def trials(live) -> int:
    return sum(entry["kind"] == "tested" for entry in live.history)


def test_live_quiets_a_hum_and_leaves_one_in_a_dead_spot() -> None:
    live = made_up()
    run(live, 70)
    assert at_ears_db(live, 100.0) < -3
    assert at_ears_db(live, 150.0) == 0.0
    assert sorted(bool(t.bad) for t in live.tested) == [False, True]
    assert np.abs(live.rig.played).max() < 0.1  # test tones and all
    live.rig.other = looped(np.random.default_rng(1).standard_normal(8000), 0.02)
    run(live, 10)
    assert at_ears_db(live, 100.0) < -3 and not live.stopped


def test_the_first_real_run_again() -> None:
    """A mic that hears the speakers 30% off the test, then `y`, a stall, off, and a second stall."""
    live = made_up({100.0: 0.0042}, dead_hz=None)
    run(live, 45)
    assert at_ears_db(live, 100.0) < -3
    live.rig.moved = (1.3, 40)
    run(live, 12)
    assert max(run(live, 20, quieter=True)[10:]) < -3 and not live.stopped  # stable; already full, so no new look
    checked = trials(live)  # a spot check may have found the path off before any stall
    for late in (240, 90):
        live.rig.moved, live.rig.trouble = (1.3, late), "the Mac's sound stalled"
        changes = run(live, 25)
        assert max(changes) < 5 and max(changes[12:]) < -8 and not live.stopped
        assert max(run(live, 4, off=True)[1:]) == 0.0
        run(live, 12)
    assert trials(live) == checked  # no new test tones after a stall
    assert max(run(live, 4, worse=True)[1:]) == 0.0


def test_live_stops_if_its_own_sound_makes_the_noise_grow() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    run(live, 45)
    assert at_ears_db(live, 100.0) < -3
    live.rig.moved = (1.8, 250)
    changes = run(live, 30)
    # Silenced by the runaway stop, and nothing plays on the path that made it grow: the speakers are checked first.
    assert any(e["kind"] == "listened alone" for e in live.history) and 0.0 in changes
    assert live.stopped or at_ears_db(live, 100.0) <= 0.0


def test_a_hum_that_grows_again_after_the_check_anew_is_left_alone() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    run(live, 45)
    checked = 0
    for _ in range(120):  # moved again each time the speakers have just been checked
        tested = trials(live)
        if tested != checked:
            checked = tested
            live.rig.moved = (1.8, 250 * tested)
        live.step()
    assert live.stopped or (live.app.refused and at_ears_db(live, 100.0) == 0.0)


def test_a_hum_that_swells_by_itself_is_silenced_and_fades_back_in() -> None:
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 45)
    live.rig.hums[100.0] = 0.009
    run(live, 3)
    live.rig.hums[100.0] = 0.004  # gone again before the listening alone
    run(live, 25)
    assert any(e["kind"] == "listened alone" for e in live.history)
    assert not live.stopped and at_ears_db(live, 100.0) < -3


def test_the_script_runs_keys_and_stops() -> None:
    import scripts.always_on as script

    live = made_up({100.0: 0.01}, dead_hz=None)
    keys = [None] * 30 + ["y"] + [None] * 8 + ["n"] + [None] * 3 + ["q"]
    script.run(live, lambda: keys.pop(0), 600)
    assert not keys and live.app.confirmed and at_ears_db(live, 100.0) == 0.0


def test_other_sound_during_the_speaker_test() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    loud = looped(np.random.default_rng(2).standard_normal(8000), 1.0)
    live.say = lambda words: setattr(live.rig, "other", loud) if "trying each speaker" in words else None
    run(live, 19)
    assert not live.tested and any(e["kind"] == "test unsure" for e in live.history)
    live.say = lambda words: None
    live.rig.other = looped(np.random.default_rng(2).standard_normal(8000), 1e-5)
    run(live, 70)
    assert live.tested and at_ears_db(live, 100.0) < -3


def test_step_lengths_that_do_not_round_lose_nothing() -> None:
    """A real run took no hum: its steps were 59247 samples, which as seconds come back as 59246."""
    live = made_up({100.0: 0.004}, dead_hz=None)
    ask, late = live.rig.mac.recent, [1]

    def recent(seconds: float):
        if late:  # more sound arrives between asking how much there is and fetching it
            live.rig.sleep(0.025)
        return ask(seconds)

    live.rig.mac.recent = recent
    for _ in range(25):
        live.rig.sleep(59247 / 48_000 - 1.0)
        live.step()
    late.clear()
    assert not any(e["kind"] == "gap" for e in live.history)
    assert [round(t.hum.hz) for t in live.app.tones] == [100]


def test_it_says_what_it_hears_and_why_it_waits() -> None:
    live = made_up({200.0: 0.004}, dead_hz=None)
    said: list[str] = []
    live.say = said.append
    run(live, 25)
    assert any("200 Hz" in words and "outside 90 to 160 Hz" in words for words in said)
    run(live, 6, off=True)
    assert any("switched off (press o)" in words for words in said)


def test_one_clean_tone_plays_in_full_within_a_quarter_minute_and_the_run_passes() -> None:
    live = made_up({137.0: 0.004}, dead_hz=None)
    changes = []
    for _ in range(30):
        live.step()
        changes.append(at_ears_db(live, 137.0))
    assert min(changes[:16]) < -3 and changes[-1] < -3
    line, found = verdict(live.history, 137.0)
    assert line.startswith("RESULT: PASS") and found["played_sec"] < 15
    assert verdict(live.history, 100.0)[0].startswith("RESULT: FAIL")


def test_sliders_set_it_while_it_goes_on_and_back_and_the_next_start_remember(tmp_path) -> None:
    store = Store(tmp_path / "settings.json", "desk", "MacBookPro18,3")

    def session(lines: dict[int, list[str]], seconds: int) -> tuple:
        live = made_up({100.0: 0.004}, dead_hz=None)
        tuning, lines_out, waiting = Tuning(live.app, store), [], []
        report = Report(live, tuning, "desk", lines_out.append)
        live.between = lambda: waiting and tuning.line(waiting.pop(0))
        changes = []
        for i in range(seconds):
            waiting += lines.get(i, [])
            live.step(Context())
            report.send()
            changes.append(at_ears_db(live, 100.0))
        return live, [json.loads(line[3:]) for line in lines_out], changes

    live, screens, changes = session({25: ["f"], 27: ["v 0.56"], 30: ["y"], 33: ["y"], 45: ["b"]}, 52)
    assert max(changes[15:45]) < -3 and not live.stopped  # never stopped cancelling
    assert any(one["sliders"] for one in screens) and screens[-1]["sliders"] is None
    assert screens[-1]["state"] == "cancelling" and screens[-1]["place"] == "desk"
    assert any(one["ask"] for one in screens) and ["Back to before", "b"] in screens[-1]["buttons"]
    assert min(changes[35:45]) != changes[24] and changes[-1] == pytest.approx(changes[24], abs=1.0)  # back
    assert np.abs(live.rig.played).max() < 0.1
    session({25: ["f"], 27: ["v 0.56"], 30: ["y"], 33: ["y"]}, 40)
    kept = store.get(100.0)
    assert kept is not None and store.get(150.0) is None
    live, _, changes = session({}, 30)
    assert live.app.tones[0].own == kept and changes[-1] < -3
    assert Store(tmp_path / "settings.json", "bedroom", "MacBookPro18,3").get(100.0) is None


def test_each_speaker_can_be_set_alone_without_stopping(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(tune, "EARS_DIFFER_HZ", 90.0)  # always-on takes no hum this high yet
    live = made_up({100.0: 0.004}, dead_hz=None)
    tuning = Tuning(live.app, Store(tmp_path / "settings.json", "desk", "MacBookPro18,3"))
    lines = {25: ["f"], 27: ["y"], 29: ["y"], 31: ["1"], 33: ["v 0.6"], 34: ["y"], 36: ["y"], 38: ["y"], 40: ["y"],
             42: ["y"], 44: ["y"], 46: ["y"], 48: ["y"]}
    for i in range(55):
        for line in lines.get(i, []):
            assert tuning.line(line)
        live.step(Context())
    left, right = tuning.store.get(100.0)
    assert tuning.slides is None and left != right and not live.stopped
    assert live.app.tones[0].pair[0] != live.app.tones[0].pair[1]
    assert np.abs(live.rig.played).max() < 0.1


def test_a_long_delay_from_speakers_to_microphone_still_tests_and_quiets(monkeypatch) -> None:
    ways = ((0.8, 24_000), (0.7, 24_060))  # half a second: what the larger sound buffer may give
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 45)
    assert live.delay_sec == 0.5 and not live.stopped
    assert at_ears_db(live, 100.0) < -3


def test_blocks_stamped_early_are_no_stall_and_a_real_one_still_is() -> None:
    live = made_up({100.0: 0.004}, dead_hz=None)
    live.rig.early = True
    run(live, 45)
    assert not any(e["kind"] == "spoiled" for e in live.history) and at_ears_db(live, 100.0) < -3
    live.rig.stalled_sec = 0.035
    run(live, 20)
    assert sum(e["kind"] == "spoiled" for e in live.history) == 1 and at_ears_db(live, 100.0) < -3


def test_a_saved_pitch_plays_after_one_test_turn(tmp_path, monkeypatch) -> None:
    ways = ((0.8, 45_120), (0.7, 45_180))  # 0.94 s, as the real Mac says
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)

    def session(size_off: float = 1.0) -> tuple:
        live = made_up({100.0: 0.004, 49.0: 0.0008}, dead_hz=None)  # 14 dB below: it held up the quick way
        left, right = (live.rig.path(100.0) * np.exp(1.0j) * part / 1.5 for part in (0.8, 0.7))  # other timing then
        both = left + right
        times = predicted_knob(rehearse_live.MODEL, 100.0) * rehearse_live.EARS_DIFFER
        store = Store(tmp_path / f"{size_off}.json", "desk", rehearse_live.MODEL)
        store.put(100.0, (times, times), (left / both, right / both), abs(both) * size_off)
        live.known = store.speakers_at
        Tuning(live.app, store)  # which makes the app recall from it
        for _ in range(40):
            live.step()
            if at_ears_db(live, 100.0) < -10:
                break
        return live, live.rig.mac.heard_samples / made_up_mac.SAMPLE_RATE

    live, took = session()
    [tested] = [e for e in live.history if e["kind"] == "tested"]
    assert tested["probed"] and took < 9, (took, live.history)
    assert np.abs(live.rig.played).max() < 0.1 and not live.stopped
    live, slow = session(size_off=3.0)  # heard a third as loud as when saved: something moved, so all of the test
    assert any(e["kind"] == "probe refused" for e in live.history) and slow > took + 2
    assert at_ears_db(live, 100.0) < -10


def test_with_the_real_macs_delay_an_unsure_path_is_still_corrected_and_a_drifting_hum_followed(monkeypatch) -> None:
    ways = ((0.8, 45_120), (0.7, 45_180))  # 0.94 s: longer than a step leaves time for, after a new command
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    for module in ("live", "refine"):  # every test counts as unsure
        monkeypatch.setattr(f"noise_cancelling.always_on.{module}.HOLD_DOUBT", -1.0)
    monkeypatch.setattr(Live, "_probed", lambda *args: False)
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 45)
    assert any(e["kind"] == "path" for e in live.history) and at_ears_db(live, 100.0) < -8

    monkeypatch.undo()
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 40)
    live.rig.hums = {100.003: 0.004}  # a pump a little faster than when it was taken
    for _ in range(60):
        live.step()
    assert abs(live.app.tones[0].hum.hz - 100.003) < 0.001 and not live.stopped


def test_a_hum_that_glides_as_on_the_real_mac_keeps_its_drop(monkeypatch) -> None:
    ways = ((0.8, 45_120), (0.7, 45_180))
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({}, dead_hz=None)
    at = made_up_mac.SAMPLE_RATE
    def glide(s: np.ndarray) -> np.ndarray:  # as sample `s` of the room hears it
        return 0.0028 * np.cos(2 * np.pi * (120.0 * s / at + (s / at + 6.0) ** 2 * 0.2 / 60 / 2))

    def room(s: np.ndarray) -> np.ndarray:  # and a little other sound, as a room has
        wob = np.cos(2 * np.pi * 0.37 * s / at + 1.0) * np.cos(2 * np.pi * 120.0 * s / at + 2.0)
        return glide(s) + 0.02 * 0.0028 * wob

    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both))
    while live.rig.mac.heard_samples < 45 * at:
        live.step()

    heard = live.rig.mac.heard_samples
    own = sum(gain * np.concatenate([np.zeros(late), live.rig.played[: heard - late, speaker]])
              for speaker, gain, late in live.rig.ways())
    last = slice(heard - 25 * at, heard)
    phase = 2 * np.pi * (120.0 * np.arange(heard) / at + (np.arange(heard) / at + 6.0) ** 2 * 0.2 / 60 / 2)
    wanted = -np.real(setting * 0.0028 * np.exp(1j * phase))
    left_over = np.mean((0.7 * own[last] - wanted[last]) ** 2) / np.mean(wanted[last] ** 2)
    assert 10 * np.log10(left_over) < -8  # an exact setting at 0.7 gives -10.5, the run on the Mac read -1 to -12
    assert not any(e["kind"] == "path" for e in live.history)


def _glide_with_secondary_test(monkeypatch, follow: bool) -> float:
    from noise_cancelling.always_on import live as live_module
    from noise_cancelling.always_on import speaker_test

    ways = ((0.8, 45_120), (0.7, 45_180))
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    monkeypatch.setattr(speaker_test, "_judge_quickly", lambda *args: None)
    monkeypatch.setattr(speaker_test, "ROUNDS_MOST", 2)
    if not follow:
        def old_measure(live, hums, playing):
            return live_module.measure(live._play_each, live.rig, hums, playing, live.args.max_anti_amplitude,
                                       settle=max(speaker_test.SETTLE_SEC, live.delay_sec + live_module.SETTLE_SPARE_SEC))

        monkeypatch.setattr(Live, "_measure_following", old_measure)
    live = made_up({}, dead_hz=None)
    rate = made_up_mac.SAMPLE_RATE

    def phase(samples):
        t = samples / rate
        return 2 * np.pi * (120 * t + (t + 6) ** 2 * 0.2 / 120)

    def room(samples):
        t = samples / rate
        return 0.0028 * np.cos(phase(samples)) + 0.00015 * (t > 9) * np.cos(2 * np.pi * 93 * t)

    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both)) if abs(hz - 120) < 1 else None
    while live.rig.mac.heard_samples < 46 * rate and not live.stopped:
        live.step()
    assert not live.stopped
    assert any(e["kind"] == "tested" and e["rounds"] == 2 for e in live.history)
    samples = np.arange(42 * rate, 46 * rate)
    own = sum(gain * live.rig.played[samples - late, speaker] for speaker, gain, late in live.rig.ways())
    wanted = -np.real(setting * 0.0028 * np.exp(1j * phase(samples)))
    return float(10 * np.log10(np.mean((0.7 * own - wanted) ** 2) / np.mean(wanted ** 2)))


def test_a_long_secondary_test_keeps_following_the_glide(monkeypatch) -> None:
    with monkeypatch.context() as control:
        baseline = _glide_with_secondary_test(control, False)
    corrected = _glide_with_secondary_test(monkeypatch, True)
    # Without following it is not as far behind as it was: listening through the test now helps that case too.
    assert corrected < -6 and corrected < baseline - 1


def test_after_the_mac_is_moved_the_speakers_are_checked_again_and_it_quiets_as_before(monkeypatch) -> None:
    ways = ((0.8, 45_120), (0.7, 45_180))  # the real Mac's delay
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 30)
    live.rig.moved = (1.0, 200)  # its speakers are now heard 150 degrees later
    run(live, 45)
    assert any(e["kind"] == "check anew" for e in live.history) and not live.stopped
    assert at_ears_db(live, 100.0) < -6


@pytest.mark.parametrize("sec", [0.017, 0.021])
def test_it_cancels_on_through_a_stall_that_says_how_long_it_was(sec: float) -> None:
    """The real Mac's stalls: both stamps move and the speakers are that much later, 150 to 200 degrees of 100 Hz."""
    live = made_up({100.0: 0.0042}, dead_hz=None)
    run(live, 45)
    live.rig.stall(sec)
    changes = run(live, 20)
    assert max(changes) < 3 and max(changes[13:]) < -7 and not live.stopped  # a brief check of the speakers in between
    assert trials(live) == 1


def test_a_kept_setting_far_harder_than_what_cancels_at_the_mac_is_not_used(tmp_path) -> None:
    store = Store(tmp_path / "s.json", "desk", "model")
    split = (0.77 + 0.12j, 0.23 - 0.12j)
    store.put(150.0, (4.43 + 0.78j, 5.22 + 1.04j), split, 0.34)  # the real Mac's, of 31 December
    assert store.get(150.0) is None and store.speakers_at(150.0) == (split, 0.34)
    store.put(150.0, (1.3 + 1.2j, 1.3 + 1.2j), split, 0.34)
    assert store.get(150.0) == (1.3 + 1.2j, 1.3 + 1.2j)


def test_a_hum_the_stop_gave_up_on_is_tried_again_after_a_wait(monkeypatch) -> None:
    monkeypatch.setattr(recover, "RETRY_SEC", 20.0)
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 30)
    live.app.refused.append(100.0)
    live.doubt.bench(100.0, live.at / made_up_mac.SAMPLE_RATE, 0)
    assert max(run(live, 15)[8:], default=0.0) > -1  # silent meanwhile
    run(live, 30)
    assert not live.app.refused and trials(live) == 2 and at_ears_db(live, 100.0) < -6


def test_a_swell_of_the_hum_itself_is_heard_as_the_rooms_own_at_a_long_delay(monkeypatch) -> None:
    """With the large buffer our tone was still in what was "listened to alone", so a swell counted against it."""
    monkeypatch.setattr(made_up_mac, "WAYS", ((0.8, 45120), (0.7, 45180)))
    monkeypatch.setattr(rehearse_live, "WAYS", made_up_mac.WAYS)
    live = made_up({150.0: 0.004}, dead_hz=None)
    run(live, 40)
    live.rig.hums = {150.0: 0.0068}
    run(live, 30)
    alone = [e for e in live.history if e["kind"] == "listened alone"]
    assert all(e["still_loud"] for e in alone) and trials(live) == 1


def test_a_hum_that_stops_and_returns_is_not_checked_again() -> None:
    live = made_up({100.0: 0.004}, dead_hz=None)
    run(live, 30)
    live.rig.hums = {100.0: 0.0}
    for _ in range(20):
        live.step()
    live.rig.hums = {100.0: 0.004}
    run(live, 20)
    assert trials(live) == 1 and at_ears_db(live, 100.0) < -6


def test_a_hum_set_before_is_played_as_soon_as_its_probe_passes() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    left, right = (live.rig.path(100.0) * part / 1.5 for part in (0.8, 0.7))
    live.known = lambda hz: ((left / (left + right), right / (left + right)), abs(left + right))
    live.app.recall = lambda hz: (1.0 + 0j, 1.0 + 0j)
    while not any(e["kind"] == "tested" for e in live.history):
        live.step()
    assert live.app.tones[0].share == 1.0 and live.app.tones[0].command
    live.step()
    assert not live.app.tones[0].hum.lost


def test_a_small_buffer_that_keeps_stalling_is_widened_and_the_speakers_checked_again(monkeypatch) -> None:
    ways = ((0.8, 8_640), (0.7, 8_700))  # the small buffer: 0.18 s
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({100.0: 0.004}, dead_hz=None)
    opened = []

    def open_stream(*large):
        opened.append(large)
        live.rig.moved = (1.0, 36_480 if large else 0)  # the large one is heard at 0.94 s
        return SimpleNamespace(start=lambda: None, stop=lambda: None, close=lambda: None,
                               latency=(0.47, 0.47) if large else (0.09, 0.09))

    sound = Buffers(live.rig.mac, open_stream, None)
    run(live, 30)
    live.rig.mac.slips = 1
    live.step()
    sound.watch(live)
    assert opened == [()]  # one may be chance
    live.rig.mac.slips = 2
    live.step()
    sound.watch(live)
    assert opened[-1] == (2048, 0.25) and live.delay_sec == 0.94
    run(live, 45)
    assert any(e["kind"] == "check anew" for e in live.history) and not live.stopped
    assert at_ears_db(live, 100.0) < -6


@pytest.mark.parametrize("saved", [False, True])
def test_at_the_short_delay_a_slightly_moved_mac_is_noticed_and_quiets_again(monkeypatch, saved) -> None:
    ways = ((0.8, 8_640), (0.7, 8_700))
    monkeypatch.setattr(made_up_mac, "WAYS", ways)
    monkeypatch.setattr(rehearse_live, "WAYS", ways)
    live = made_up({100.0: 0.004}, dead_hz=None)
    live.app.strength = 1.0
    run(live, 30)
    assert all(e["off"] < 0.4 for e in live.history if e["kind"] == "spot check")
    if saved:
        live.known = lambda hz: ((one.split, abs(one.path)) if (one := live._tested(hz)) else None)
    live.rig.moved = (1.3, 60)  # a nudge: not enough to make it swing
    run(live, 90)
    assert any(e["kind"] == "check anew" for e in live.history) and not live.stopped
    assert at_ears_db(live, 100.0) < -6


def test_above_160_hz_only_a_setting_measured_beside_the_head_is_played(tmp_path) -> None:
    for kept in (False, True):
        live = made_up({200.0: 0.01}, dead_hz=None)
        store = Store(tmp_path / f"{kept}.json", "desk", live.model)
        if kept:
            store.put(200.0, (1.0, 1.0))  # as if the phone had found the Mac's own spot
        live.known = store.speakers_at
        Tuning(live.app, store)
        run(live, 40)
        heard = live.rig.mac.recent(1)[0]
        left = 2 * abs(np.mean(heard * np.exp(-2j * np.pi * 200.0 * np.arange(heard.size) / 48000)))
        assert bool(live.tested) == kept
        assert (left < 0.003) == kept, left


@pytest.mark.parametrize("hz", [60.0, 700.0])
def test_any_hum_the_listener_asks_for_is_tried(hz: float) -> None:
    live = made_up({hz: 0.01}, dead_hz=None)
    run(live, 30)
    assert not live.app.tones  # not by itself: nobody has said it helps there
    live.app.asked.append(hz)
    run(live, 40)
    assert [round(t.hum.hz) for t in live.app.tones] == [hz]
    assert any(t.command for t in live.app.tones)


def test_a_high_tone_gives_way_as_the_head_moves() -> None:
    live = made_up({700.0: 0.01}, dead_hz=None)
    live.app.asked.append(700.0)
    run(live, 60)
    full = abs(live.app.tones[0].command)
    run(live, 5, away_m=0.2)
    assert full > 0 and abs(live.app.tones[0].command) == 0
    run(live, 5)
    assert abs(live.app.tones[0].command) > 0.5 * full


def test_a_high_hum_is_heard_as_loud_as_it_is() -> None:
    live = made_up({1000.0: 0.01}, dead_hz=None)
    live.app.asked.append(1000.0)
    run(live, 40)
    assert abs(abs(live.app.tones[0].hum.z) / (0.01 * 1.0) - 1.0) < 0.1
