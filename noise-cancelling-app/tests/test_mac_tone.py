"""Without a second speaker the Mac can play the noise itself."""

import numpy as np
import pytest

from noise_cancelling.ear_session import parse_args as ear_args
from noise_cancelling.first_run.run import parse_args
from noise_cancelling.play import test_noise


def test_the_tone_comes_from_the_left_speaker_and_stays_under_the_cap(monkeypatch) -> None:
    opened = []
    monkeypatch.setattr(test_noise, "open_output", lambda *args: opened.append(args))
    test_noise.mac_tone(3, 800.0)
    device, rate, player = opened[0]
    out = np.zeros((rate // 10, 2), dtype=np.float32)
    player(out, len(out), None, None)
    assert device == 3
    assert np.abs(out[:, 0]).max() == pytest.approx(test_noise.MAC_TONE_AMPLITUDE, rel=0.01)
    assert not np.any(out[:, 1])
    assert test_noise.MAC_TONE_AMPLITUDE < ear_args([]).max_anti_amplitude


def test_it_is_one_noise_or_the_other(capsys) -> None:
    with pytest.raises(SystemExit):
        parse_args(["--mac-tone", "800", "--source-wav", "hum.wav"])
    assert "not allowed" in capsys.readouterr().err
