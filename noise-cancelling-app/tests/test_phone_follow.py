import math

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.first_run.listen import Faded
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve import phone_follow
from noise_cancelling.solve.phone_follow import PhoneFollower

LATE_SEC, LEAK = 0.3, 0.03


class PhoneByNoise(desk.Rig):
    """A phone beside the noise: it hears the noise, a little of the speakers, late and on its own clock."""

    silent_phone = False
    ppm = -20e-6  # near the clock the follower starts from

    def phone_latest(self):
        end = self.done - int(LATE_SEC * desk.RATE)
        end -= end % 640
        if self.silent_phone or end < 3200:
            return None
        start, mid = end - 3200, (end - 1600) / desk.RATE
        heard = self.noise["mac"][start:end] + LEAK * self.anti["mac"][start:end]
        frequencies = np.array(self.frequencies)
        phasors = np.array([demodulate(heard, desk.RATE, f, start) for f in frequencies])
        return 5.0j * phasors * np.exp(2j * math.pi * frequencies * self.ppm * mid), mid + 1000.0

    def phone_tones(self):
        return (*self.phone_latest(), 0.4)


def followed(seconds: float = 30.0) -> tuple:
    args = ear_session.parse_args([])
    times = np.arange(int(80 * desk.RATE)) / desk.RATE
    noise = 0.02 * np.cos(2 * math.pi * 120.03 * times) + 0.01 * np.cos(2 * math.pi * 240.05 * times + 1.0)
    rig = PhoneByNoise(noise)
    rig.find_tones(3.0, 2)
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    followers = ear_session.start_following(args, rig, references, rig.ears(0.0), PhoneFollower)
    return rig, followers, seconds


def quieter(rig, since: int) -> float:
    noise = rig.noise["left"][since : rig.done]
    return 10.0 * math.log10(np.mean(noise**2) / np.mean((noise + rig.anti["left"][since : rig.done]) ** 2))


def test_cancels_from_a_late_phone_with_its_own_clock():
    rig, followers, seconds = followed()
    ear_session.follow(rig, followers, seconds)
    assert quieter(rig, rig.done - 5 * desk.RATE) > 10.0


def test_nothing_plays_once_the_phone_stops_reporting():
    rig, followers, _ = followed()

    def later(followers):
        rig.silent_phone = rig.done > began + 12 * desk.RATE

    began = rig.done
    ear_session.follow(rig, followers, 20.0, later)
    assert not np.abs(rig.playing[0]).any()


def test_space_only_mutes_and_a_silence_sets_a_wrong_clock_right(capsys):
    rig, followers, _ = followed()
    rig.ppm, began, sounding = 40e-6, rig.done, []

    def keys(followers):
        since = (rig.done - began) / desk.RATE
        for at, off in ((35.0, True), (40.0, False)):
            if since > at and PhoneFollower.switched_off != off:
                assert PhoneFollower.takes_key(TOGGLE, print)
        if 37.0 < since < 39.0:
            sounding.append(float(np.abs(rig.playing[0]).max()))

    ear_session.follow(rig, followers, 80.0, keys)
    said = capsys.readouterr().out
    assert said.count(phone_follow.SETTING_UP) == 1 and said.count(phone_follow.QUIET) == 1
    assert sounding and max(sounding) == 0.0
    assert quieter(rig, rig.done - 5 * desk.RATE) > 10.0


class SleepingPhone:
    """A phone that reports only from the tenth look on."""

    looks = 0

    def listen_for(self, frequencies):
        pass

    def tone_bank(self):
        self.looks += 1
        return {"window_start_sample": self.looks if self.looks > 20 else 0}


def test_a_sleeping_phone_is_said_at_once():
    said, now = [], [0.0]
    phone_follow.wait_until_answering(SleepingPhone(), said.append, lambda sec: now.__setitem__(0, now[0] + sec),
                                      lambda: now[0])
    assert said == [phone_follow.ASLEEP, phone_follow.AWAKE]


class PlayedRig:
    """Keeps what was played, some minutes into the sound."""

    def __init__(self):
        self.played = []

    def played_sec(self):
        return 266.0

    def play(self, commands, drifts=None):
        self.played.append((commands, drifts))

    def sleep(self, seconds):
        pass


def test_a_fade_across_a_change_of_drift_does_not_jump_in_phase():
    rig = PlayedRig()
    faded = Faded(rig)
    faded.play(np.array([[0.01, 0.01], [0.0, 0.0]], dtype=complex), np.array([0.0, 0.0]))
    faded.play(np.array([[0.01, 0.01], [0.01, 0.01]]) * np.exp(-1j * 0.17 * 266.0), np.array([0.17, 0.0]))
    heard = [c[0, 0] * np.exp(1j * d[0] * 266.0) for c, d in rig.played[-4:]]
    assert max(abs(np.angle(z / 0.01)) for z in heard) < 1e-6
