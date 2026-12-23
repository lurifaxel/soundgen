import cmath

import numpy as np
import pytest

from noise_cancelling.ear_session import cancel_at_ears, parse_args
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet

NOISE = {"mac": 0.02 - 0.01j, "left": 0.03 + 0.005j, "right": -0.01 + 0.025j}
SPEAKERS = {"mac": np.array([1.0 + 0.4j, -0.3 + 0.5j]), "left": np.array([0.6 - 0.1j, 0.2 + 0.2j]),
            "right": np.array([0.1 + 0.3j, 0.5 + 0.1j])}


class FakeRig:
    """A room with one noise: the phone is wherever the last prompt put it."""

    def __init__(self, noise_drift: float = 0.1, phone_clock: float = 0.04) -> None:
        self.now, self.noise_drift, self.phone_clock = 0.0, noise_drift, phone_clock
        self.commands, self.drift = np.zeros(2, dtype=complex), 0.0
        self.phone_at, self.gain = "right", 1.0

    def ask(self, prompt: str) -> None:
        self.phone_at = "left" if "LEFT" in prompt else "right"
        self.now += 5.0

    def find_tone(self, listen_sec: float) -> float:
        return 200.0

    def play(self, commands, drift: float = 0.0) -> None:
        self.commands, self.drift = np.array(commands), drift

    def at(self, place: str, time: float) -> complex:
        played = self.commands * cmath.exp(1j * self.drift * time)
        return complex(self.gain * NOISE[place] * cmath.exp(1j * self.noise_drift * time) + SPEAKERS[place] @ played)

    def mac_tone(self, seconds: float):
        return self.at("mac", self.now), self.now

    def phone_tone(self):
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


def test_a_noise_that_grows_never_pushes_the_speakers_past_their_limit() -> None:
    rig, played = FakeRig(), []
    play = rig.play

    def noted(commands, drift: float = 0.0) -> None:
        played.append(np.abs(commands).max())
        if len(played) == 14:  # once cancelling has started, the noise becomes ten times as loud
            rig.gain = 10.0
        play(commands, drift)

    rig.play = noted

    cancel_at_ears(parse_args(["--max-anti-amplitude", "0.05"]), rig, {}, ask=rig.ask)

    assert max(played) == pytest.approx(0.05)


def test_the_mac_microphone_reads_a_tone_on_the_stream_clock() -> None:
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    time = np.arange(SAMPLE_RATE) / SAMPLE_RATE
    wave = (0.1 * np.cos(2 * np.pi * 200.0 * time + 0.7)).astype(np.float32)[:, None]
    for start in range(0, SAMPLE_RATE, 4800):
        mac(wave[start : start + 4800], np.zeros((4800, 2), dtype=np.float32), 4800, None, None)

    phasor, middle = mac.tone(200.0, 0.5)

    assert phasor == pytest.approx(0.1 * cmath.exp(0.7j), abs=1e-4)
    assert middle == pytest.approx(0.75)
