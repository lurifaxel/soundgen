import numpy as np
from audio_variation_baker.variation_engine.transforms import apply_variations

def test_apply_variations_basic():
    sr = 44100
    duration = 0.2
    t = np.linspace(0, duration, int(sr * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    # Apply variation
    varied = apply_variations(data, sr, amount=0.5, seed=42)

    assert isinstance(varied, np.ndarray)
    assert varied.dtype == np.float32
    # Output might be slightly different length due to time stretching,
    # but should be roughly similar
    assert len(varied) > 0
    assert abs(len(varied) - len(data)) < (len(data) * 0.1) # within 10%

def test_apply_variations_reproducibility():
    sr = 44100
    data = np.random.uniform(-1, 1, 4410).astype(np.float32)

    varied1 = apply_variations(data, sr, amount=0.5, seed=42)
    varied2 = apply_variations(data, sr, amount=0.5, seed=42)
    varied3 = apply_variations(data, sr, amount=0.5, seed=43)

    np.testing.assert_array_almost_equal(varied1, varied2)
    with np.testing.assert_raises(AssertionError):
        np.testing.assert_array_almost_equal(varied1, varied3)
