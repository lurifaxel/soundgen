"""What the camera check keeps, written as it happens so that a run that stops still leaves it.

One folder per run, holding:

- `setup.json`: the camera settings and the code version
- `frames.jsonl`: one line per camera frame: the time, what the person was doing and the face points
- `report.json`: the steps done so far and, at the end, what was worked out from them
- `video.mp4`, only if asked for: the frames as the camera gave them, not mirrored. Its frame n is
  line n of `frames.jsonl`, so the points can be drawn on it later (`debug_view.draw`).
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.session_log import code_version

VIDEO_FPS = 30.0  # nominal: the true times are in `frames.jsonl`


class CheckRecord:
    def __init__(self, root: Path, setup: dict, *, video: bool = False) -> None:
        self.folder = root / f"{datetime.now(UTC):%Y%m%d-%H%M%S-%f}"
        self.folder.mkdir(parents=True)
        self.doing = ""  # what the person was last asked to do
        self._report: dict = {"steps": []}
        self._size = tuple(setup["frame"])
        self._write("setup.json", {**setup, "video": video, "code": code_version()})
        self._write("report.json", self._report)
        self._frames = (self.folder / "frames.jsonl").open("w")
        self._began = time.monotonic()
        self._video = None
        if video:
            import cv2

            self._video = cv2.VideoWriter(str(self.folder / "video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
                                          VIDEO_FPS, self._size)

    def frame(self, frame: np.ndarray, pixels: np.ndarray | None) -> None:
        line = {"time_sec": round(time.monotonic() - self._began, 3), "doing": self.doing,
                "points": None if pixels is None else np.round(pixels, 1).tolist()}
        self._frames.write(json.dumps(line) + "\n")
        self._frames.flush()
        if self._video is not None:
            self._video.write(frame)

    def report(self, **found: object) -> None:
        """Add to the report, and write it out."""
        self._report.update(found)
        self._write("report.json", self._report)

    def close(self) -> None:
        self._frames.close()
        if self._video is not None:
            self._video.release()

    def _write(self, name: str, what: dict) -> None:
        (self.folder / name).write_text(json.dumps(what, indent=2))
