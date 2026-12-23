"""Find the ears from one image: turn and move the face model until it fits what the camera sees.

`find_ears` is the whole step. The answer is only as good as three things it cannot see in one
image: how big this face is, the camera's field of view, and where this person's ears are.
`calibrate.py` removes the first two.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from noise_cancelling.see import face
from noise_cancelling.see.camera import Camera, Mount

FACING_THE_CAMERA = np.diag([1.0, -1.0, -1.0])  # face axes to camera axes, looking straight in
OUTLIER_PX = 3.0  # a point further off than this counts less


@dataclass(frozen=True)
class Viewer:
    """What is known, or assumed, about the camera and the face in front of it."""

    camera: Camera = Camera()
    mount: Mount = Mount()
    face_scale: float = 1.0  # this face's size relative to the model


@dataclass(frozen=True)
class Pose:
    """How the face sits in the camera frame."""

    turn: np.ndarray  # 3x3, face axes to camera axes
    place: np.ndarray  # the model's origin, metres
    misfit_px: float  # typical distance between seen and fitted points

    def apply(self, face_points: np.ndarray) -> np.ndarray:
        return face_points @ self.turn.T + self.place


@dataclass(frozen=True)
class Ears:
    """Both ears in the Mac frame, in metres. See `camera.py` for the axes."""

    left: np.ndarray
    right: np.ndarray
    misfit_px: float

    def center(self) -> np.ndarray:
        return (self.left + self.right) / 2.0

    def turn_deg(self) -> float:
        """Positive when the nose points left, as in `room.head.Head`."""
        across = self.right - self.left
        return math.degrees(math.atan2(across[1], across[0]))


def find_ears(pixels: np.ndarray, viewer: Viewer) -> Ears:
    """`pixels` holds where the points of `face.INDICES` were seen, one row each."""
    pose = fit_pose(pixels, viewer)
    left, right = viewer.mount.to_mac(pose.apply(face.EARS * viewer.face_scale))
    return Ears(left, right, pose.misfit_px)


def fit_pose(pixels: np.ndarray, viewer: Viewer) -> Pose:
    model = face.POINTS * viewer.face_scale
    camera = viewer.camera

    def misses(guess: np.ndarray) -> np.ndarray:
        turn = Rotation.from_rotvec(guess[:3]).as_matrix()
        return (camera.pixels(model @ turn.T + guess[3:]) - pixels).ravel()

    fit = least_squares(misses, _first_guess(pixels, model, camera), loss="soft_l1", f_scale=OUTLIER_PX,
                        x_scale=(1.0, 1.0, 1.0, 0.1, 0.1, 0.5))
    turn = Rotation.from_rotvec(fit.x[:3]).as_matrix()
    misfit = float(np.median(np.linalg.norm(fit.fun.reshape(-1, 2), axis=1)))
    return Pose(turn, fit.x[3:], misfit)


def _first_guess(pixels: np.ndarray, model: np.ndarray, camera: Camera) -> np.ndarray:
    """Facing the camera, as far off as the eyes' distance in the image says."""
    depth = camera.focal_px * face.eye_distance(model) / max(face.eye_distance(pixels), 1.0)
    offset = (pixels.mean(axis=0) - (camera.width / 2.0, camera.height / 2.0)) * depth / camera.focal_px
    return np.concatenate([Rotation.from_matrix(FACING_THE_CAMERA).as_rotvec(), offset, [depth]])
