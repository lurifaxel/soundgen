"""The simulated fine-tuning, on a made-up pair of ears where the right answer is known."""

import numpy as np

from noise_cancelling.simulate_finetune import tune_ear

PATHS = np.array([[[1.0 + 0.2j, 0.3 - 0.4j], [0.2 + 0.5j, 0.9 - 0.1j]]])  # tone, ear, speaker
NOISE = np.array([[0.8 - 0.3j, -0.4 + 0.6j]])  # tone, ear


def at_ears(aims):
    return NOISE[0] + PATHS[0] @ aims[0]


def test_one_visit_silences_that_ear_and_leaves_the_other_as_it_was():
    aims = -np.linalg.solve(PATHS[0], NOISE[0])[None, :] + np.array([[0.1 - 0.05j, 0.03j]])

    tuned = tune_ear(aims, NOISE, PATHS, 0, lambda tried: np.abs(at_ears(tried)[:1]), np.array([10.0]))

    assert abs(at_ears(tuned)[0]) < 0.1 * abs(at_ears(aims)[0])
    assert abs(at_ears(tuned)[1] - at_ears(aims)[1]) < 0.1 * abs(at_ears(aims)[0])


def test_a_level_that_does_not_answer_leaves_the_aim_alone():
    aims = np.array([[0.2 + 0.1j, -0.1j]])

    tuned = tune_ear(aims, NOISE, PATHS, 1, lambda tried: np.array([0.5]), np.array([10.0]))

    np.testing.assert_array_equal(tuned, aims)
