"""The speakers come to sound different at the MacBook microphone while cancelling: never louder for long."""

import numpy as np
import pytest
from test_ear_session import FakeRig

from noise_cancelling.ear_session import cancel_at_ears, parse_args
from noise_cancelling.simulate_calibration import Trial, compare
from noise_cancelling.solve.ear_aim import Reference
from noise_cancelling.solve.ear_follow import EarFollower

STEP_SEC = 0.6
CHANGE_AT = 60  # readings
AIM = np.array([-0.8 + 0.3j, 0.4 + 0.2j])  # silences the one ear below, for a noise of 1
AT_EAR = -AIM.conj() / np.linalg.norm(AIM) ** 2


def turned(hz: float, samples: float = 8.0) -> complex:
    return np.exp(-2j * np.pi * hz * samples / 48_000)


CHANGES = {
    "3 dB louder": 10 ** (3 / 20), "6 dB louder": 2.0, "12 dB louder": 4.0, "3 dB quieter": 10 ** (-3 / 20),
    "8 samples at 100 Hz": turned(100), "8 samples at 300 Hz": turned(300), "8 samples at 500 Hz": turned(500),
    "a quarter turn": 1j, "opposite": -1.0,
}


def follow(ratio: float, change=lambda reading: 1.0, noise=lambda reading: 1.0, readings: int = 200, seed: int = 1,
           ) -> tuple[np.ndarray, EarFollower]:
    """What is left at the ear at each reading, as a share of the noise of 1 there at the start.

    `ratio` is how much louder than the noise the anti-tone is at the microphone.
    `change` is what the speaker paths are multiplied by, everywhere, at each reading.
    """
    rng = np.random.default_rng(seed)
    paths = rng.normal(size=2) + 1j * rng.normal(size=2)
    paths *= ratio / abs(AIM @ paths)
    follower = EarFollower(Reference(paths, 0.0), AIM, limit=4.0)
    left = []
    for reading in range(readings):
        time = reading * STEP_SEC
        played = follower.commands(time) * change(reading)
        left.append(abs(noise(reading) + AT_EAR @ played))
        hiss = 0.014 * complex(*rng.normal(size=2))
        follower.update(time, noise(reading) + played @ paths + hiss)
    return np.array(left), follower


def after(factor):
    return lambda reading: factor if reading >= CHANGE_AT else 1.0


def average_db(left: np.ndarray) -> float:
    return float(10.0 * np.log10(np.mean(left**2)))


def longest_louder(left: np.ndarray) -> int:
    """The most readings in a row with the ear more than 1 dB louder than with nothing playing."""
    runs = "".join("x" if value > 10 ** (1 / 20) else " " for value in left).split()
    return max(map(len, runs), default=0)


@pytest.mark.parametrize("ratio", [1.0, 3.0, 5.0, 15.0])
@pytest.mark.parametrize("name", CHANGES)
def test_changed_speakers_do_not_make_the_ears_louder_for_more_than_a_moment(name: str, ratio: float) -> None:
    for seed in range(5):
        left, _ = follow(ratio, after(CHANGES[name]), seed=seed)

        assert longest_louder(left) <= 3
        assert average_db(left[CHANGE_AT:]) < 0.5


@pytest.mark.parametrize("ratio", [1.0, 5.0, 15.0])
@pytest.mark.parametrize("share", [0.02, 0.05])
def test_small_changes_of_each_speaker_are_learned(ratio: float, share: float) -> None:
    for seed in range(5):
        rng = np.random.default_rng(seed)
        factors = 1.0 + share * np.exp(2j * np.pi * rng.uniform(size=2))

        left, follower = follow(ratio, after(factors), seed=seed)

        assert not follower.lost
        assert average_db(left[-60:]) < -12.0


@pytest.mark.parametrize("ratio", [1.0, 5.0, 15.0])
def test_a_large_change_silences_it_for_good_and_says_to_calibrate_again(ratio: float) -> None:
    _, follower = follow(ratio, after(-1.0))

    assert "Calibrate again" in follower.lost
    follower.update(1000.0, 1.0 + 0j)
    assert not follower.commands(1000.0).any()


@pytest.mark.parametrize("ratio", [1.0, 5.0, 15.0])
def test_a_slowly_changing_path_ends_in_silence_too(ratio: float) -> None:
    def creep(reading: int) -> complex:  # half a turn in ten minutes
        return np.exp(1j * np.pi * max(0, reading - CHANGE_AT) / 1000)

    left, follower = follow(ratio, creep, readings=1060)

    assert follower.lost
    assert longest_louder(left) <= 5


@pytest.mark.parametrize("ratio", [1.0, 5.0, 15.0])
def test_a_noise_that_changes_by_itself_is_still_followed(ratio: float) -> None:
    changes = {
        "twice as loud": lambda reading: 2.0 if reading >= CHANGE_AT else 1.0,
        "half as loud": lambda reading: 0.5 if reading >= CHANGE_AT else 1.0,
        "slowly louder": lambda reading: 1.0 + np.clip((reading - CHANGE_AT) / 60, 0, 1),
        "a pause": lambda reading: 0.0 if CHANGE_AT <= reading < CHANGE_AT + 50 else 1.0,
        "another pitch": lambda reading: np.exp(2j * np.pi * 0.2 * STEP_SEC * max(0, reading - CHANGE_AT)),
    }
    for name, noise in changes.items():
        left, follower = follow(ratio, noise=noise)

        assert not follower.lost, name
        assert average_db(left[-50:]) < average_db(np.array([abs(noise(199))])) - 12.0, name


def test_sound_that_arrives_late_is_not_taken_for_the_noise() -> None:
    """Half of what is heard comes from the commands before the last: a slow audio device."""
    paths = np.array([4.0 + 2.0j, -1.0 + 1.0j])
    follower = EarFollower(Reference(paths, 0.0), AIM, limit=4.0)
    before, left = np.zeros(2), []
    for reading in range(200):
        played = follower.commands(reading * STEP_SEC)
        left.append(abs(1.0 + AT_EAR @ played))
        follower.update(reading * STEP_SEC, 1.0 + (played + before) @ paths / 2.0)
        before = played

    assert longest_louder(np.array(left)) <= 3


def test_a_reading_that_is_not_a_number_silences_it_until_the_next() -> None:
    _, follower = follow(5.0, readings=20)

    follower.update(100.0, complex("nan"))

    assert not follower.commands(100.0).any()
    assert not follower.lost


@pytest.mark.parametrize("change", [{"speakers_db": 3.0}, {"speakers_db": 6.0}, {"lost_samples": 8.0}])
def test_in_simulated_rooms_a_change_never_makes_the_ears_louder(change: dict) -> None:
    result = compare(Trial(follow_sec=40.0, **change), [500.0], rooms=15)[0]

    assert result["worst_tenth_db"] > -0.5
    assert result["louder_share"] == 0.0


class ChangingRig(FakeRig):
    """Its volume goes up some time into the cancelling. Notes what plays while the user is asked something."""

    def __init__(self, louder_at: float = float("inf")) -> None:
        super().__init__()
        self.louder_at, self.playing_at_prompts = louder_at, []

    def ask(self, prompt: str) -> None:
        self.playing_at_prompts.append(np.abs(self.commands).max())
        super().ask(prompt)

    def at(self, place: str, time: float) -> np.ndarray:
        noise = super().at(place, time) - self._speakers(place, time)
        return noise + self._speakers(place, time) * (2.0 if time > self.louder_at else 1.0)

    def _speakers(self, place: str, time: float) -> np.ndarray:
        kept, self.gain = self.gain, 0.0
        alone = super().at(place, time)
        self.gain = kept
        return alone


def test_a_session_goes_silent_when_the_volume_changes(capsys) -> None:
    rig, report = ChangingRig(), {}

    def ask(prompt: str) -> None:
        rig.ask(prompt)
        if "start cancelling" in prompt:
            rig.louder_at = rig.now + 10.0

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.5"]), rig, report, ask=ask)

    assert "Calibrate again" in report["lost"]
    assert capsys.readouterr().out.count("Calibrate again") == 1
    assert not rig.commands.any()


def test_nothing_plays_while_the_user_is_asked_something() -> None:
    rig, report = ChangingRig(), {}

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.5"]), rig, report, ask=rig.ask)

    assert max(rig.playing_at_prompts) == 0.0
    assert not report["lost"]


@pytest.mark.parametrize("jump_hz", [0.9, -0.9, 1.0])
def test_a_sudden_pitch_jump_is_followed_and_not_taken_for_one_the_other_way(jump_hz: float) -> None:
    rng = np.random.default_rng(1)
    paths = np.array([1.0 + 0.5j, -0.4 + 0.8j])
    follower = EarFollower(Reference(paths, 0.0), AIM, limit=4.0)

    def noise(time: float) -> complex:
        return complex(np.exp(2j * np.pi * jump_hz * max(time - 30.0, 0.0)))

    left = []
    for reading in range(300):
        time = reading * STEP_SEC
        heard, late = (noise(t) + follower.commands(t) @ paths + 0.02 * complex(*rng.normal(size=2))
                       for t in (time, time + 0.1))
        follower.update(time, heard, (time + 0.1, late))
        later = time + STEP_SEC / 2.0
        left.append(abs(noise(later) + AT_EAR @ follower.commands(later)))

    assert not follower.lost
    assert average_db(np.array(left[-50:])) < -15.0


def test_a_microphone_that_hears_nothing_leaves_the_follower_silent() -> None:
    follower = EarFollower(Reference(np.array([1.0 + 0.5j, -0.4 + 0.8j]), 0.0), AIM, limit=4.0)

    for reading in range(5):
        time = reading * STEP_SEC
        follower.update(time, 0j, (time + 0.1, 0j))

    assert not follower.commands(time).any()
