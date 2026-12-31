"""A tone played off its measured pitch is heard at the same timing as one on it, despite the sound's delay."""

from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling import ear_rig
from noise_cancelling.ear_rig import Rig
from noise_cancelling.first_run.recording import RecordingRig
from noise_cancelling.play.mac_audio import DELAY_SEC, SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet

BLOCK, DELAY = 480, 0.19


class Desk:
    """The Mac's one stream, its microphone hearing the left speaker `DELAY` later."""

    def __init__(self) -> None:
        self.mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
        self.played = np.zeros(20 * SAMPLE_RATE)

    def run(self, seconds: float) -> None:
        for _ in range(int(seconds * SAMPLE_RATE / BLOCK)):
            start = self.mac.heard_samples
            then = start - int(DELAY * SAMPLE_RATE)
            heard = self.played[then : then + BLOCK] if then >= 0 else np.zeros(BLOCK)
            at = start / SAMPLE_RATE + 1.0
            out = np.zeros((BLOCK, 2), dtype=np.float32)
            stamps = SimpleNamespace(inputBufferAdcTime=at, outputBufferDacTime=at + DELAY)
            self.mac(heard[:, None].copy(), out, BLOCK, stamps, None)
            self.played[start : start + BLOCK] = out[:, 0]


def heard_at(drift: float) -> complex:
    desk = Desk()
    desk.run(0.5)
    rig = Rig(desk.mac, phone=None)
    rig.frequencies = [120.0]
    rig.play(np.array([[0.02, 0.0]], dtype=complex), np.array([drift]))
    desk.run(2.0)
    phasor, mid = rig.mac_tones(0.4)
    return complex(phasor[0] * np.exp(-1j * drift * mid))


def test_the_apps_recorded_rig_passes_the_delay_on() -> None:
    desk = Desk()
    desk.run(0.5)
    assert RecordingRig(Rig(desk.mac, phone=None), log=None).loop_delay_sec() == pytest.approx(DELAY)


def test_a_tone_off_its_pitch_is_heard_at_the_same_timing() -> None:
    on_pitch = heard_at(0.0)
    for drift in (1.0, -2.0):  # rad/s: 0.16 and 0.32 Hz off
        assert abs(np.angle(heard_at(drift) / on_pitch)) < 0.05, drift


def test_in_ear_mode_a_wait_after_a_new_command_is_longer_by_what_the_sound_is_late(monkeypatch) -> None:
    waited = []
    monkeypatch.setattr(ear_rig.time, "sleep", waited.append)
    mac = SimpleNamespace(loop_delay_sec=lambda: DELAY_SEC + 0.75, player=SimpleNamespace(play=lambda *a: None))
    rig = Rig(mac, None)
    rig._changed = True
    rig.sleep(0.3)
    rig.waits_until_heard = True
    rig._changed = True
    rig.sleep(0.3)
    rig.sleep(0.3)

    assert waited == pytest.approx([0.3, 1.05, 0.3])
