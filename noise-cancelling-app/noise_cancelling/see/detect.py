"""Find the face points in camera frames, with MediaPipe's face landmarker.

Needs `requirements-camera.txt`. The model file is fetched once from Google into `models/`; after
that, frames are handled on this machine only and are never saved.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

import numpy as np

from noise_cancelling.see import face

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "face_landmarker.task"


class FaceFinder:
    """Give it the frames of one video in order."""

    def __init__(self, model_path: Path = MODEL_PATH):
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        options = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(fetch_model(model_path))),
                                               running_mode=vision.RunningMode.VIDEO, num_faces=1)
        self._landmarker = vision.FaceLandmarker.create_from_options(options)

    def find(self, frame_rgb: np.ndarray, time_ms: int) -> np.ndarray | None:
        """Pixels of the points of `face.INDICES`, or None when no face is seen."""
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(frame_rgb))
        found = self._landmarker.detect_for_video(image, time_ms).face_landmarks
        if not found:
            return None
        height, width = frame_rgb.shape[:2]
        return np.array([(found[0][i].x * width, found[0][i].y * height) for i in face.INDICES])

    def close(self) -> None:
        self._landmarker.close()


def fetch_model(path: Path = MODEL_PATH) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Fetching the face model into {path}", file=sys.stderr)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URL, part)
        part.replace(path)
    return path
