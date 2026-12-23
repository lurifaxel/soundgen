"""Measure the whole chain, image to ears, on drawn video with known positions.

    python -m noise_cancelling.see.check_video

A made-up face sways, leans and turns in front of a made-up camera. The face is found in every
frame as it would be in a real video. The face has exactly the model's shape, so this shows what
finding the face in a picture adds to the error, and nothing about how people differ.
"""

from __future__ import annotations

import argparse
import json
import math

import numpy as np
from scipy.spatial.transform import Rotation

from noise_cancelling.see import face, render
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.detect import MODEL_PATH, FaceFinder, fetch_model
from noise_cancelling.see.pose import FACING_THE_CAMERA, Viewer
from noise_cancelling.see.track import Sighting, since_start, track

FRAME_RATE = 15
MIDDLE = np.array((0.0, -0.55, 0.34))  # ears' midpoint in the Mac frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, default=20.0)
    print(json.dumps(check(parser.parse_args().seconds), indent=2))


def check(seconds: float) -> list[dict[str, object]]:
    """Errors in cm without calibration, and with the distance measured while facing the screen."""
    camera, mount = Camera(), Mount()
    frames, truth = _find_in_drawn_video(seconds, camera, mount)
    facing = _distance_to_eyes_m(MIDDLE, mount)
    results = []
    for name, distance in (("nothing", None), ("distance once", facing)):
        sightings = list(track(frames, Viewer(camera, mount), distance_m=distance))
        results.append({"calibration": name, **_summary(sightings, truth)})
    return results


def movement(time_sec: float) -> tuple[np.ndarray, np.ndarray]:
    """How the head is turned and where it is. It starts still, facing the screen."""
    going = max(time_sec - 2.0, 0.0)

    def sway(amount: float, period_sec: float) -> float:
        return amount * math.sin(2.0 * math.pi * going / period_sec)

    turn = Rotation.from_euler("zx", [sway(30.0, 7.0), sway(10.0, 5.0)], degrees=True).as_matrix()
    return turn, MIDDLE + (sway(0.12, 9.0), sway(0.10, 11.0), sway(0.04, 6.0))


def _find_in_drawn_video(seconds: float, camera: Camera, mount: Mount):
    mesh = render.load_mesh(fetch_model(MODEL_PATH))
    finder = FaceFinder()
    frames, truth = [], []
    for i in range(int(seconds * FRAME_RATE)):
        image, ears = render.draw(mesh, *movement(i / FRAME_RATE), camera, mount)
        frames.append((i / FRAME_RATE, finder.find(image, i * 1000 // FRAME_RATE)))
        truth.append(ears)
    finder.close()
    return frames, np.array(truth)


def _distance_to_eyes_m(ears_middle: np.ndarray, mount: Mount) -> float:
    """What a tape measure would say for a head facing the screen."""
    right, left = face.eye_midpoints(face.POINTS)
    from_ears = (right + left) / 2.0 - face.EARS.mean(axis=0)
    eyes = ears_middle + (Mount(90.0).axes() @ FACING_THE_CAMERA @ from_ears)
    return float(np.linalg.norm(eyes - mount.position()))


def _summary(sightings: list[Sighting], truth: np.ndarray) -> dict[str, object]:
    measured = [s for s in sightings if not s.calibrating]
    seen = [i for i, s in enumerate(sightings) if s.ears is not None]
    off = 100.0 * np.abs(np.array([(sightings[i].ears.left, sightings[i].ears.right) for i in seen]) - truth[seen])
    distance = np.linalg.norm(off, axis=2)
    moved = {i: m for i, (_, m) in enumerate(since_start(sightings)) if m is not None}
    moved_off = None  # a short run ends before the start has been found
    if moved:
        moved_truth = truth[list(moved)] - truth[0]  # it starts still
        moved_off = np.linalg.norm(100.0 * (np.array(list(moved.values())) - moved_truth), axis=2)
    across, depth, up = (round(float(np.median(off[..., axis])), 1) for axis in range(3))
    return {
        "frames": len(measured),  # those after calibration
        "face_found": len(seen),
        "median_cm": round(float(np.median(distance)), 1),
        "nine_in_ten_cm": round(float(np.percentile(distance, 90)), 1),
        "median_across_cm": across,
        "median_depth_cm": depth,
        "median_up_cm": up,
        "movement_median_cm": None if moved_off is None else round(float(np.median(moved_off)), 1),
        "movement_nine_in_ten_cm": None if moved_off is None else round(float(np.percentile(moved_off, 90)), 1),
    }


if __name__ == "__main__":
    main()
