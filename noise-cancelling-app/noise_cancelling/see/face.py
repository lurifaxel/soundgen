"""A face in centimetres: the points the camera can follow, and where the ears are from them.

Axes of the face: x to the person's left, y up, z out of the face. The points are the rigid ones
(not lips or chin, which move when talking) of MediaPipe's canonical face model, named by their
index in its face mesh. That model is Copyright 2020 The MediaPipe Authors, Apache License 2.0.

The ears are not part of that model, and a camera often cannot see them. Their place behind the
face is an estimate from typical adult head measures. It has not been measured against people:
one screen recording of one person, judged by eye, had them about 1.5 cm in front of the ear canal
and a little high.
"""

from __future__ import annotations

import numpy as np

LANDMARKS_CM = {
    33: (-4.446, 2.664, 3.173), 133: (-1.856, 2.585, 3.758),  # right eye corners
    362: (1.856, 2.585, 3.758), 263: (4.446, 2.664, 3.173),  # left eye corners
    168: (0.0, 3.271, 5.236), 6: (0.0, 2.473, 5.789), 197: (0.0, 1.728, 6.317),  # nose bridge
    1: (0.0, -1.127, 7.476), 2: (0.0, -2.089, 6.058),  # nose tip and base
    98: (-1.406, -1.714, 5.241), 327: (1.406, -1.714, 5.241),  # nostrils
    10: (0.0, 8.262, 4.482), 151: (0.0, 6.545, 5.027),  # forehead
    234: (-7.664, 0.673, -2.436), 454: (7.664, 0.673, -2.436),  # sides of the face
    127: (-7.743, 2.365, -2.005), 356: (7.743, 2.365, -2.005),
}  # fmt: skip
INDICES = tuple(LANDMARKS_CM)
POINTS = np.array(list(LANDMARKS_CM.values())) / 100.0  # metres

EARS = np.array([(7.2, 1.0, -4.0), (-7.2, 1.0, -4.0)]) / 100.0  # left ear, then right ear; metres

_RIGHT_EYE = (INDICES.index(33), INDICES.index(133))
_LEFT_EYE = (INDICES.index(362), INDICES.index(263))


def eye_midpoints(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The middle of the right and of the left eye, from points in the order of INDICES."""
    return points[list(_RIGHT_EYE)].mean(axis=0), points[list(_LEFT_EYE)].mean(axis=0)


def eye_distance(points: np.ndarray) -> float:
    right, left = eye_midpoints(points)
    return float(np.linalg.norm(left - right))
