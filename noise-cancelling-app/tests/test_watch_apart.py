"""The camera in its own process says where things are, and ends with the run."""

from __future__ import annotations

import time

import numpy as np
import pytest
from test_phone_marker import page_marker

from noise_cancelling.see.apart import WatchApart, _head_watch


class MadeUpWatch:
    phone_ever_seen = True

    def __init__(self) -> None:
        self.moved = 0.02

    def offset(self):
        return np.array([self.moved, 0.0, 0.0])

    def middle(self):
        return np.array([0.0, -0.5, 0.45])

    def phone_from_ear(self, side: int):
        return np.array([0.0, 0.0, 0.03 * (side + 1)])

    def restart(self) -> None:
        self.moved = 0.0

    def close(self) -> None:
        pass


def made_up(folder, lid_deg, every_sec) -> MadeUpWatch:
    return MadeUpWatch()


def no_camera(folder, lid_deg, every_sec):
    raise RuntimeError("cannot open camera 0")


def until(check) -> bool:
    end = time.monotonic() + 5.0
    while not check() and time.monotonic() < end:
        time.sleep(0.02)
    return check()


def test_what_the_other_process_sees_arrives(tmp_path) -> None:
    watch = WatchApart(tmp_path, make=made_up)
    try:
        assert until(lambda: watch.offset() is not None)
        assert watch.phone_ever_seen and watch.phone_to_ear(1) == pytest.approx(0.06)
        watch.restart()
        assert until(lambda: watch.offset() is not None and watch.offset()[0] == 0.0)
    finally:
        watch.close()
    assert not watch._process.is_alive()


def test_without_a_camera_it_says_so(tmp_path) -> None:
    with pytest.raises(RuntimeError, match="cannot open camera"):
        WatchApart(tmp_path, make=no_camera)


class Breaks(MadeUpWatch):
    def offset(self):
        raise AttributeError("no such thing")


def breaks(folder, lid_deg, every_sec) -> Breaks:
    return Breaks()


def test_a_camera_that_dies_is_said_in_plain_words(tmp_path, capsys) -> None:
    watch = WatchApart(tmp_path, make=breaks)
    said: list[str] = []
    assert until(lambda: said.append(capsys.readouterr().out) or "the camera stopped (AttributeError" in "".join(said))
    assert watch.offset() is None
    watch.close()


def head_watch_on_a_video(folder, lid_deg, every_sec):
    """The real camera code, its frames read from the video beside `folder` instead of a camera."""
    import cv2

    video, real = str(folder.parent / "phone.avi"), cv2.VideoCapture

    class Loop:
        """The video over and over, as a camera never ends."""

        def __init__(self, index) -> None:
            self.video = real(video)

        def __getattr__(self, name):
            return getattr(self.video, name)

        def read(self):
            time.sleep(1 / 30)
            ok, frame = self.video.read()
            if ok:
                return ok, frame
            self.video = real(video)
            return self.video.read()

    cv2.VideoCapture = Loop
    return _head_watch(folder, lid_deg, every_sec)


def test_the_real_camera_code_runs_in_the_other_process(tmp_path, monkeypatch) -> None:
    pytest.importorskip("mediapipe")
    cv2 = pytest.importorskip("cv2")
    monkeypatch.setenv("NOISE_VIEW_IN_WINDOW", "1")  # open no browser
    frame = np.full((720, 1280, 3), 128, np.uint8)
    frame[200:520, 480:800] = cv2.cvtColor(page_marker(), cv2.COLOR_GRAY2BGR)
    video = cv2.VideoWriter(str(tmp_path / "phone.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 30.0, (1280, 720))
    for _ in range(30):
        video.write(frame)
    video.release()

    watch = WatchApart(tmp_path / "camera", make=head_watch_on_a_video)
    try:
        assert until(lambda: watch.phone_ever_seen)
        assert watch.offset() is None and watch.phone_to_ear(0) is None  # no face in the picture
        time.sleep(0.5)
        assert watch._process.is_alive()
    finally:
        watch.close()
    events = (tmp_path / "camera" / "events.jsonl").read_text()
    assert '"phone_seen"' in events and '"face"' in events
