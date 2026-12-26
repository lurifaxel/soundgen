import numpy as np

from noise_cancelling import simulate_prediction as study
from noise_cancelling.predictability import RATE


def test_steady_tones_are_foretold_a_second_ahead_and_white_noise_is_not():
    t = np.arange(6 * RATE) / RATE
    tones = np.sin(2 * np.pi * 195.3 * t) + 0.5 * np.sin(2 * np.pi * 393.1 * t + 1.0)
    hiss = np.random.default_rng(0).standard_normal(len(t))
    for name, (settings, guess) in study.PREDICTORS.items():
        assert study.quieter(tones, guess(tones, RATE, len(t) // 2, settings[0]), 0.0) > 10, name
        assert study.quieter(hiss, guess(hiss, RATE, len(t) // 2, settings[0]), 0.0) < 0.5, name
