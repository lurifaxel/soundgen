"""Follow the listener's ears through a video or the live camera.

    python -m noise_cancelling.see.track recording.mp4 --lid-deg 112 --distance-cm 68

Prints one line of JSON per frame: the ears in the Mac frame, in metres (see `camera.py`), and
how far each has moved since the start, or `"face": false`. Only these numbers leave this process;
no frame is saved. The start is where the ears were over the first frames with a face. Aim by the
movement: it is far more exact than the place, because what the camera gets wrong about a person
stays much the same and cancels.

Sit still and face the screen for the first moment: the start is found then, and with
`--distance-cm` (camera to the bridge of the nose) the face size before it. The video must not be mirrored.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import numpy as np

from noise_cancelling.see.calibrate import calibrate
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.detect import FaceFinder
from noise_cancelling.see.pose import Ears, Viewer, find_ears

START_FRAMES = 15  # their median shrugs off a blink or a badly placed point
MAX_MISFIT_PX = 8.0  # worse than this, the face points do not look like a face


@dataclass(frozen=True)
class Sighting:
    time_sec: float
    ears: Ears | None
    calibrating: bool = False  # a face was seen, but its size is still being learned


def main() -> None:
    args = parse_args()
    source = int(args.video) if args.video.isdigit() else args.video
    finder = FaceFinder()
    try:
        first, frames = _open(source)
        viewer = Viewer(Camera.from_field_of_view(first[0], first[1], args.hfov_deg), Mount(args.lid_deg))
        sightings = track(_points(frames, finder), viewer, _metres(args.pupil_mm, 1000.0),
                          _metres(args.distance_cm, 100.0))
        for sighting, moved in since_start(sightings):
            print(json.dumps(as_record(sighting, moved)), flush=True)
    finally:
        finder.close()


def track(points: Iterable[tuple[float, np.ndarray | None]], viewer: Viewer, pupil_distance_m: float | None = None,
          distance_m: float | None = None) -> Iterator[Sighting]:
    """Ears for each frame's face points, one sighting per frame as it comes.

    While the face is being calibrated, sightings have no ears.
    """
    usable: list[np.ndarray] = []
    calibrated = pupil_distance_m is None and distance_m is None
    for time_sec, pixels in points:
        if calibrated:
            yield _sight(time_sec, pixels, viewer)
            continue
        yield Sighting(time_sec, None, calibrating=pixels is not None)
        if pixels is not None:
            usable.append(pixels)
        if len(usable) == START_FRAMES:
            viewer = calibrate(np.median(usable, axis=0), viewer, pupil_distance_m, distance_m)
            calibrated = True
    if not calibrated:
        raise ValueError(f"calibration needs {START_FRAMES} frames with a face")


def since_start(sightings: Iterable[Sighting]) -> Iterator[tuple[Sighting, np.ndarray | None]]:
    """Each sighting with how far the left and right ear are from where they started (2x3, metres).

    There is no movement until the start has been found, from the first sightings with ears.
    """
    seen: list[tuple[np.ndarray, np.ndarray]] = []
    start = None
    for sighting in sightings:
        if start is None and sighting.ears is not None:
            seen.append((sighting.ears.left, sighting.ears.right))
            if len(seen) == START_FRAMES:
                start = np.median(seen, axis=0)
        yield sighting, None if start is None else _moved(sighting, start)


def _moved(sighting: Sighting, start: np.ndarray) -> np.ndarray | None:
    if sighting.ears is None:
        return None
    return np.array([sighting.ears.left, sighting.ears.right]) - start


def as_record(sighting: Sighting, moved: np.ndarray | None = None) -> dict[str, object]:
    ears = sighting.ears
    if sighting.calibrating:
        return {"time_sec": round(sighting.time_sec, 3), "face": True, "calibrating": True}
    if ears is None:
        return {"time_sec": round(sighting.time_sec, 3), "face": False}
    record = {
        "time_sec": round(sighting.time_sec, 3),
        "face": True,
        "left": np.round(ears.left, 4).tolist(),
        "right": np.round(ears.right, 4).tolist(),
        "turn_deg": round(ears.turn_deg(), 1),
        "misfit_px": round(ears.misfit_px, 2),
    }
    if moved is not None:
        record["moved_left"], record["moved_right"] = np.round(moved, 4).tolist()
    return record


def _sight(time_sec: float, pixels: np.ndarray | None, viewer: Viewer) -> Sighting:
    if pixels is None:
        return Sighting(time_sec, None)
    ears = find_ears(pixels, viewer)
    return Sighting(time_sec, ears if ears.misfit_px <= MAX_MISFIT_PX else None)


def _open(source: int | str) -> tuple[tuple[int, int], Iterator[tuple[float, np.ndarray]]]:
    """The frame size, and the RGB frames with their times in seconds."""
    import cv2

    video = cv2.VideoCapture(source)
    if not video.isOpened():
        raise SystemExit(f"cannot open {source!r}")
    size = (int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    rate = video.get(cv2.CAP_PROP_FPS) or 30.0

    def frames() -> Iterator[tuple[float, np.ndarray]]:
        count = 0
        while True:
            ok, frame = video.read()
            if not ok:
                video.release()
                return
            yield count / rate, cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            count += 1

    return size, frames()


def _points(frames: Iterable[tuple[float, np.ndarray]],
            finder: FaceFinder) -> Iterator[tuple[float, np.ndarray | None]]:
    for time_sec, frame in frames:
        yield time_sec, finder.find(frame, int(time_sec * 1000))


def _metres(value: float | None, per_metre: float) -> float | None:
    return None if value is None else value / per_metre


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("video", help="a video file, or the number of a camera (usually 0)")
    parser.add_argument("--lid-deg", type=float, default=110.0, help="how far the lid is open; 90 is upright")
    parser.add_argument("--hfov-deg", type=float, default=65.0, help="the camera's horizontal field of view")
    parser.add_argument("--distance-cm", type=float, help="camera to the bridge of the nose, measured once")
    parser.add_argument("--pupil-mm", type=float, help="distance between the pupils")
    return parser.parse_args()


if __name__ == "__main__":
    main()
