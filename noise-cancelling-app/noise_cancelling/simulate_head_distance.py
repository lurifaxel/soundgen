"""How far the head can move from a quick measurement, and what following it adds. Start at `main`.

    python -m noise_cancelling.simulate_head_distance

Each ear is measured once with the phone held a few centimetres off it, as in axel's runs (3 to 5 cm). The
head then moves some way in a random direction, a third as much up and down, and both ears are scored. The
anti-tones are worked out by the app's own `solve/ear_aim.aim`, holding the speakers back as live mode does
(`LIVE_CAUTION`), in these ways:

- plain: from the one measurement, without holding the speakers back
- fixed: from the one measurement, wherever the head is
- speakers: the two speaker paths corrected for the new distances, as a ball-shaped head with no room says,
  by as far as the camera saw the head move
- walk: that measurement, changed as a straight line in space says, fitted to what the phone heard on its way
  from one ear to the other past the face (`WALK_READINGS` of them, placed by the camera, the speakers
  taking turns as at a hold)
- sweep: the phone moved about beside each ear, fitted as a straight line in space (`solve/sweep_fit.py`)
- five: held at each ear at five head positions and blended (`solve/ear_positions.py`)
- guarded: fixed, with high tones turned down by how far the camera saw the head move (`high_tone_share`)

The room is made up (`room/`): a ball for a head, echoes off six walls. The camera's error in the movement it
sees is `--camera-cm` (root mean square), and each level and phase read is off by `--reading`.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial

import numpy as np

from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import loudest_command
from noise_cancelling.simulate_ears import Scene, noise_position, random_room, reduction_db
from noise_cancelling.simulate_phone_sweep import field, outside_head, rms
from noise_cancelling.simulate_reaim import PLACES_M
from noise_cancelling.solve.ear_aim import TURNS, EarResponse, aim
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at, high_tone_share
from noise_cancelling.solve.steady_follow import LIVE_CAUTION
from noise_cancelling.solve.sweep_fit import Swept, _fit_tone

WAYS = ("plain", "fixed", "speakers", "walk", "sweep", "five", "guarded")
MOVES_CM = (0, 2, 4, 6, 8, 10, 13, 16, 20, 25, 30)
ECHO_SEC = (0.25, 0.4, 0.6)  # a furnished, an ordinary and a bare room
OFF_EAR_M = 0.03  # the phone's microphone, outwards from the ear
HOLD_M = 0.01  # and how far the hand misses that
WALK_READINGS = 10
SWEEP_READINGS = 28
SWEEP_BOX_M = (0.08, 0.08, 0.04)
PHONE_SEEN_M = (0.01, 0.007)  # the camera's error in a phone position: the same every time, and at random
READING_SEC = 0.9  # between readings


def misread(values: np.ndarray, share: float, rng: np.random.Generator) -> np.ndarray:
    wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / np.sqrt(2.0)
    return values * (1.0 + share * wrong)


def as_ears(table: np.ndarray) -> list[EarResponse]:
    """A row per ear: noise, left speaker, right speaker."""
    return [EarResponse(row[0], row[1:]) for row in table]


def straight_line(places: np.ndarray, sources: np.ndarray, share: float, rng: np.random.Generator) -> np.ndarray:
    """Noise, left and right speaker as straight lines in space (rows: level, then slopes), as the app fits them.

    `sources` is the true sound at each reading's place. Each reading hears the noise and whatever the speakers
    play in that turn, all in one, so the three have to be told apart by the fit.
    """
    commands = np.array([TURNS[i % len(TURNS)] for i in range(len(places))], dtype=complex)
    heard = misread(sources[:, 0] + np.sum(commands * sources[:, 1:], axis=1), share, rng)
    ones = np.ones((len(places), 1))
    swept = Swept(READING_SEC * np.arange(len(places)), heard[:, None], ones.astype(complex), commands[:, None, :],
                  places, 0)
    return _fit_tone(swept, 0)[0].reshape(3, 4).T


def walk_points(center: np.ndarray, ears: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """From the left ear past the face to the right ear, about 12 cm in front of the middle of the head."""
    angle = np.linspace(0.0, np.pi, WALK_READINGS)
    out = np.linalg.norm(ears[1] - center) + OFF_EAR_M
    arc = np.stack([-out * np.cos(angle), (out + 0.03) * np.sin(angle), -0.05 * np.sin(angle)], axis=1)
    return outside_head(center + arc + rng.normal(scale=HOLD_M, size=arc.shape), center)


def model_paths(scene: Scene, head: Head, frequency_hz: float) -> np.ndarray:
    return sound_at(np.array(scene.speakers), head.ears(), head, Room(echo_time_sec=0.0), frequency_hz)


def one_case(case: int, frequency_hz: float, args: argparse.Namespace) -> list[list[float]]:
    """Decibels at both ears: a row per distance moved, a column per way."""
    rng = np.random.default_rng((args.seed, case))
    scene = Scene(headroom_db=args.headroom_db)
    scene = replace(scene, room=replace(scene.room, echo_time_sec=ECHO_SEC[case % len(ECHO_SEC)]))
    room = random_room(scene, rng)
    noise = noise_position(room, rng)
    tone_hz = frequency_hz * rng.uniform(0.97, 1.03)
    seat = np.array(room.head.center)
    ears = room.head.ears()
    outwards = np.array([[-OFF_EAR_M, 0.0, 0.0], [OFF_EAR_M, 0.0, 0.0]])

    def heard(head: Head, points: np.ndarray) -> np.ndarray:
        return misread(field(room, noise, head, points, tone_hz), args.reading, rng)

    def held(place: np.ndarray) -> np.ndarray:
        head = Head(tuple(seat + place))
        points = head.ears() + outwards + rng.normal(scale=HOLD_M, size=(2, 3))
        return heard(head, outside_head(points, seat + place))

    camera_m = args.camera_cm / 100.0
    bias = rms(PHONE_SEEN_M[0], rng)

    def seen(points: np.ndarray) -> np.ndarray:
        return points + bias + rms(PHONE_SEEN_M[1], rng, points.shape)

    one = held(np.zeros(3))
    five = [MeasuredPosition(np.array(p) + rms(camera_m, rng), [as_ears(held(np.array(p)))]) for p in PLACES_M]

    walk = walk_points(seat, ears, rng)
    ends = [outside_head(ear + side + rng.normal(scale=0.005, size=(7, 3)), seat)
            for ear, side in zip(ears, outwards, strict=True)]
    walk = np.vstack([ends[0], walk, ends[1]])  # held at one ear, on to the other, held there
    walk_slopes = straight_line(seen(walk) - seat, field(room, noise, room.head, walk, tone_hz), args.reading, rng)[1:]

    swept = []
    for ear, side in zip(ears, (-1.0, 1.0), strict=True):
        where = rng.uniform(-1.0, 1.0, (SWEEP_READINGS, 3)) * SWEEP_BOX_M
        where[:, 0] = side * rng.uniform(0.005, SWEEP_BOX_M[0], SWEEP_READINGS)
        where[:7] = side * np.array([OFF_EAR_M, 0.0, 0.0]) + rng.normal(scale=0.005, size=(7, 3))
        points = outside_head(ear + where, seat)
        places = seen(points) - ear
        fit = straight_line(places, field(room, noise, room.head, points, tone_hz), args.reading, rng)
        swept.append((np.median(places[:7], axis=0), places, fit))

    direction = rng.normal(size=3) * (1.0, 1.0, 1.0 / 3.0)
    direction /= np.linalg.norm(direction)
    seen_error = rms(camera_m, rng)
    limit = loudest_command(tone_hz, room.headroom_db)

    rows = []
    for move_cm in MOVES_CM:
        move = direction * move_cm / 100.0
        head = Head(tuple(seat + move))
        true = field(room, noise, head, head.ears(), tone_hz)
        moved = move + seen_error
        by_model = one.copy()
        by_model[:, 1:] *= (model_paths(room, Head(tuple(seat + moved)), tone_hz)
                            / model_paths(room, room.head, tone_hz))
        by_walk = one + moved @ walk_slopes.reshape(3, -1)
        by_sweep = []
        for at_ear, places, fit in swept:  # read at most as far out as the phone went
            where = np.clip(at_ear + moved, places.min(axis=0), places.max(axis=0))
            by_sweep.append(np.concatenate([[1.0], where]) @ fit)
        believed = [as_ears(one), as_ears(one), as_ears(by_model), as_ears(by_walk), as_ears(np.array(by_sweep)),
                    ears_at(five, moved)[0]]
        rows.append([reduction_db(true[:, 0], true[:, 1:] @ aim(ears_believed, 1.0, limit, caution))
                     for ears_believed, caution in zip(believed, [0.0] + [LIVE_CAUTION] * 5, strict=True)])
        kept = high_tone_share(tone_hz, float(np.linalg.norm(moved)))
        rows[-1].append(reduction_db(true[:, 0], true[:, 1:] @ (kept * aim(as_ears(one), 1.0, limit, LIVE_CAUTION))))
    return rows


def study(frequency_hz: float, args: argparse.Namespace, pool: ProcessPoolExecutor) -> np.ndarray:
    """Cases by distances by ways."""
    return np.array(list(pool.map(partial(one_case, frequency_hz=frequency_hz, args=args), range(args.cases))))


def reach_cm(medians: np.ndarray, floor_db: float) -> str:
    """How far the head gets before the median first drops under `floor_db`."""
    for i, value in enumerate(medians):
        if value < floor_db:
            if i == 0:
                return "0"
            share = (medians[i - 1] - floor_db) / (medians[i - 1] - value)
            return f"{MOVES_CM[i - 1] + share * (MOVES_CM[i] - MOVES_CM[i - 1]):.0f}"
    return f">{MOVES_CM[-1]}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200, 250, 300])
    parser.add_argument("--cases", type=int, default=120, help="rooms and noise positions, a third of each kind")
    parser.add_argument("--camera-cm", type=float, default=1.5)
    parser.add_argument("--reading", type=float, default=0.04)
    parser.add_argument("--headroom-db", type=float, default=15.0)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", help="also save every case here")
    args = parser.parse_args()
    saved = {}
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            results = study(frequency_hz, args, pool)
            saved[str(frequency_hz)] = results.round(2).tolist()
            quartile = np.percentile(results, 25, axis=0)
            medians = np.median(results, axis=0)
            louder = np.mean(results < 0.0, axis=0)
            print(f"\n{frequency_hz:g} Hz: median dB over both ears (share of rooms louder)")
            print(f"{'moved':>6}" + "".join(f"{way:>13}" for way in WAYS))
            for move, row, share in zip(MOVES_CM, medians, louder, strict=True):
                print(f"{move:>4}cm" + "".join(f"{db:>8.1f} {s:>3.0%}" + " " for db, s in zip(row, share, strict=True)))
            print("worst quarter under 6 dB at: "
                  + ", ".join(f"{way} {reach_cm(quartile[:, w], 6.0)}" for w, way in enumerate(WAYS)))
            for floor in (6.0, 0.0):
                print(f"<{floor:g}dB at" + "".join(f"{reach_cm(medians[:, i], floor) + ' cm':>13}"
                                                  for i in range(len(WAYS))))
            for i, kind in enumerate(ECHO_SEC):
                of_kind = np.median(results[i :: len(ECHO_SEC)], axis=0)
                print(f"  echo {kind} s, under 6 dB at: "
                      + ", ".join(f"{way} {reach_cm(of_kind[:, w], 6.0)}" for w, way in enumerate(WAYS)), flush=True)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as file:
            json.dump(saved, file)


if __name__ == "__main__":
    main()
