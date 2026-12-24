"""Simulate what camera tracking can do when the ears were only measured with a phone.

`simulate_following` assumes the noise and speakers are known wherever the aim is. In the app
they are only known where the phone was held. Here the head moves afterwards, the camera sees
how far (`simulate_tracking`'s errors), and the two-speaker anti-noise is worked out in one of
these ways:

- keep: from the measurement where the head started; the camera is not used
- head model: that measurement, with the speakers' part moved as a model of a head says
- nearest of 3 or 5: from whichever measured head position the camera says is closest
  (3: start, and 8 cm left and right; 5: also 8 cm forward and back)
- blend of 3 or 5: from all of those, weighed by where the camera says the head is
  (`solve/ear_positions.py`, the code a session would call)
- exact: measured right where the head now is, which no user can do

The measurements are exact unless `--reading-error` or `--place-error-cm` say otherwise.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass

import numpy as np

from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, Sound, hear, noise_position, random_room, reduction_db
from noise_cancelling.simulate_following import CALIBRATION
from noise_cancelling.simulate_tracking import errors_at
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

WAYS = ("keep", "head model", "nearest of 3", "nearest of 5", "blend of 3", "blend of 5", "exact")
STEP_M = 0.08  # between measured head positions
PLACES_M = ((0.0, 0.0, 0.0), (-STEP_M, 0.0, 0.0), (STEP_M, 0.0, 0.0), (0.0, -STEP_M, 0.0), (0.0, STEP_M, 0.0))


@dataclass(frozen=True)
class Errors:
    """One standard deviation of what goes wrong when the ears are measured with a phone."""

    reading: float = 0.0  # each level and phase, as a share of its size
    place_m: float = 0.0  # where the head was at a measurement, against where it was meant to be
    camera_m: float | None = None  # typical error of the movement seen; None takes `simulate_tracking`'s


def main() -> None:
    args = parse_args()
    moves = [cm / 100.0 for cm in args.moved_cm]
    camera_m = None if args.camera_error_cm is None else args.camera_error_cm / 100.0
    errors = Errors(args.reading_error, args.place_error_cm / 100.0, camera_m)
    results = reaim(Scene(), args.frequencies, moves, args.cases, args.seed, errors)
    print(json.dumps(results, indent=2) if args.json else as_table(results))


def reaim(scene: Scene, frequencies: list[float], moves_m: list[float], cases: int = 100, seed: int = 1,
          errors: Errors | None = None) -> list[dict[str, object]]:
    """Median reduction over both ears for each distance moved, frequency and way of aiming."""
    errors = errors or Errors()
    results = []
    for move_m in moves_m:
        movements = [_movement(scene, move_m, np.random.default_rng((seed, i)), errors.camera_m)
                     for i in range(cases)]
        for frequency_hz in frequencies:
            rng = np.random.default_rng(seed)  # the same rooms and noises for every row
            rows = [_reductions(scene, *movement, frequency_hz, rng, errors, np.random.default_rng((seed, i, 1)))
                    for i, movement in enumerate(movements)]
            results.append({"moved_cm": round(move_m * 100.0), "frequency_hz": frequency_hz}
                           | {way: round(float(np.median(values)), 1)
                              for way, values in zip(WAYS, np.transpose(rows), strict=True)})
    return results


def _movement(scene: Scene, move_m: float, rng: np.random.Generator,
              camera_m: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """How far the head moves, and how far the camera says it moved.

    Mostly sideways and back and forth, as at a desk: a third as much up and down.
    """
    direction = rng.normal(size=3) * (1.0, 1.0, 1.0 / 3.0)
    move = move_m * direction / np.linalg.norm(direction)
    if camera_m is not None:  # off by this far, root mean square, in any direction
        return move, move + rng.normal(scale=camera_m / np.sqrt(3.0), size=3)
    start = np.asarray(scene.head.center) - np.mean(scene.speakers, axis=0)
    at_start, at_now = errors_at([(np.eye(3), start), (np.eye(3), start + move)], *CALIBRATION, rng)
    return move, move + (at_now - at_start).mean(axis=0)


def _reductions(scene: Scene, move: np.ndarray, seen: np.ndarray, frequency_hz: float,
                rng: np.random.Generator, errors: Errors, slips: np.random.Generator) -> list[float]:
    room = random_room(scene, rng)
    noise = noise_position(room, rng)
    tone_hz = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)

    def heard(offset) -> Sound:
        return hear(room, noise, _shifted(room.head, offset), tone_hz)

    places = [np.array(p) for p in PLACES_M]
    stored = [_misread(heard(p + errors.place_m * slips.standard_normal(3)), errors.reading, slips) for p in places]
    true = heard(move)
    believed = [stored[0], _by_model(room, stored[0], seen, tone_hz),
                _nearest(places[:3], stored, seen), _nearest(places, stored, seen),
                _blended(places[:3], stored[:3], seen), _blended(places, stored, seen), true]
    limit = loudest_command(tone_hz, room.headroom_db)
    return [reduction_db(true.noise_at_ears, true.ear_paths @ best_commands(b.ear_paths, b.noise_at_ears, limit))
            for b in believed]


def _misread(sound: Sound, share: float, rng: np.random.Generator) -> Sound:
    def slip(values: np.ndarray) -> np.ndarray:
        wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / np.sqrt(2.0)
        return values * (1.0 + share * wrong)

    return Sound(sound.noise_at_phone, slip(sound.noise_at_ears), sound.phone_paths, slip(sound.ear_paths))


def _blended(places: list[np.ndarray], stored: list[Sound], seen: np.ndarray) -> Sound:
    positions = [MeasuredPosition(p, [[EarResponse(s.noise_at_ears[e], s.ear_paths[e]) for e in (0, 1)]])
                 for p, s in zip(places, stored, strict=True)]
    left, right = ears_at(positions, seen)[0]
    return Sound(stored[0].noise_at_phone, np.array([left.noise, right.noise]), stored[0].phone_paths,
                 np.array([left.paths, right.paths]))


def _nearest(places: list[np.ndarray], stored: list[Sound], seen: np.ndarray) -> Sound:
    return stored[int(np.argmin([np.linalg.norm(seen - p) for p in places]))]


def _by_model(scene: Scene, start: Sound, seen: np.ndarray, frequency_hz: float) -> Sound:
    """The start's measurement, its speaker part changed as a head without a room around it says."""
    free = Room(echo_time_sec=0.0)
    speakers = np.array(scene.speakers)
    before, after = (sound_at(speakers, head.ears(), head, free, frequency_hz)
                     for head in (scene.head, _shifted(scene.head, seen)))
    return Sound(start.noise_at_phone, start.noise_at_ears, start.phone_paths, start.ear_paths * after / before)


def _shifted(head: Head, offset: np.ndarray) -> Head:
    return Head(tuple(np.asarray(head.center) + offset), head.turn_deg)


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Median reduction over both ears in dB, two signals, measured with a phone beforehand", ""]
    lines.append(f"{'moved':>6}{'Hz':>6}" + "".join(f"{way:>14}" for way in WAYS))
    for r in results:
        lines.append(f"{r['moved_cm']:>4}cm{r['frequency_hz']:>6g}" + "".join(f"{r[way]:>14.1f}" for way in WAYS))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[150, 200, 300, 500])
    parser.add_argument("--moved-cm", type=float, nargs="+", default=[0, 5, 10, 15])
    parser.add_argument("--cases", type=int, default=100)
    parser.add_argument("--reading-error", type=float, default=0.0, help="share by which each reading is off")
    parser.add_argument("--place-error-cm", type=float, default=0.0, help="how far off each measured position is")
    parser.add_argument("--camera-error-cm", type=float, help="how far off the movement seen typically is")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    main()
