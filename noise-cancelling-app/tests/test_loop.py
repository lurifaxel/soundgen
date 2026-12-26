"""A looped recording must not jump where it repeats."""

import numpy as np
from scipy.io import wavfile

from noise_cancelling.play import loop


def _hum(seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * loop.RATE)) / loop.RATE
    # Pitches that do not fit a whole number of cycles into any round length.
    return 0.3 * np.sin(2 * np.pi * 99.87 * t) + 0.1 * np.sin(2 * np.pi * 199.74 * t)


def test_the_join_is_as_smooth_as_the_rest() -> None:
    made = loop.make_loop(_hum(14), 12)
    twice = np.concatenate([made, made])
    bend = np.abs(np.diff(twice, 2))
    assert bend[made.size - 100:made.size + 100].max() < 1.5 * bend[loop.RATE:2 * loop.RATE].max()
    assert 9 * loop.RATE < made.size <= 12 * loop.RATE


def test_a_short_recording_is_turned_down(tmp_path, capsys) -> None:
    path = tmp_path / "short.wav"
    wavfile.write(path, loop.RATE, _hum(2).astype(np.float32))
    assert loop.main([str(path)]) == 1
    assert "too short" in capsys.readouterr().out
