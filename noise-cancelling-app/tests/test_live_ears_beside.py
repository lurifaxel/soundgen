import numpy as np

from noise_cancelling.live_ears_beside import STRENGTH, weaker
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.ear_positions import MeasuredPosition


def test_weaker_asks_that_much_less_of_the_speakers() -> None:
    spot = EarResponse(0.8 + 0.3j, np.array([0.02 + 0.01j, -0.01 + 0.015j]), 0.0, np.ones(1))
    position = MeasuredPosition(np.zeros(3), [[spot, spot]])

    full = aim([position.tones[0][0]], 0.001, 0.06, 0.03)
    less = aim([weaker(position, STRENGTH).tones[0][0]], 0.001, 0.06, 0.03)

    np.testing.assert_allclose(less, STRENGTH * full)
