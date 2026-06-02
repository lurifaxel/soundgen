import numpy as np
from audio_variation_baker.variation_engine.analysis import analyze_sample, get_loudness, get_duration

def test_analyze_sample():
    sr = 44100
    duration = 0.5
    t = np.linspace(0, duration, int(sr * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    analysis = analyze_sample(data, sr)

    assert "loudness" in analysis
    assert "duration" in analysis
    assert "spectral_centroid_mean" in analysis

    assert analysis["duration"] == pytest.approx(0.5, abs=0.01)
    # RMS of 0.5 amplitude sine wave is ~0.3535
    assert analysis["loudness"] == pytest.approx(0.3535, rel=0.1)

import pytest
