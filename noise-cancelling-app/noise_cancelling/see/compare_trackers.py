"""How well do three ways of following a head find where the ears have gone? On drawn video. Start at `main`.

    python -m noise_cancelling.see.compare_trackers draw frames
    ./face_points frames > vision.jsonl          # on a Mac: `mac/tools/face_points.swift`
    python -m noise_cancelling.see.compare_trackers score frames vision.jsonl

- `face box`: what the app does (`mac/Sources/Quiet/Chair.swift`), Apple's box around the face and no more.
- `Vision points`: Apple's face points, fitted in 3D. Where each point sits on a face is learned from the
  `learn` frames, whose poses are known.
- `MediaPipe`: what the scripts do (`see/track.py`), with the distance measured once.

The error is how far off each ear's movement since the start is. In `moves` the head goes about facing the screen,
in `turns` it also turns and nods. The face is `see/render.py`'s: its shape is MediaPipe's own, smooth and evenly
lit, so every figure is kinder than a real face would give.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from noise_cancelling.see import face, render
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.detect import MODEL_PATH, FaceFinder, fetch_model
from noise_cancelling.see.pose import FACING_THE_CAMERA, Viewer, find_ears
from noise_cancelling.see.track import MAX_MISFIT_PX, track

RATE, START = 15, 15  # frames a second, and frames at the start that say where the head began
MIDDLE = np.array((0.0, -0.55, 0.34))  # ears' midpoint in the Mac frame
CAMERA, MOUNT = Camera(), Mount()
RUNS = {"learn": 240, "moves": 300, "turns": 300}  # frames
KEPT_PX = 6.0  # a Vision point that sits worse than this on the fixed face is left out
BOX_WIDE_M, BOX_HIGH_M, FOCAL_IN_WIDTHS = 0.15, 0.2, 0.87  # as in `Chair.swift`


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("draw", "score"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("vision", type=Path, nargs="?")
    args = parser.parse_args()
    if args.step == "draw":
        draw(args.folder)
    else:
        seen = {one["name"]: one for one in map(json.loads, args.vision.read_text().splitlines())}
        print(json.dumps(score(args.folder, seen)))


def poses(run: str) -> list[tuple[np.ndarray, np.ndarray]]:
    """How the head is turned and where it is, frame by frame. `moves` and `turns` start still, facing the screen."""
    if run == "learn":
        rng = np.random.default_rng(1)
        return [(_turn(rng.uniform(-35, 35), rng.uniform(-15, 15)),
                 MIDDLE + rng.uniform(-1, 1, 3) * (0.12, 0.10, 0.04)) for _ in range(RUNS[run])]
    made = []
    for i in range(RUNS[run]):
        going = max(i / RATE - 2.0, 0.0)

        def sway(amount: float, period_sec: float) -> float:
            return amount * math.sin(2.0 * math.pi * going / period_sec)

        turn = _turn(sway(30, 7), sway(10, 5)) if run == "turns" else np.eye(3)
        made.append((turn, MIDDLE + (sway(0.12, 9), sway(0.10, 11), sway(0.04, 6))))
    return made


def _turn(yaw_deg: float, pitch_deg: float) -> np.ndarray:
    return Rotation.from_euler("zx", [yaw_deg, pitch_deg], degrees=True).as_matrix()


def draw(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    mesh = render.load_mesh(fetch_model(MODEL_PATH))
    for run in RUNS:
        for i, pose in enumerate(poses(run)):
            image, _ = render.draw(mesh, *pose, CAMERA, MOUNT)
            cv2.imwrite(str(folder / f"{run}-{i:04d}.png"), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))


def ears_of(pose: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Where the left and right ear truly are, in the Mac frame."""
    turn, middle = pose
    into_mac = turn @ Mount(90.0).axes() @ FACING_THE_CAMERA
    return (face.EARS - face.EARS.mean(axis=0)) @ into_mac.T + middle


def score(folder: Path, seen: dict[str, dict]) -> dict:
    points = _learn_points(seen)
    result = {"vision_points_kept": len(points[0])}
    line = _straight_line(seen)
    for run in ("moves", "turns"):
        truth = np.array([ears_of(pose) for pose in poses(run)])
        names = [f"{run}-{i:04d}.png" for i in range(RUNS[run])]
        box = _by_box([seen[n] for n in names])
        ways = {"face box": box,
                "face box, corrected": _since_start(np.concatenate([box, np.ones((len(box), 2, 1))], axis=2) @ line),
                "Vision points": _by_points([seen[n] for n in names], points),
                "MediaPipe": _by_mediapipe([folder / n for n in names])}
        # The head is slow beside the camera: the middle of the last third of a second drops a frame gone wild.
        ways |= {f"{name}, steadied": _steadied(ways[name]) for name in ("face box", "Vision points")}
        if any("mesh" in seen[n] for n in names):
            ways["app's model, head"] = _by_head([seen[n] for n in names])
            ways["app's model, ears"] = _by_mesh([seen[n] for n in names])
        result[run] = {name: _errors(moved, truth) for name, moved in ways.items()}
    return result


def _errors(moved: np.ndarray, truth: np.ndarray) -> dict:
    """`moved`: frames by ears by 3, the movement since the start as one way saw it; NaN where it saw no face."""
    off = 100.0 * np.linalg.norm(moved - (truth - truth[0]), axis=2)[START:]
    found = off[np.isfinite(off[:, 0])]
    if not len(found):
        return {"found": 0.0}
    return {"found": round(len(found) / len(off), 3), "median_cm": round(float(np.median(found)), 2),
            "nine_in_ten_cm": round(float(np.percentile(found, 90)), 2),
            "rms_cm": round(float(np.sqrt(np.mean(found**2))), 2)}


def _since_start(places: np.ndarray) -> np.ndarray:
    return places - np.nanmedian(places[:START], axis=0)


def _steadied(moved: np.ndarray, frames: int = 5) -> np.ndarray:
    out = np.full_like(moved, np.nan)
    for i in range(len(moved)):
        last = moved[max(0, i - frames + 1) : i + 1]
        last = last[np.isfinite(last[:, 0, 0])]
        if len(last) and np.isfinite(moved[i, 0, 0]):
            out[i] = np.median(last, axis=0)
    return out


def _by_box(frames: list[dict]) -> np.ndarray:
    """`Chair.swift`'s arithmetic, turned into the Mac frame: the camera's right is the listener's left."""
    boxes = np.array([one.get("box", [np.nan] * 4) for one in frames], dtype=float)
    then = np.nanmedian(boxes[:START], axis=0)
    wide, high = boxes[:, 2], boxes[:, 3]
    side = (boxes[:, 0] + wide / 2 - then[0] - then[2] / 2) / then[2] * BOX_WIDE_M
    up = (boxes[:, 1] + high / 2 - then[1] - then[3] / 2) / then[3] * BOX_HIGH_M
    farther = FOCAL_IN_WIDTHS * BOX_WIDE_M / then[2] * (then[2] / wide - 1)
    moved = np.stack([-side, -farther, up], axis=1)
    return np.repeat(moved[:, None, :], 2, axis=1)  # a box cannot tell the ears apart


def _straight_line(seen: dict[str, dict]) -> np.ndarray:
    """The best straight-line correction of what the box says, learned where the truth is known. It shows how much of
    the box's error is a fixed wrong scale or tilt, which the app's use of it would not mind."""
    box = _by_box([seen[f"learn-{i:04d}.png"] for i in range(RUNS["learn"])])[:, 0]
    truth = np.array([ears_of(pose).mean(axis=0) for pose in poses("learn")])
    known = np.isfinite(box[:, 0])
    return np.linalg.lstsq(np.column_stack([box[known], np.ones(known.sum())]), truth[known], rcond=None)[0]


def _learn_points(seen: dict[str, dict]) -> tuple[np.ndarray, np.ndarray]:
    """Which Vision points stay put on a face, and where on it they sit (metres, face axes)."""
    rows, sides = [], []
    for i, (turn, middle) in enumerate(poses("learn")):
        one = seen[f"learn-{i:04d}.png"]
        if "points" not in one:
            continue
        into_mac = turn @ Mount(90.0).axes() @ FACING_THE_CAMERA
        a = MOUNT.axes().T @ into_mac  # camera = a @ face point + b
        b = MOUNT.axes().T @ (middle - into_mac @ face.EARS.mean(axis=0) - MOUNT.position())
        off = np.array(one["points"]) - (CAMERA.width / 2, CAMERA.height / 2)
        rows.append(off[:, :, None] * a[2] - CAMERA.focal_px * a[:2])  # points by 2 by 3
        sides.append(CAMERA.focal_px * b[:2] - off * b[2])
    if len(rows) < 20:
        raise SystemExit(f"Vision saw face points in only {len(rows)} of {RUNS['learn']} frames")
    rows, sides = np.array(rows), np.array(sides)  # frames by points by 2 by 3, and by 2
    places = np.array([np.linalg.lstsq(rows[:, k].reshape(-1, 3), sides[:, k].ravel(), rcond=None)[0]
                       for k in range(rows.shape[1])])
    depth = 0.57  # about how far the face is: turns the equations' misses into pixels
    misses = np.einsum("fkij,kj->fki", rows, places) - sides
    px = np.median(np.linalg.norm(misses, axis=2), axis=0) / depth
    kept = np.flatnonzero(px < max(KEPT_PX, float(np.percentile(px, 30))))
    return kept, places[kept]


def _by_points(frames: list[dict], points: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    kept, model = points
    ears = np.full((len(frames), 2, 3), np.nan)
    straight = np.concatenate([Rotation.from_matrix(FACING_THE_CAMERA).as_rotvec(), MOUNT.to_camera(MIDDLE)])
    guess = straight
    for i, one in enumerate(frames):
        if "points" not in one:
            continue
        pixels = np.array(one["points"])[kept]
        # From the frame before, and if that does not fit, from facing the camera: as `see/pose.py` starts.
        for start in (guess, straight):
            pose, misfit = _fit(model, pixels, start)
            if misfit <= MAX_MISFIT_PX:
                guess = pose
                turn = Rotation.from_rotvec(pose[:3]).as_matrix()
                ears[i] = MOUNT.to_mac(face.EARS @ turn.T + pose[3:])
                break
    return _since_start(ears)


def _by_head(frames: list[dict]) -> np.ndarray:
    """Where `HeadPose.swift` put the middle between the ears: what the app follows."""
    heads = MOUNT.to_mac(np.array([one.get("head", [np.nan] * 3) for one in frames], dtype=float))
    return _since_start(np.repeat(heads[:, None, :], 2, axis=1))


def _by_mesh(frames: list[dict]) -> np.ndarray:
    """The app's model's points, fitted as the scripts fit MediaPipe's: how good the model is by itself."""
    ears = np.full((len(frames), 2, 3), np.nan)
    for i, one in enumerate(frames):
        if "mesh" in one:
            found = find_ears(np.array(one["mesh"]), Viewer(CAMERA, MOUNT))
            ears[i] = (found.left, found.right)
    return _since_start(ears)


def _fit(model: np.ndarray, pixels: np.ndarray, start: np.ndarray) -> tuple[np.ndarray, float]:
    def misses(pose: np.ndarray) -> np.ndarray:
        turn = Rotation.from_rotvec(pose[:3]).as_matrix()
        return (CAMERA.pixels(model @ turn.T + pose[3:]) - pixels).ravel()

    fit = least_squares(misses, start, loss="soft_l1", f_scale=3.0, x_scale=(1, 1, 1, 0.1, 0.1, 0.5))
    return fit.x, float(np.median(np.linalg.norm(fit.fun.reshape(-1, 2), axis=1)))


def _by_mediapipe(files: list[Path]) -> np.ndarray:
    finder = FaceFinder()
    frames = [(i / RATE, finder.find(cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB), i * 1000 // RATE))
              for i, path in enumerate(files)]
    finder.close()
    right, left = face.eye_midpoints(face.POINTS)
    eyes = MIDDLE + Mount(90.0).axes() @ FACING_THE_CAMERA @ ((right + left) / 2 - face.EARS.mean(axis=0))
    distance = float(np.linalg.norm(eyes - MOUNT.position()))
    ears = np.full((len(files), 2, 3), np.nan)
    for i, sighting in enumerate(track(frames, Viewer(CAMERA, MOUNT), distance_m=distance)):
        if sighting.ears is not None:
            ears[i] = (sighting.ears.left, sighting.ears.right)
    # The first frames went to learning the face's size; the head was still, so the next ones say where it began.
    after = [i for i in range(len(files)) if np.isfinite(ears[i, 0, 0])][:START]
    return ears - np.nanmedian(ears[after], axis=0)


if __name__ == "__main__":
    main()
