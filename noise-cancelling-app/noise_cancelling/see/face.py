"""A face in centimetres: the points the camera can follow, and where the ears are from them.

Axes of the face: x to the person's left, y up, z out of the face. The points are the rigid ones
(not lips or chin, which move when talking) of MediaPipe's canonical face model, named by their
index in its face mesh. That model is Copyright 2020 The MediaPipe Authors, Apache License 2.0.

The ears are not part of that model, and a camera often cannot see them. EARS is where the ear
canals of a typical adult are, worked out from published head measurements (mean of US Air Force
men, 1965, as reprinted in NIOSH 76-146, https://stacks.cdc.gov/view/cdc/209220):
- Depth: the tragion (top of the flap in front of the ear canal) is 10.0 cm behind the nasal root,
  7.5 cm behind the outer eye corner and 12.3 cm behind the nose tip. Against this model's points
  that is z = -4.7, -4.3 and -4.8 cm. The canal is taken to be a further 0.6 cm back, which is an
  assumption, not a measurement.
- Height: the tragion is 1.4 cm below the eye corner (y = 1.3 cm). The canal is a little lower.
- Width: 14.2 cm between the tragions, as before.
One screen recording of one person, judged by eye, agrees to within about 0.5 cm. It has not been
measured against more people.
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

EARS = np.array([(7.2, 0.5, -5.2), (-7.2, 0.5, -5.2)]) / 100.0  # left ear, then right ear; metres

_RIGHT_EYE = (INDICES.index(33), INDICES.index(133))
_LEFT_EYE = (INDICES.index(362), INDICES.index(263))


def eye_midpoints(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The middle of the right and of the left eye, from points in the order of INDICES."""
    return points[list(_RIGHT_EYE)].mean(axis=0), points[list(_LEFT_EYE)].mean(axis=0)


def eye_distance(points: np.ndarray) -> float:
    right, left = eye_midpoints(points)
    return float(np.linalg.norm(left - right))
