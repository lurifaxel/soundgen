import math

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.solve.phone_follow import PhoneFollower

LATE_SEC, PPM, LEAK = 0.3, 100e-6, 0.03


class PhoneByNoise(desk.Rig):
    """A phone beside the noise: it hears the noise, a little of the speakers, late and on its own clock."""

    silent_phone = False

    def phone_latest(self):
        end = self.done - int(LATE_SEC * desk.RATE)
        end -= end % 640
        if self.silent_phone or end < 3200:
            return None
        start, mid = end - 3200, (end - 1600) / desk.RATE
        heard = self.noise["mac"][start:end] + LEAK * self.anti["mac"][start:end]
        frequencies = np.array(self.frequencies)
        phasors = np.array([demodulate(heard, desk.RATE, f, start) for f in frequencies])
        return 5.0j * phasors * np.exp(2j * math.pi * frequencies * PPM * mid), mid + 1000.0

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
