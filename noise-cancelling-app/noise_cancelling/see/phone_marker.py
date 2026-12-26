"""Where the phone is, from the marker its page shows. Start at `find_phone`.

The phone page (`phone/web/index.html`) shows a square ArUco marker at the bottom of the screen. Its real
size is known, so one camera picture gives its distance and tilt, and the microphone sits a fixed way below
it. The screen has to face the camera. The size on screen and the microphone's place differ between phones:
both are guesses until measured, and set here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.see.pose import Viewer

MARKER_ID = 7  # of `DICT_4X4_50`
MARKER_M = 0.028  # the black square's side as the phone shows it: 165 CSS pixels
MIC_BELOW_M = 0.045  # from the marker's middle down to the microphone at the phone's bottom edge


@dataclass(frozen=True)
class PhoneSeen:
    microphone: np.ndarray  # in the Mac frame, metres
    corners: np.ndarray  # of the marker in the picture, pixels
    microphone_px: np.ndarray


def find_phone(grey: np.ndarray, viewer: Viewer, marker_m: float = MARKER_M,
               mic_below_m: float = MIC_BELOW_M) -> PhoneSeen | None:
    """The phone in a camera picture (not mirrored), or None."""
    import cv2

    detector = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    found, ids, _ = detector.detectMarkers(grey)
    if ids is None or MARKER_ID not in ids:
        return None
    corners = found[list(ids.ravel()).index(MARKER_ID)].reshape(4, 2).astype(float)
    half = marker_m / 2.0  # x right and y up on the screen, z out of it
    square = np.array([(-half, half, 0), (half, half, 0), (half, -half, 0), (-half, -half, 0)])
    camera = viewer.camera
    matrix = np.array([[camera.focal_px, 0, camera.width / 2], [0, camera.focal_px, camera.height / 2], [0, 0, 1.0]])
    ok, turn, place = cv2.solvePnP(square, corners, matrix, None, flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not ok:
        return None
    microphone = cv2.Rodrigues(turn)[0] @ (0.0, -mic_below_m, 0.0) + place.ravel()
    return PhoneSeen(viewer.mount.to_mac(microphone[None])[0], corners, camera.pixels(microphone[None])[0])
