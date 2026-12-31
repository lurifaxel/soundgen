"""A stall of the sound system leaves the delay changed, so cancelling must not carry on after one."""

from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.ear_session import SLIPPED, follow
from noise_cancelling.first_run.recording import RecordingRig
from noise_cancelling.first_run.replay import ReplayRig
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio

BLOCK = 512


def stream(late_sec: float = 0.0, status: str = "", late_block: int = 200, paired: bool = False) -> MacAudio:
    """Three seconds of blocks. One may come late, and everything after it stays late."""
    mac = MacAudio(lambda outdata, *_: None)
    for block in range(3 * SAMPLE_RATE // BLOCK):
        at = 100.0 + block * BLOCK / SAMPLE_RATE + (late_sec if block >= late_block else 0.0)
        at -= BLOCK / SAMPLE_RATE if paired and block % 2 else 0.0  # as large blocks come on the real Mac
        stamps = SimpleNamespace(inputBufferAdcTime=at, outputBufferDacTime=at + 0.2)
        flags = SimpleNamespace(input_overflow=block == late_block and status == "overflow")
        mac(np.zeros((BLOCK, 1)), np.zeros((BLOCK, 2)), BLOCK, stamps, flags)
    return mac


@pytest.mark.parametrize(("how", "slips"), [({}, 0), ({"late_sec": 0.002}, 0), ({"late_sec": 0.07}, 1),
                                            ({"status": "overflow"}, 1),
                                            ({"status": "overflow", "late_block": 3}, 0),
                                            ({"paired": True}, 0), ({"paired": True, "late_sec": 0.035}, 1)])
def test_a_stall_is_counted(how: dict, slips: int) -> None:
    assert stream(**how).slips == slips


def test_a_stall_says_how_much_later_the_speakers_are_where_it_can() -> None:
    assert stream(late_sec=0.021).late_sec == pytest.approx(0.021) and stream(late_sec=0.021).unmeasured == 0
    assert stream(status="overflow").unmeasured == 1


def test_the_real_mac_stamping_a_large_block_early_is_no_stall() -> None:
    """The timings of the run of 28 Dec with blocks of 2048: one in every 12 or 13 stamped two blocks early."""
    early = {12, 25, 36, 49, 62, 73, 86, 99}
    mac = MacAudio(lambda outdata, *_: None)
    for block in range(300):
        at = 100.0 + (block - (2 if block % 100 in early else 0) + (1 if block >= 205 else 0)) * 2048 / SAMPLE_RATE
        mac(np.zeros((2048, 1)), np.zeros((2048, 2)), 2048,
            SimpleNamespace(inputBufferAdcTime=at, outputBufferDacTime=at + 0.2), None)
        assert mac.slips == (block >= 208)  # and a lasting shift of one block still is one


class Follower:
    lost = ""
    checking = False
    previous = None

    def stop(self, reason: str) -> None:
        self.lost = self.lost or reason

    def pause(self) -> None:
        pass

    def update(self, *_) -> None:
        assert self.lost

    def commands(self, _time: float) -> np.ndarray:
        return np.zeros(2, dtype=complex)


def test_cancelling_falls_silent_after_a_stall(capsys) -> None:
    rig = SimpleNamespace(slips=1, frequencies=[150.0], play=lambda *_: None, sleep=lambda _: None,
                          mac_tones=lambda _: (np.ones(1, dtype=complex), 1.0))
    follower = Follower()
    follower.drift = 0.0
    follow(rig, [follower], 10.0)
    assert follower.lost == SLIPPED
    assert "stalled" in capsys.readouterr().out


def test_a_replay_sees_the_stall_the_session_saw() -> None:
    events = []
    log = SimpleNamespace(event=lambda kind, **values: events.append({"kind": kind, **values}))
    live = RecordingRig(SimpleNamespace(slips=1, mac_tones=lambda _: (np.ones(1, dtype=complex), 1.0)), log)
    live.mac_tones(0.3)
    again = ReplayRig(events)
    again.mac_tones(0.3)
    assert (live.slips, again.slips) == (1, 1)
