"""The MacBook camera: how it turns places into pixels, and where it sits.

Two frames of reference:

- camera: x right in the image, y down, z away from the camera.
- Mac: the origin is midway between the two speakers; x to the listener's right, y towards the
  screen, z up. These are the axes of `room.head.Head`.

The image must not be mirrored. Preview windows often are; the frames a program reads are not.
The field of view and the sizes below are assumptions, not measurements of any MacBook.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

HINGE_BEHIND_SPEAKERS_M = 0.08
CAMERA_ABOVE_HINGE_M = 0.215  # along the screen


@dataclass(frozen=True)
class Camera:
    width: int = 1280
    height: int = 720
    focal_px: float = 1000.0  # 1280 pixels wide over 65 degrees

    @classmethod
    def from_field_of_view(cls, width: int, height: int, horizontal_deg: float) -> Camera:
        return cls(width, height, width / 2.0 / math.tan(math.radians(horizontal_deg) / 2.0))

    def pixels(self, places: np.ndarray) -> np.ndarray:
        """Where places given in the camera frame appear in the image."""
        return places[:, :2] / places[:, 2:] * self.focal_px + (self.width / 2.0, self.height / 2.0)


@dataclass(frozen=True)
class Mount:
    """Where the camera is, given how far the lid is open (90 is upright)."""

    lid_deg: float = 110.0

    def position(self) -> np.ndarray:
        lid = math.radians(self.lid_deg)
        behind = HINGE_BEHIND_SPEAKERS_M - CAMERA_ABOVE_HINGE_M * math.cos(lid)
        return np.array([0.0, behind, CAMERA_ABOVE_HINGE_M * math.sin(lid)])

    def axes(self) -> np.ndarray:
        """The camera's x, y and z directions in the Mac frame, as columns."""
        lid = math.radians(self.lid_deg)
        right = np.array([-1.0, 0.0, 0.0])  # the camera faces the listener, so left and right swap
        forward = np.array([0.0, -math.sin(lid), -math.cos(lid)])
        down = np.cross(forward, right)
        return np.column_stack([right, down, forward])

    def to_mac(self, places: np.ndarray) -> np.ndarray:
        return places @ self.axes().T + self.position()

    def to_camera(self, places: np.ndarray) -> np.ndarray:
        return (places - self.position()) @ self.axes()
