import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_phone_quiet_spot_search import SineCallback, ToneState


def _render(callback: SineCallback, block_sizes: list[int]) -> np.ndarray:
    blocks = []
    for frames in block_sizes:
        out = np.zeros((frames, 2), dtype=np.float32)
        callback(out, frames, None, None)
        blocks.append(out[:, 0].copy())
    return np.concatenate(blocks)


@pytest.mark.parametrize("sample_rate", [44_100, 48_000])
def test_tone_is_continuous_across_audio_blocks(sample_rate: int) -> None:
    signal = _render(SineCallback(ToneState(180.0, 0.5, 30.0), sample_rate), [512, 480, 1024, 512, 7] * 20)

    n = np.arange(signal.size)
    expected = 0.5 * np.sin(2.0 * math.pi * 180.0 * n / sample_rate + math.radians(30.0))
    np.testing.assert_allclose(signal, expected, atol=1e-5)


def test_frequency_change_does_not_jump() -> None:
    state = ToneState(180.0, 0.5, 0.0)
    callback = SineCallback(state, 48_000)
    before = _render(callback, [512] * 3)
    state.set(181.0, 0.5, 0.0)
    after = _render(callback, [512] * 3)

    largest_normal_step = 0.5 * 2.0 * math.pi * 181.0 / 48_000
    assert np.abs(np.diff(np.concatenate([before, after]))).max() <= largest_normal_step * 1.01
