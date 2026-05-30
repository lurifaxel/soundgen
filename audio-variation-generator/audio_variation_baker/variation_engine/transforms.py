import numpy as np
import random
from pedalboard import Pedalboard, PitchShift, LowpassFilter, HighpassFilter, PeakFilter
from audiomentations import Compose, AddGaussianNoise, TimeStretch as AudioTimeStretch, PitchShift as AudioPitchShift

def apply_variations(data: np.ndarray, sr: int, amount: float, seed: int) -> np.ndarray:
    """Applies a series of subtle DSP transforms based on seed and amount."""
    random.seed(seed)
    np.random.seed(seed)

    # Scale parameters by 'amount' (0.0 to 1.0)
    pitch_limit = 1.0 + (amount * 2.0) # up to 3 semitones if amount=1.0

    # Use Pedalboard for high-quality pitch
    board = Pedalboard([
        PitchShift(semitones=random.uniform(-pitch_limit, pitch_limit)),
    ])

    # Audiomentations for noise and time stretch
    augment = Compose([
        AddGaussianNoise(min_amplitude=0.001 * amount, max_amplitude=0.01 * amount, p=0.5),
        AudioTimeStretch(min_rate=1.0 - (0.05 * amount), max_rate=1.0 + (0.05 * amount), p=0.5)
    ])

    # Apply Pedalboard
    processed = board(data, sr)

    # Apply Audiomentations
    processed = augment(samples=processed, sample_rate=sr)

    # Subtle EQ variation
    eq_board = Pedalboard([
        PeakFilter(cutoff_frequency_hz=random.uniform(200, 5000), gain_db=random.uniform(-3*amount, 3*amount), q=random.uniform(0.5, 2.0))
    ])
    processed = eq_board(processed, sr)

    return processed.astype(np.float32)
