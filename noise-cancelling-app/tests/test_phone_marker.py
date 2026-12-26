"""The phone is found by the marker its page shows, and its microphone placed where it really is."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pytest

from noise_cancelling.see.phone_marker import MARKER_M, MIC_BELOW_M, find_phone
from noise_cancelling.see.pose import Viewer

cv2 = pytest.importorskip("cv2")
PAGE = Path(__file__).resolve().parents[1] / "noise_cancelling/phone/web/index.html"


def page_marker(cell: int = 40) -> np.ndarray:
    """The page's drawing as pixels: a white square with black cells."""
    svg = re.search(r'<svg id="marker".*?</svg>', PAGE.read_text(), re.S)[0]
    picture = np.full((8 * cell, 8 * cell), 255, np.uint8)
    for x, y in re.findall(r'<rect x="(\d)" y="(\d)"', svg):
        picture[int(y) * cell:(int(y) + 1) * cell, int(x) * cell:(int(x) + 1) * cell] = 0
    return picture


@pytest.mark.parametrize(("place", "tilt"), [((0.05, 0.02, 0.45), 0.0), ((-0.12, -0.05, 0.6), 0.5)])
def test_the_microphone_of_the_phone_is_found_from_the_pages_marker(place, tilt) -> None:
    viewer, marker = Viewer(), page_marker()
    # The black square is 6 of the 8 cells: on the screen, x right and y up, the camera looking at it.
    size = MARKER_M * 8 / 6
    shown = np.array([(-1, 1, 0), (1, 1, 0), (1, -1, 0), (-1, -1, 0)]) * size / 2
    facing = np.diag([1.0, -1.0, -1.0]) @ cv2.Rodrigues(np.array([0.0, tilt, 0.1]))[0]
    pixels = viewer.camera.pixels(shown @ facing.T + place).astype(np.float32)
    side = marker.shape[0]
    onto = cv2.getPerspectiveTransform(np.float32([(0, 0), (side, 0), (side, side), (0, side)]), pixels)
    frame = cv2.warpPerspective(marker, onto, (viewer.camera.width, viewer.camera.height), borderValue=128)

    seen = find_phone(frame, viewer)

    truth = viewer.mount.to_mac((facing @ (0.0, -MIC_BELOW_M, 0.0) + place)[None])[0]
    assert seen is not None and np.linalg.norm(seen.microphone - truth) < 0.015, seen
    assert find_phone(np.full_like(frame, 128), viewer) is None
