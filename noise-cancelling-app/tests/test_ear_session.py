import cmath
from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.ear_session import back_off_if_distorting, cancel_at_ears, follow, parse_args
from noise_cancelling.first_run import rehearsal
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet

ONE_NOISE = {"mac": 0.02 - 0.01j, "left": 0.03 + 0.005j, "right": -0.01 + 0.025j}
ONE_SPEAKERS = {"mac": [1.0 + 0.4j, -0.3 + 0.5j], "left": [0.6 - 0.1j, 0.2 + 0.2j], "right": [0.1 + 0.3j, 0.5 + 0.1j]}
SECOND_TONE = 0.7 * cmath.exp(1.2j)  # the second tone differs from the first by this much
NOISE = {place: value * np.array([1.0, SECOND_TONE]) for place, value in ONE_NOISE.items()}
SPEAKERS = {place: np.array([row, np.array(row) * np.array([1j, -1])]) for place, row in ONE_SPEAKERS.items()}


class FakeRig:
    """A room with two tones: the phone is wherever the last prompt put it."""

    def __init__(self, phone_clock: float = 0.04) -> None:
        self.now, self.noise_drifts, self.phone_clock = 0.0, np.array([0.1, -0.07]), phone_clock
        self.commands, self.drifts = np.zeros((2, 2), dtype=complex), np.zeros(2)
        self.phone_at, self.gain = "right", 1.0
        self.tuned, self.lag_sec = np.zeros(2), 0.0

    def ask(self, prompt: str) -> None:
        if "LEFT" in prompt or "RIGHT" in prompt or "left" in prompt or "right" in prompt:
            self.phone_at = "left" if "left" in prompt.lower() else "right"
        self.now += 5.0

    def find_tones(self, listen_sec: float, max_tones: int):
        return [200.0, 300.0]

    def retune(self, drifts) -> None:
        self.tuned = self.tuned + np.array(drifts)

    def play(self, commands, drifts=None) -> None:
        self.commands = np.array(commands)
        self.drifts = np.zeros(2) if drifts is None else np.array(drifts)

    def at(self, place: str, time: float) -> np.ndarray:
        played = self.commands * np.exp(1j * self.drifts * time)[:, None]
        noise = self.gain * NOISE[place] * np.exp(1j * (self.noise_drifts - self.tuned) * time)
        return noise + np.einsum("ts,ts->t", SPEAKERS[place], played)

    def mac_tones(self, seconds: float):
        return self.at("mac", self.now + self.lag_sec), self.now + self.lag_sec

    def phone_tones(self):
        self.now += 1.0
        return self.at(self.phone_at, self.now) * cmath.exp(1j * (self.phone_clock * self.now + 2.0)), self.now, 1.0

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_a_session_quiets_both_ears_and_measures_it(capsys) -> None:
    rig, report = FakeRig(), {}
    args = parse_args(["--max-anti-amplitude", "0.5"])

    cancel_at_ears(args, rig, report, ask=rig.ask)

    assert [ear["side"] for ear in report["ears"]] == ["left", "right"]
    assert min(ear["reduction_db"] for ear in report["ears"]) > 30.0


def test_a_late_mac_reading_does_not_spoil_the_calibration() -> None:
    rig, report = FakeRig(), {}
    rig.lag_sec = 0.8

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.5"]), rig, report, ask=rig.ask)

    assert min(ear["reduction_db"] for ear in report["ears"]) > 30.0


def test_a_noise_that_grows_never_pushes_the_speakers_past_their_limit() -> None:
    rig, played = FakeRig(), []
    play = rig.play

    def noted(commands, drifts=None) -> None:
        played.append(np.abs(commands).max())
        if len(played) == 30:  # once cancelling has started, the noise becomes ten times as loud
            rig.gain = 10.0
        play(commands, drifts)

    rig.play = noted

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.05"]), rig, {}, ask=rig.ask)

    assert max(played) == pytest.approx(0.05)


def test_a_bumped_reading_is_measured_again(capsys) -> None:
    rig, report = FakeRig(), {}
    hear, calls = rig.phone_tones, []

    def bumped():
        phasors, time, seconds = hear()
        calls.append(time)
        return (phasors * 3.0 if len(calls) == 4 else phasors), time, seconds  # one window, first hold

    rig.phone_tones = bumped

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.5"]), rig, report, ask=rig.ask)

    assert "LEFT ear readings are unsteady" in capsys.readouterr().out
    assert min(ear["reduction_db"] for ear in report["ears"]) > 30.0


def test_unsteady_readings_are_only_kept_when_the_user_says_so(capsys) -> None:
    rig, asked = FakeRig(), []
    hear, windows = rig.phone_tones, []

    def shaky():
        phasors, time, seconds = hear()
        windows.append(time)
        return phasors * (3.0 if len(windows) % 7 == 0 else 1.0), time, seconds  # one bad window per hold

    def ask(prompt: str) -> str:
        rig.ask(prompt)
        if "type k" not in prompt:
            return ""
        asked.append(prompt)
        return "k" if len(asked) % 3 == 0 else ""  # keep the third try at each ear

    rig.phone_tones = shaky

    cancel_at_ears(parse_args(["--no-check"]), rig, {}, ask=ask)

    assert len(asked) == 6


def test_a_phone_that_adjusts_its_gain_never_gets_to_cancel(capsys) -> None:
    rig, asked = FakeRig(), []
    hear = rig.phone_tones

    def levelled():
        phasors, time, seconds = hear()
        usual = np.abs(rig.gain * NOISE[rig.phone_at])
        return phasors * (np.abs(phasors) / usual) ** -0.7, time, seconds

    def ask(prompt: str) -> str:
        rig.ask(prompt)
        asked.append(prompt)
        return "k"  # keeping is not offered for this

    rig.phone_tones = levelled

    with pytest.raises(SystemExit, match="level"):
        cancel_at_ears(parse_args(["--probe-amplitude", "0.02"]), rig, {}, ask=ask)

    assert not any("start cancelling" in prompt for prompt in asked)


def test_a_noise_that_does_not_hold_its_level_is_pointed_out(capsys) -> None:
    rig, report = FakeRig(), {}
    hear = rig.mac_tones

    def beating(seconds: float):
        phasors, time = hear(seconds)
        return phasors * (1.0 + 0.3 * np.sin(0.2 * time)), time  # as with a second source

    rig.mac_tones = beating

    cancel_at_ears(parse_args(["--no-check"]), rig, report, ask=lambda prompt: rig.ask(prompt) or "k")

    assert "rose and fell" in capsys.readouterr().out


def test_one_steady_source_is_not_pointed_out(capsys) -> None:
    rig, report = FakeRig(), {}

    cancel_at_ears(parse_args(["--no-check"]), rig, report, ask=rig.ask)

    assert "rose and fell" not in capsys.readouterr().out
    assert max(report["level_spread"]) < 0.01


def test_more_tones_than_the_phone_reports_are_refused_up_front() -> None:
    with pytest.raises(SystemExit):
        parse_args(["--max-tones", "9"])


def test_the_mac_microphone_reads_a_tone_on_the_stream_clock() -> None:
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    time = np.arange(SAMPLE_RATE) / SAMPLE_RATE
    wave = (0.1 * np.cos(2 * np.pi * 200.0 * time + 0.7)).astype(np.float32)[:, None]
    for start in range(0, SAMPLE_RATE, 4800):
        mac(wave[start : start + 4800], np.zeros((4800, 2), dtype=np.float32), 4800, None, None)

    phasor, middle = mac.tone(200.0, 0.5)

    assert phasor == pytest.approx(0.1 * cmath.exp(0.7j), abs=1e-4)
    assert middle == pytest.approx(0.75)


def test_tones_too_close_to_tell_apart_in_a_short_window_get_no_late_reading() -> None:
    given = []

    class Follower:
        lost, checking, drift = "", False, 0.0

        def update(self, at, heard, late):
            given.append(late is not None)

        def pause(self):
            pass

        def commands(self, at):
            return np.zeros(2, dtype=complex)

    rig = FakeRig()
    rig.frequencies = [200.0, 210.0, 400.0]
    rig.mac_tones = lambda seconds: (np.ones(3, dtype=complex), rig.now)
    rig.play = lambda commands, drifts=None: None

    follow(rig, [Follower(), Follower(), Follower()], 0.6)

    assert given == [False, False, True]


@pytest.mark.parametrize("seed", [0, 1])
def test_speakers_that_distort_are_turned_down_until_the_ears_are_no_louder(seed: int, capsys, monkeypatch) -> None:
    monkeypatch.setattr(rehearsal, "HARMONIC", 0.1)
    rig, report = rehearsal.SimulatedRig(("speakers distort",), seed=seed), {}

    cancel_at_ears(parse_args([]), rig, report, ask=rig.ask)

    assert report["spill"][0] > 1.0 and report["spill"][-1] <= 0.2  # at full level, then turned down
    assert "the speakers distort at full level" in capsys.readouterr().out
    assert min(ear["reduction_db"] for ear in report["ears"]) > 0.0


def test_the_cap_left_after_turning_down_plays_what_was_measured() -> None:
    rig, played = rehearsal.SimulatedRig(seed=0), []
    rig.find_tones(1.0, 2)
    followers = [SimpleNamespace(aim=np.array([aim, 0]), limit=0.06, drift=0.0, pause=lambda: None,
                                 commands=lambda at: np.zeros(2, dtype=complex)) for aim in (10.0, 2.5)]
    rig.mac_tones = lambda seconds: (np.full(2, 0.004 + 0j), rig.now)
    heard = rig.mac_tones

    def spilling(seconds: float):  # the loud tone's anti-tone spills onto the other above 0.02
        phasors, at = heard(seconds)
        return phasors + np.array([0, 0.004 * (abs(rig.commands[0, 0]) > 0.025)]), at

    rig.mac_tones, play = spilling, rig.play
    rig.play = lambda commands, drifts=None: played.append(np.abs(commands[:, 0])) or play(commands, drifts)

    back_off_if_distorting(rig, followers)

    assert followers[0].limit == pytest.approx(0.021)
    assert followers[1].limit == pytest.approx(0.021)  # its 0.01 is below the cap: measured, and played, as it is
    assert max(command[1] for command in played[-5:]) == pytest.approx(0.01)


def test_speakers_that_distort_badly_never_get_to_cancel() -> None:
    rig = rehearsal.SimulatedRig(("speakers distort",), seed=0)

    with pytest.raises(SystemExit, match="Nothing was cancelled"):
        cancel_at_ears(parse_args([]), rig, {}, ask=rig.ask)
