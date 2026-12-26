"""A test video for the rehearsal's camera: a drawn face, with the phone at an ear or put down.

One short video per scene is written with the real face and marker. `watch` runs in the camera's own
process (`see/apart.py`) and plays the scene named in `scene.txt` at the video's pace, in place of the
MacBook camera. Everything after that is the app's own code.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from noise_cancelling.see import apart

FRAME_RATE = 15
MIDDLE = np.array((0.0, -0.55, 0.34))  # the ears' midpoint in the Mac frame
SCENES = ("down", "left", "right")
LID_DEG = 110.0


def make_videos(folder: Path) -> None:
    """Draw each scene and write it as a video."""
    import cv2
    from test_phone_marker import page_marker

    from noise_cancelling.see import render
    from noise_cancelling.see.camera import Camera, Mount
    from noise_cancelling.see.detect import MODEL_PATH, fetch_model
    from noise_cancelling.see.phone_marker import MARKER_M, MIC_BELOW_M

    camera, mount = Camera.from_field_of_view(1280, 720, 65.0), Mount(LID_DEG)
    face, ears = render.draw(render.load_mesh(fetch_model(MODEL_PATH)), np.eye(3), MIDDLE, camera, mount)
    marker = page_marker()
    facing = np.diag([1.0, -1.0, -1.0])  # the screen towards the camera
    square = np.array([(-1, 1, 0), (1, 1, 0), (1, -1, 0), (-1, -1, 0)]) * MARKER_M * 8 / 6 / 2
    side = marker.shape[0]
    corners = np.float32([(0, 0), (side, 0), (side, side), (0, side)])
    for scene in SCENES:
        frame = face.copy()
        if scene != "down":
            ear = ears[0 if scene == "left" else 1]
            microphone = ear + (0.055 * np.sign(ear[0]), 0.0, -0.02)  # just outside the ear
            place = mount.to_camera(microphone[None])[0] - facing @ (0.0, -MIC_BELOW_M, 0.0)
            onto = cv2.getPerspectiveTransform(corners, camera.pixels(square @ facing.T + place).astype(np.float32))
            size = (camera.width, camera.height)
            shown = cv2.warpPerspective(cv2.cvtColor(marker, cv2.COLOR_GRAY2RGB), onto, size)
            covers = cv2.warpPerspective(np.full_like(marker, 255), onto, size) > 127
            frame[covers] = shown[covers]
        video = cv2.VideoWriter(str(folder / f"{scene}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), FRAME_RATE,
                                (camera.width, camera.height))
        for _ in range(FRAME_RATE):
            video.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
        video.release()
    (folder / "scene.txt").write_text("down")


class _Videos:
    """What `cv2.VideoCapture` is to the app, playing the scene that is on."""

    def __init__(self, folder: Path, open_video) -> None:
        self.folder = folder
        self.videos = {scene: open_video(str(folder / f"{scene}.mp4")) for scene in SCENES}
        self.scene, self.due = "down", time.monotonic()

    def isOpened(self) -> bool:  # noqa: N802
        return all(video.isOpened() for video in self.videos.values())

    def get(self, what: int) -> float:
        return self.videos["down"].get(what)

    def read(self):
        import cv2

        self.due = max(self.due + 1.0 / FRAME_RATE, time.monotonic())
        time.sleep(max(0.0, self.due - time.monotonic()))
        self.scene = (self.folder / "scene.txt").read_text() or self.scene  # empty while being written
        video = self.videos[self.scene]
        ok, frame = video.read()
        if not ok:  # from the start again
            video.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = video.read()
        return ok, frame

    def release(self) -> None:
        for video in self.videos.values():
            video.release()


def watch(videos: Path, folder: Path, lid_deg: float, every_sec: float):
    """In the camera's process: the app's own head watching, on the test video."""
    import cv2

    open_video = cv2.VideoCapture
    cv2.VideoCapture = lambda _index: _Videos(videos, open_video)
    return apart._head_watch(folder, lid_deg, every_sec)
