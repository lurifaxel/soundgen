"""Simulate how far off the camera's ear positions are, for people unlike the model face.

Each case is another person (face size, face shape, ear placement), another place and turn of
the head, a camera and lid angle that differ from what is assumed, and noisy face points. No
image is involved, so this measures the geometry, not how well a face is found in a picture.
The spreads are estimates, listed below, and none has been measured on people or on a Mac.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace

import numpy as np
from scipy.spatial.transform import Rotation

from noise_cancelling.see import face
from noise_cancelling.see.calibrate import calibrate
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.pose import FACING_THE_CAMERA, Viewer, find_ears

CALIBRATIONS = ("nothing", "pupil distance", "distance once", "both")
LID_ANGLE_READ_DEG = 1.0  # how far off a lid angle read from the Mac or a phone level is taken to be
NOMINAL_HEAD = (0.0, -0.55, 0.30)  # ears' midpoint in the Mac frame, where `simulate_ears` puts it


@dataclass(frozen=True)
class Spread:
    """One standard deviation of everything the tracker does not know."""

    face_size: float = 0.05  # fraction
    face_shape_m: float = 0.003  # each point, each direction
    ears_m: tuple = (0.005, 0.007, 0.008)  # across, up, back; both ears mirror each other
    pixel_noise: float = 1.5
    focal: float = 0.05  # fraction
    lid_deg: float = 5.0
    tape_m: float = 0.01  # how well a person measures the distance for calibration


@dataclass(frozen=True)
class Person:
    size: float
    points: np.ndarray  # face points and ears, metres, at this person's size
    ears: np.ndarray


def main() -> None:
    args = parse_args()
    results = error_budget(args.cases, seed=args.seed)
    print(json.dumps(results, indent=2) if args.json else as_table(results))


def errors_at(poses: list[tuple[np.ndarray, np.ndarray]], calibration: str, lid_known: bool,
              rng: np.random.Generator) -> np.ndarray:
    """One person's ear errors at each head pose, in metres (pose, ear, xyz), from one calibration.

    A pose is the head's turn, applied in Mac axes to a head facing the screen, and where its
    ears' midpoint is.
    """
    spread = Spread(lid_deg=LID_ANGLE_READ_DEG) if lid_known else Spread()
    person, camera, mount, straight = _random_setup(spread, rng)
    viewer = _calibrated(straight, mount, calibration, person, spread, rng)
    return np.array([_error(_view(person, camera, mount, *pose, spread, rng), viewer) for pose in poses])


def error_budget(cases: int = 500, spread: Spread | None = None, seed: int = 1) -> list[dict[str, object]]:
    """Ear position errors in cm for each kind of calibration, over the same random cases."""
    spread = spread or Spread()
    results = []
    for lid_known, this in ((False, spread), (True, replace(spread, lid_deg=LID_ANGLE_READ_DEG))):
        results += _summaries(cases, this, seed, lid_known)
    return results


def _summaries(cases: int, spread: Spread, seed: int, lid_known: bool) -> list[dict[str, object]]:
    rng = np.random.default_rng(seed)  # the same people and poses with and without the lid angle
    errors = np.array([_one_case(spread, rng) for _ in range(cases)])  # case, calibration, ear, xyz
    results = []
    for i, calibration in enumerate(CALIBRATIONS):
        off = errors[:, i] * 100.0
        distance = np.linalg.norm(off, axis=2)
        across, depth, up = (round(float(np.median(np.abs(off[..., axis]))), 1) for axis in range(3))
        results.append({
            "calibration": calibration,
            "lid_angle_known": lid_known,
            "median_cm": round(float(np.median(distance)), 1),
            "nine_in_ten_cm": round(float(np.percentile(distance, 90)), 1),
            "median_across_cm": across,
            "median_depth_cm": depth,
            "median_up_cm": up,
        })
    return results


def _one_case(spread: Spread, rng: np.random.Generator) -> np.ndarray:
    person, camera, mount, straight = _random_setup(spread, rng)
    seen = _view(person, camera, mount, *_random_pose(rng), spread, rng)
    return np.array([_error(seen, _calibrated(straight, mount, mode, person, spread, rng))
                     for mode in CALIBRATIONS])


def _random_setup(spread: Spread, rng: np.random.Generator):
    """A person, the camera and lid as they really are, and the frontal view used to calibrate."""
    person = _random_person(spread, rng)
    camera = Camera(focal_px=Camera().focal_px * (1.0 + spread.focal * rng.standard_normal()))
    mount = Mount(Mount().lid_deg + spread.lid_deg * rng.standard_normal())
    straight = _view(person, camera, mount, np.eye(3), np.asarray(NOMINAL_HEAD), spread, rng)
    return person, camera, mount, straight


def _calibrated(straight, mount: Mount, mode: str, person: Person, spread: Spread, rng: np.random.Generator) -> Viewer:
    """The viewer the tracker ends up with when calibrated as `mode` says."""
    pixels, ears = straight
    pupils = face.eye_distance(person.points) if mode in ("pupil distance", "both") else None
    distance = None
    if mode in ("distance once", "both"):
        distance = _camera_distance(person, ears, mount) + spread.tape_m * rng.standard_normal()
    return replace(calibrate(pixels, Viewer(), pupils, distance), mount=Mount())


def _error(seen, viewer: Viewer) -> np.ndarray:
    """Left and right ear error in one view."""
    pixels, truth = seen
    ears = find_ears(pixels, viewer)
    return np.array([ears.left, ears.right]) - truth


def _camera_distance(person: Person, ears_in_mac: np.ndarray, mount: Mount) -> float:
    """From the camera, wherever it really is, to between the eyes of a head facing the screen."""
    right, left = face.eye_midpoints(person.points)
    from_ears = (right + left) / 2.0 - person.ears.mean(axis=0)
    eyes = ears_in_mac.mean(axis=0) + np.array([-from_ears[0], from_ears[2], from_ears[1]])
    return float(np.linalg.norm(eyes - mount.position()))


def _random_person(spread: Spread, rng: np.random.Generator) -> Person:
    size = 1.0 + spread.face_size * rng.standard_normal()
    points = face.POINTS * size + spread.face_shape_m * rng.standard_normal(face.POINTS.shape)
    moved = rng.standard_normal(3) * spread.ears_m
    ears = face.EARS * size + np.array([moved, moved * (-1.0, 1.0, 1.0)])
    return Person(size, points, ears)


def _random_pose(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """A head someone at a desk might hold: its turn, and where the ears' midpoint is."""
    yaw, pitch, roll = rng.uniform((-35, -15, -10), (35, 15, 10))
    turn = Rotation.from_euler("zxy", [yaw, pitch, roll], degrees=True).as_matrix()
    place = np.asarray(NOMINAL_HEAD) + rng.uniform((-0.2, -0.15, -0.08), (0.2, 0.12, 0.08))
    return turn, place


def _view(person: Person, camera: Camera, mount: Mount, turn: np.ndarray, place: np.ndarray, spread: Spread,
          rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """The pixels of a person's face points, and where their ears truly are in the Mac frame.

    `turn` is applied to a head facing the screen, in Mac axes.
    """
    facing = Mount(90.0).axes() @ FACING_THE_CAMERA  # face axes to Mac axes, looking at the screen
    middle = person.ears.mean(axis=0)
    into_mac = turn @ facing

    def to_mac(points: np.ndarray) -> np.ndarray:
        return (points - middle) @ into_mac.T + place

    pixels = camera.pixels(mount.to_camera(to_mac(person.points)))
    return pixels + spread.pixel_noise * rng.standard_normal(pixels.shape), to_mac(person.ears)


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Ear position error in cm, by what was calibrated (both ears, all head poses)", ""]
    lines.append(f"{'calibrated':<16}{'lid angle':<12}{'median':>8}{'9 in 10':>9}{'across':>8}{'depth':>8}{'up':>6}")
    for r in results:
        lid = "known" if r["lid_angle_known"] else "assumed"
        lines.append(f"{r['calibration']:<16}{lid:<12}{r['median_cm']:>8.1f}{r['nine_in_ten_cm']:>9.1f}"
                     f"{r['median_across_cm']:>8.1f}{r['median_depth_cm']:>8.1f}{r['median_up_cm']:>6.1f}")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", type=int, default=500, help="people and head poses to try")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    main()
