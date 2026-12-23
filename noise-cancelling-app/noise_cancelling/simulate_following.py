"""Simulate a listener who moves, with and without a camera that follows their ears.

The anti-noise is set up for where the head starts. The head then moves some centimetres and
turns a little. Two signals (left and right speaker) are aimed:

- not following: at where the head started
- camera's place: at where the camera says the ears are now
- camera's movement: at the start, moved by as much as the camera saw the ears move
- exactly: at where the ears truly are, as a perfect camera would

The last three differ in how well the camera knows the ears. Its errors come from
`simulate_tracking`. Following the movement alone cancels the errors that stay the same, such as
a wrong idea of where this person's ears are. As in `simulate_ears`, the noise and the speakers
are taken to be known exactly wherever the aim is. Nothing in the app can do that yet, so read
the differences as the most a camera could give.
"""

from __future__ import annotations

import argparse
import json
import math

import numpy as np
from scipy.spatial.transform import Rotation

from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, hear, moved, noise_position, random_room, reduction_db
from noise_cancelling.simulate_tracking import errors_at

AIMS = ("not following", "camera's place", "camera's movement", "exactly")
TURN_DEG = 20.0  # the most the head turns after moving
CALIBRATION = ("distance once", True)  # the distance to the eyes measured once, lid angle known


def main() -> None:
    args = parse_args()
    calibration = ("nothing", False) if args.uncalibrated else CALIBRATION
    moves = [cm / 100.0 for cm in args.moved_cm]
    results = follow(Scene(), args.frequencies, moves, args.cases, args.seed, calibration)
    print(json.dumps(results, indent=2) if args.json else as_table(results))


def follow(scene: Scene, frequencies: list[float], moves_m: list[float], cases: int = 100, seed: int = 1,
           calibration: tuple[str, bool] = CALIBRATION) -> list[dict[str, object]]:
    """Median reduction over both ears for each frequency, distance moved and way of aiming."""
    results = []
    for move_m in moves_m:
        movements = [_movement(scene, move_m, calibration, np.random.default_rng((seed, i))) for i in range(cases)]
        for frequency_hz in frequencies:
            rng = np.random.default_rng(seed)  # the same rooms and noises for every row
            rows = [_reductions(scene, movement, frequency_hz, rng) for movement in movements]
            results.append({"moved_cm": round(move_m * 100.0), "frequency_hz": frequency_hz}
                           | {aim: round(float(np.median(values)), 1)
                              for aim, values in zip(AIMS, np.transpose(rows), strict=True)})
    return results


def _movement(scene: Scene, move_m: float, calibration: tuple[str, bool], rng: np.random.Generator) -> list[Head]:
    """Where the head ends up, then where each way of aiming takes it to be, in the order of AIMS."""
    now = moved(scene.head, move_m, rng)
    turn_deg = float(rng.uniform(-TURN_DEG, TURN_DEG)) if move_m else 0.0
    now = Head(now.center, turn_deg)
    speakers = np.mean(scene.speakers, axis=0)
    poses = [(Rotation.from_euler("z", head.turn_deg, degrees=True).as_matrix(), np.asarray(head.center) - speakers)
             for head in (scene.head, now)]
    at_start, at_now = errors_at(poses, *calibration, rng)
    return [now, scene.head, _seen_as(now, at_now), _seen_as(now, at_now - at_start), now]


def _reductions(scene: Scene, movement: list[Head], frequency_hz: float, rng: np.random.Generator) -> list[float]:
    room = random_room(scene, rng)
    noise = noise_position(room, rng)
    tone_hz = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    now, *aims = movement
    true = hear(room, noise, now, tone_hz)
    limit = loudest_command(tone_hz, room.headroom_db)
    gained = []
    for aim in aims:
        believed = true if aim == now else hear(room, noise, aim, tone_hz)
        commands = best_commands(believed.ear_paths, believed.noise_at_ears, limit)
        gained.append(reduction_db(true.noise_at_ears, true.ear_paths @ commands))
    return gained


def _seen_as(head: Head, error: np.ndarray) -> Head:
    """The head a camera reports when each ear is off by `error` (left then right, xyz)."""
    left, right = head.ears() + error
    across = right - left
    return Head(tuple((left + right) / 2.0), math.degrees(math.atan2(across[1], across[0])))


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Median reduction over both ears in dB, two signals", ""]
    lines.append(f"{'moved':>6}{'Hz':>6}" + "".join(f"{aim:>19}" for aim in AIMS))
    for r in results:
        lines.append(f"{r['moved_cm']:>4}cm{r['frequency_hz']:>6g}" + "".join(f"{r[aim]:>19.1f}" for aim in AIMS))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[150, 200, 300, 500])
    parser.add_argument("--moved-cm", type=float, nargs="+", default=[0, 5, 10, 20])
    parser.add_argument("--cases", type=int, default=100)
    parser.add_argument("--uncalibrated", action="store_true", help="no measured distance or lid angle")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    main()
