import numpy as np
from audiomentations import Compose, PitchShift, TimeStretch, AddGaussianNoise, Shift
from pedalboard import Pedalboard, Reverb, Compressor, HighpassFilter, LowpassFilter

def apply_audiomentations(samples, sample_rate, seed=None):
    augmenter = Compose([
        PitchShift(min_semitones=-0.5, max_semitones=0.5, p=1.0),
        TimeStretch(min_rate=0.95, max_rate=1.05, p=1.0),
        AddGaussianNoise(min_amplitude=0.001, max_amplitude=0.005, p=0.5),
        Shift(min_shift=-0.05, max_shift=0.05, p=0.5),
    ])
    if seed is not None:
        import random
        random.seed(seed)
        np.random.seed(seed)

    return augmenter(samples=samples, sample_rate=sample_rate)

def apply_pedalboard_effects(samples, sample_rate):
    board = Pedalboard([
        Compressor(threshold_db=-20, ratio=4),
        LowpassFilter(cutoff_frequency_hz=10000),
        HighpassFilter(cutoff_frequency_hz=50),
    ])
    return board(samples, sample_rate)

def apply_variations(samples, sample_rate, amount=0.35, seed=42):
    # Combine both for maximum flexibility

    # Audiomentations first
    varied = apply_audiomentations(samples, sample_rate, seed=seed)

    # Then some pedalboard polishing
    final = apply_pedalboard_effects(varied, sample_rate)

    return final
