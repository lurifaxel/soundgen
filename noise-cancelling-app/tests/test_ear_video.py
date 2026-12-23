"""The whole chain on drawn video: face found in the picture, then ears placed in 3D.

Skipped without `requirements-camera.txt`. The face model is downloaded on first use.
"""

from __future__ import annotations

import pytest

pytest.importorskip("mediapipe")

from noise_cancelling.see.check_video import check  # noqa: E402


def test_ears_are_found_in_drawn_video():
    uncalibrated, calibrated = check(seconds=8.0)

    assert calibrated["face_found"] == calibrated["frames"]
    assert calibrated["median_cm"] < 3.5
    assert calibrated["median_cm"] < uncalibrated["median_cm"]
    assert uncalibrated["movement_median_cm"] < uncalibrated["median_cm"] / 2
