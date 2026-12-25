"""The phone on a shoulder while listening: it helps when it can be believed, and is left out when not."""

from __future__ import annotations

import cmath
import json

import numpy as np
import pytest

from noise_cancelling.first_run import rehearsal
from noise_cancelling.first_run.phone_spot import PhoneSpot
from noise_cancelling.first_run.replay import replay
from noise_cancelling.first_run.run import main
from noise_cancelling.solve.ear_aim import EarResponse


class Follower:
    state, drift = "following", 0.0

    def __init__(self) -> None:
        self.aim = np.array([1.0 + 0j, 0.5j])
        self.held = np.array([0.01 + 0j, 0.01j])
        self.previous = (0.0, 1.0 + 0j)

    def commands(self, time_sec: float) -> np.ndarray:
        return self.held


class Rig:
    frequencies = [100.0]

    def __init__(self, share=lambda t: 1.0) -> None:
        self.share, self.now = share, 0.0

    def phone_latest(self):
        self.now += 0.65
        noise = 2.0 * self.share(self.now)
        return np.array([noise + np.array([0.3, 0.2]) @ Follower().held]), self.now


def followed(rig, corrections: int) -> tuple[Follower, PhoneSpot]:
    spot = PhoneSpot(rig, [EarResponse(2.0, np.array([0.3, 0.2]))], [0.0])
    follower = Follower()
    for _ in range(corrections):
        spot([follower])
    return follower, spot


def test_the_aim_follows_the_noise_at_the_shoulder():
    follower, spot = followed(Rig(lambda t: 0.8 * cmath.exp(0.2j)), 20)
    assert follower.aim == pytest.approx(Follower().aim * 0.8)
    assert spot.report()["corrections_with_the_phone"] > 10


@pytest.mark.parametrize("share", [
    lambda t: 3.0,  # far from what was measured
    lambda t: cmath.exp(0.4j),  # turned, as when the phone has been moved
    lambda t: cmath.exp(0.02j * t),  # keeps turning, as with a clock that is off
    lambda t: 1.0 + 0.6 * (-1) ** round(t / 0.65),  # readings that disagree
])
def test_a_phone_that_cannot_be_believed_leaves_the_mac_alone(share):
    follower, _ = followed(Rig(share), 60)
    assert follower.aim == pytest.approx(Follower().aim)


def test_a_restarted_phone_microphone_ends_its_help():
    rig = Rig(lambda t: 0.8)
    follower, spot = followed(rig, 20)

    def restarted():
        raise RuntimeError("the phone microphone restarted")

    rig.phone_latest = restarted
    spot([follower])
    assert follower.aim == pytest.approx(Follower().aim) and spot.report()["off"]


def test_a_rehearsed_listening_run_uses_the_phone_and_replays(tmp_path):
    folder = main(["--rehearse", "--hold-sec", "5", "--listen", "--phone-spot",
                   "--sessions", str(tmp_path)],
                  ask=lambda prompt: "o" if "on or off?" in prompt else "", key=iter(["q"]).__next__)

    report = json.loads((folder / "report.json").read_text())
    assert report["phone_spot"]["corrections_with_the_phone"] > 0 and report["listening"]["of"] == 8
    again = replay(folder)
    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["stopped"] == ""


def test_it_is_off_unless_asked_for(tmp_path):
    with pytest.raises(SystemExit):
        main(["--rehearse", "--phone-spot", "--sessions", str(tmp_path)])


@pytest.mark.parametrize("fault, stopped", [((), False), (("--fault", "phone not moved"), True)])
def test_the_ear_holds_at_a_low_pitch(tmp_path, monkeypatch, fault, stopped):
    """Both ears hear the speakers nearly alike at 100 Hz, which alone does not mean the phone stayed."""
    monkeypatch.setattr(rehearsal, "TONES_HZ", (100.0,))

    folder = main(["--rehearse", "--hold-sec", "5", *fault, "--sessions", str(tmp_path)], ask=lambda prompt: "")

    said = json.loads((folder / "report.json").read_text()).get("stopped", "")
    assert ("same as for the other ear" in said) == stopped and ("ears" in json.loads(
        (folder / "report.json").read_text())) != stopped
