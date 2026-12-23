"""Learn the listener's face size, or the camera's field of view, from one image.

A camera cannot tell a small near face from a large far one. Two numbers that a person can
measure settle it:

- the distance between the pupils (an optician's "PD", or a ruler and a mirror)
- the distance from the camera to the bridge of the nose, when the image was taken

With the distance, the face size is solved. With both, the field of view is solved as well.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from noise_cancelling.see import face
from noise_cancelling.see.pose import Viewer, fit_pose

ROUNDS = 4  # each round brings the fitted distance much closer to the measured one


def calibrate(pixels: np.ndarray, viewer: Viewer, pupil_distance_m: float | None = None,
              distance_m: float | None = None) -> Viewer:
    """A viewer adjusted to this person, from whichever of the two numbers are given."""
    if pupil_distance_m is not None:
        viewer = replace(viewer, face_scale=pupil_distance_m / face.eye_distance(face.POINTS))
    if distance_m is None:
        return viewer
    for _ in range(ROUNDS):
        wanted = distance_m / distance_to_eyes(pixels, viewer)
        if pupil_distance_m is None:
            viewer = replace(viewer, face_scale=viewer.face_scale * wanted)
        else:
            viewer = replace(viewer, camera=replace(viewer.camera, focal_px=viewer.camera.focal_px * wanted))
    return viewer


def distance_to_eyes(pixels: np.ndarray, viewer: Viewer) -> float:
    pose = fit_pose(pixels, viewer)
    right, left = face.eye_midpoints(pose.apply(face.POINTS * viewer.face_scale))
    return float(np.linalg.norm((right + left) / 2.0))
