"""Using camera movement when the ears were only measured where the phone was held."""

from __future__ import annotations

from noise_cancelling.simulate_ears import Scene
from noise_cancelling.simulate_reaim import reaim


def test_measuring_more_head_positions_is_what_lets_the_camera_help():
    (row,) = reaim(Scene(), [300.0], [0.08], cases=12)

    assert row["nearest of 5"] > row["keep"] + 3.0
    assert row["exact"] >= row["nearest of 5"]
