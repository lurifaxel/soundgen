"""Following a listener who moves: the camera's errors, and what they cost at the ears."""

from __future__ import annotations

import numpy as np

from noise_cancelling.simulate_ears import Scene
from noise_cancelling.simulate_following import follow
from noise_cancelling.simulate_tracking import NOMINAL_HEAD, errors_at


def test_the_camera_tells_movement_better_than_place():
    start = (np.eye(3), np.asarray(NOMINAL_HEAD))
    moved = (np.eye(3), np.asarray(NOMINAL_HEAD) + (0.1, 0.0, 0.0))
    errors = np.array([errors_at([start, moved], "nothing", False, np.random.default_rng(i)) for i in range(20)])

    place = np.median(np.linalg.norm(errors[:, 1], axis=2))
    movement = np.median(np.linalg.norm(errors[:, 1] - errors[:, 0], axis=2))

    assert movement < place / 2


def test_following_the_movement_beats_staying_put():
    (row,) = follow(Scene(), [300.0], [0.1], cases=8)

    assert row["camera's movement"] > row["not following"] + 3.0
    assert row["exactly"] >= row["camera's movement"]
