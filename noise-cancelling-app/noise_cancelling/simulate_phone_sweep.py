"""One slow sweep of the phone around the head against five still holds, with the phone tracked by the camera.

    python -m noise_cancelling.simulate_phone_sweep

`five holds` is what ear mode does: the phone held "at" each ear at five head positions, a hold being off by the
placement error, and the aim blended by where the camera says the head is (`solve/ear_positions.py`).
`sweep` moves the phone beside each ear while the head is still. The camera says where each reading was taken,
off by the same error (half of it the same for every reading, as a wrong offset from marker to microphone is),
and each of the noise and the two speakers is fitted as a straight line in space, read at where the ear now is.
The head is a hard ball in a room with echoes (`room/`), so the phone cannot be where the head is.
"""

from __future__ import annotations

import argparse

import numpy as np

from noise_cancelling.room.head import HEAD_RADIUS, Head
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, noise_position, random_room, reduction_db
from noise_cancelling.simulate_reaim import PLACES_M
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

CAMERA_M = 0.007  # typical error of the head movement the camera sees
READING = 0.04  # share by which each level and phase is off
BOX_M = (0.08, 0.08, 0.04)  # the sweep: this far outwards from the ear, and either way back and forth and up


def field(room: Scene, noise: np.ndarray, head: Head, points: np.ndarray, frequency_hz: float) -> np.ndarray:
    """At each point: the noise, the left speaker and the right speaker."""
    from noise_cancelling.room.echoes import sound_at

    sources = np.vstack([noise, room.speakers])
    seat = np.array(room.head.center)
    sound = sound_at(sources, points, head, room.room, frequency_hz)
    sound[:, 0] *= np.linalg.norm(noise - seat)
    sound[:, 1:] *= np.linalg.norm(np.mean(room.speakers, axis=0) - seat) / 2.0
    return sound


def outside_head(points: np.ndarray, center: np.ndarray) -> np.ndarray:
    away = points - center
    distance = np.linalg.norm(away, axis=1, keepdims=True)
    return center + away * np.maximum(1.0, (HEAD_RADIUS + 0.005) / distance)


def misread(values: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / np.sqrt(2.0)
    return values * (1.0 + READING * wrong)


def rms(size_m: float, rng: np.random.Generator, shape: tuple = (3,)) -> np.ndarray:
    """An error in any direction, `size_m` root mean square."""
    return rng.standard_normal(shape) * size_m / np.sqrt(3.0)


def holds(room, noise, frequency_hz, error_m, rng) -> list[MeasuredPosition]:
    seat = np.array(room.head.center)
    positions = []
    for place in np.array(PLACES_M):
        head = Head(tuple(seat + place))
        points = outside_head(head.ears() + rms(error_m, rng, (2, 3)), seat + place)
        heard = misread(field(room, noise, head, points, frequency_hz), rng)
        ears = [EarResponse(row[0], row[1:]) for row in heard]
        positions.append(MeasuredPosition(place + rms(CAMERA_M, rng), [ears]))
    return positions


def sweep(room, noise, frequency_hz, error_m, readings, rng) -> list[tuple[np.ndarray, np.ndarray]]:
    """For each ear: where the camera says the phone was, from that ear at the seat, and what was heard."""
    head = room.head
    center = np.array(head.center)
    swept = []
    for ear, outwards in zip(head.ears(), (-1.0, 1.0), strict=True):
        where = rng.uniform(-1.0, 1.0, (readings, 3)) * BOX_M
        where[:, 0] = outwards * rng.uniform(0.005, BOX_M[0], readings)
        points = outside_head(ear + where, center)
        heard = misread(field(room, noise, head, points, frequency_hz), rng)
        seen = points - ear + rms(error_m / np.sqrt(2.0), rng) + rms(error_m / np.sqrt(2.0), rng, (readings, 3))
        swept.append((seen, heard))
    return swept


def fitted(swept, offset: np.ndarray) -> list[EarResponse]:
    ears = []
    for seen, heard in swept:
        columns = np.column_stack([np.ones(len(seen)), seen])
        solved = np.linalg.lstsq(columns, heard, rcond=None)[0]
        inside = np.clip(offset, seen.min(axis=0), seen.max(axis=0))  # never past what was measured
        value = np.concatenate([[1.0], inside]) @ solved
        ears.append(EarResponse(value[0], value[1:]))
    return ears


def reductions(scene, frequency_hz, move_m, error_m, readings, case) -> list[float]:
    """Five holds, sweeps of each length, and aiming with the truth."""
    rng = np.random.default_rng((1, case))
    room = random_room(scene, rng)
    noise = noise_position(room, rng)
    tone_hz = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    direction = rng.normal(size=3) * (1.0, 1.0, 1.0 / 3.0)
    move = move_m * direction / np.linalg.norm(direction)
    head = Head(tuple(np.array(room.head.center) + move))
    true = field(room, noise, head, head.ears(), tone_hz)
    seen = move + rms(CAMERA_M, rng)
    believed = [ears_at(holds(room, noise, tone_hz, error_m, rng), seen)[0]]
    believed += [fitted(sweep(room, noise, tone_hz, error_m, n, rng), seen) for n in readings]
    believed.append([EarResponse(row[0], row[1:]) for row in true])
    limit = loudest_command(tone_hz, room.headroom_db)
    return [reduction_db(true[:, 0], true[:, 1:] @ best_commands(np.array([e.paths for e in ears]),
                                                                np.array([e.noise for e in ears]), limit))
            for ears in believed]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200, 300, 500])
    parser.add_argument("--moved-cm", type=float, nargs="+", default=[0, 4, 8])
    parser.add_argument("--error-cm", type=float, nargs="+", default=[1, 2])
    parser.add_argument("--readings", type=int, nargs="+", default=[12, 30], help="for each ear, in the sweep")
    parser.add_argument("--cases", type=int, default=60)
    args = parser.parse_args()
    ways = ["five holds", *(f"sweep {n}" for n in args.readings), "exact"]
    print("Median reduction over both ears in dB")
    print(f"{'error':>6}{'moved':>6}{'Hz':>5}" + "".join(f"{way:>12}" for way in ways))
    for error in args.error_cm:
        for moved in args.moved_cm:
            for frequency in args.frequencies:
                rows = [reductions(Scene(), frequency, moved / 100.0, error / 100.0, args.readings, case)
                        for case in range(args.cases)]
                print(f"{error:>4g}cm{moved:>4g}cm{frequency:>5g}"
                      + "".join(f"{value:>12.1f}" for value in np.median(rows, axis=0)), flush=True)


if __name__ == "__main__":
    main()
