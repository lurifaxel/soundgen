"""The camera watch of the guided run, fed with a drawn face in place of the Mac's camera.

Skipped without `requirements-camera.txt`. The face model is downloaded on first use.
"""

from __future__ import annotations

import time

import numpy as np
import pytest

pytest.importorskip("mediapipe")
cv2 = pytest.importorskip("cv2")

from noise_cancelling.first_run.camera import HeadWatch  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog, read_events  # noqa: E402
from noise_cancelling.see import render  # noqa: E402
from noise_cancelling.see.camera import Camera, Mount  # noqa: E402
from noise_cancelling.see.debug_view import DebugView  # noqa: E402
from noise_cancelling.see.detect import MODEL_PATH, fetch_model  # noqa: E402

SEAT = np.array((0.0, -0.55, 0.34))  # ears' midpoint in the Mac frame


class DrawnCamera:
    """What `cv2.VideoCapture` is to `HeadWatch`, showing whichever picture is set."""

    def __init__(self, pictures: dict[str, np.ndarray]) -> None:
        self.pictures, self.showing = pictures, "seat"

    def isOpened(self) -> bool:  # noqa: N802
        return True

    def get(self, what: int) -> float:
        height, width = self.pictures["seat"].shape[:2]
        return width if what == cv2.CAP_PROP_FRAME_WIDTH else height

    def read(self):
        time.sleep(1 / 30)
        return True, self.pictures[self.showing].copy()

    def release(self) -> None:
        pass


def wait_for(condition, seconds: float = 20.0):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        value = condition()
        if value is not None:
            return value
        time.sleep(0.05)
    raise AssertionError("the camera watch did not get there")


def test_the_watch_reports_which_way_the_head_moved(tmp_path, monkeypatch):
    mesh = render.load_mesh(fetch_model(MODEL_PATH))
    pictures = {name: cv2.cvtColor(render.draw(mesh, np.eye(3), SEAT + shift, Camera(), Mount())[0],
                                   cv2.COLOR_RGB2BGR)
                for name, shift in (("seat", (0.0, 0.0, 0.0)), ("right", (0.08, 0.0, 0.0)))}
    camera = DrawnCamera(pictures)
    monkeypatch.setattr(cv2, "VideoCapture", lambda index: camera)
    log = SessionLog.new(tmp_path)
    watch = HeadWatch(log, video=log.folder / "video.mp4")
    try:
        wait_for(watch.offset)
        camera.showing = "right"
        moved = wait_for(lambda: offset if (offset := watch.offset()) is not None and offset[0] > 0.06 else None)
        watch.restart()
        again = wait_for(watch.offset)
    finally:
        watch.close()
        log.close()

    assert moved == pytest.approx((0.08, 0.0, 0.0), abs=0.03)
    assert np.linalg.norm(again) < 0.01  # measured from the new place
    assert (log.folder / "video.mp4").stat().st_size > 0
    assert any(event["kind"] == "face" and "ears" in event for event in read_events(log.folder))


def test_a_measured_distance_sizes_the_face(tmp_path, monkeypatch):
    mesh = render.load_mesh(fetch_model(MODEL_PATH))
    picture = cv2.cvtColor(render.draw(mesh, np.eye(3), SEAT, Camera(), Mount())[0], cv2.COLOR_RGB2BGR)
    monkeypatch.setattr(cv2, "VideoCapture", lambda index: DrawnCamera({"seat": picture}))
    log = SessionLog.new(tmp_path)
    watch = HeadWatch(log)
    try:
        wait_for(watch.offset)
        watch.use_distance(0.75)  # farther than the drawn face is, so it must be a larger one
        watch.restart()
        offset = wait_for(watch.offset)
    finally:
        watch.close()
        log.close()

    sized = next(event for event in read_events(log.folder) if event["kind"] == "face_sized")
    assert sized["face_scale"] > 1.05
    assert np.linalg.norm(offset) < 0.01  # measured with the new size from the start


def test_the_watch_feeds_the_debug_view(tmp_path, monkeypatch):
    mesh = render.load_mesh(fetch_model(MODEL_PATH))
    picture = cv2.cvtColor(render.draw(mesh, np.eye(3), SEAT, Camera(), Mount())[0], cv2.COLOR_RGB2BGR)
    monkeypatch.setattr(cv2, "VideoCapture", lambda index: DrawnCamera({"seat": picture}))
    log = SessionLog.new(tmp_path)
    view = DebugView(open_page=False)
    watch = HeadWatch(log, view=view)
    try:
        wait_for(watch.offset)
        shown = wait_for(lambda: view.next_picture(b"") or None)
    finally:
        watch.close()
        view.close()
        log.close()

    assert shown.startswith(b"\xff\xd8")  # a JPEG
