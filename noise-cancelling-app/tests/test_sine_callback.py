import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from run_phone_quiet_spot_search import SineCallback, SourceVarianceConfig, ToneState

SAMPLE_RATE = 44100


def _render(callback: SineCallback, block_sizes: list[int]) -> np.ndarray:
    blocks = []
    for frames in block_sizes:
        outdata = np.zeros((frames, 2), dtype=np.float32)
        callback(outdata, frames, None, None)
        blocks.append(outdata[:, 0].copy())
    return np.concatenate(blocks)


def test_tone_is_continuous_across_audio_blocks() -> None:
    callback = SineCallback(ToneState(140.0, 0.5, 30.0), SAMPLE_RATE)

    rendered = _render(callback, [512, 512, 137, 1024])

    t = np.arange(rendered.size) / SAMPLE_RATE
    expected = 0.5 * np.sin(2.0 * math.pi * 140.0 * t + math.radians(30.0))
    np.testing.assert_allclose(rendered, expected, atol=1e-5)


@pytest.mark.parametrize("mode", ["freq_drift", "both"])
def test_drifting_tone_does_not_depend_on_block_size(mode: str) -> None:
    variance = SourceVarianceConfig(mode=mode, frequency_drift_hz=2.0, frequency_drift_rate_hz=0.5)

    def make() -> SineCallback:
        return SineCallback(ToneState(140.0, 0.5, 0.0), SAMPLE_RATE, source_variance=variance)

    np.testing.assert_allclose(_render(make(), [512] * 20), _render(make(), [10240]), atol=1e-5)
