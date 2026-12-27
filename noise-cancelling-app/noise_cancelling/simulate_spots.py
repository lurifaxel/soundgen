"""Measure many spots once, then follow the ears among them: does that keep high tones? Start at `main`.

    python -m noise_cancelling.simulate_spots

The listener holds the phone at one ear and moves their head about, then does the same at the other. The camera
notes where the ear was at each spot measured (noise, left and right speaker). Later the anti-tones are worked out
from the measured spot nearest to where the camera sees each ear, or from a blend of the nearest ones
(`solve/ear_positions.ears_at_spots`). Scored after the head has moved some way, against one measurement, and that
one with high tones turned down (`high_tone_share`).

`held still` is the other way to sweep: the head stays put and only the phone moves about beside each ear.

The room is made up (`room/`): a ball for a head, echoes off six walls, a steady noise. The camera is wrong by
`--camera-cm` (root mean square) each time it looks, and its picture is `--lag-sec` old while the head moves at
`--speed-cm-s`.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial

import numpy as np

from noise_cancelling.live_ears_spots import OUT_M, PLACES
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import loudest_command
from noise_cancelling.simulate_ears import Scene, noise_position, random_room, reduction_db
from noise_cancelling.simulate_phone_sweep import field, outside_head, rms
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.ear_positions import Spots, ears_at_spots, high_tone_share
from noise_cancelling.solve.steady_follow import LIVE_CAUTION

SPOTS = (10, 25, 50, 100, 200)  # measured at each ear
MOVES_CM = (0, 4, 8, 13)
AREA_M = (0.14, 0.14, 0.04)  # how far the head goes while measuring: to the sides, to and fro, up and down
TURN_DEG = 10.0  # and how far it turns either way
ECHO_SEC = (0.25, 0.4, 0.6)
OFF_EAR_M, HOLD_M = 0.015, 0.005  # the phone's microphone off the ear, and how the hand wanders
STILL_BOX_M = (0.08, 0.08, 0.04)  # where the phone goes beside an ear of a still head
READING = 0.04  # how far off each level and phase read is
SIDES = (-1.0, 1.0)


def misread(values: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / np.sqrt(2.0)
    turned = np.exp(2j * np.pi * rng.uniform())  # each measurement has a common phase of its own
    return turned * values * (1.0 + READING * wrong)


def head_somewhere(seat: np.ndarray, rng: np.random.Generator) -> Head:
    return Head(tuple(seat + rng.uniform(-1.0, 1.0, 3) * AREA_M), float(rng.uniform(-TURN_DEG, TURN_DEG)))


class Desk:
    """One made-up room, noise and tone."""

    def __init__(self, case: int, frequency_hz: float) -> None:
        self.rng = np.random.default_rng((1, case))
        scene = Scene()
        scene = replace(scene, room=replace(scene.room, echo_time_sec=ECHO_SEC[case % len(ECHO_SEC)]))
        self.room = random_room(scene, self.rng)
        self.noise = noise_position(self.room, self.rng)
        self.hz = frequency_hz * self.rng.uniform(0.97, 1.03)
        self.seat = np.array(self.room.head.center)
        self.limit = loudest_command(self.hz, self.room.headroom_db)

    def measure(self, head: Head, side: int, point: np.ndarray) -> np.ndarray:
        """Noise, left and right speaker as the phone reads them at `point`."""
        point = outside_head(point[None], np.array(head.center))
        return misread(field(self.room, self.noise, head, point, self.hz)[0], self.rng)

    def at_ear(self, head: Head, side: int) -> np.ndarray:
        off = np.array([SIDES[side] * OFF_EAR_M, 0.0, 0.0])
        return self.measure(head, side, head.ears()[side] + off + self.rng.normal(scale=HOLD_M, size=3))

    def moving(self, count: int, side: int, camera_m: float) -> Spots:
        """The phone held at the ear while the head goes about."""
        heads = [head_somewhere(self.seat, self.rng) for _ in range(count)]
        places = np.array([head.ears()[side] for head in heads]) + rms(camera_m, self.rng, (count, 3))
        return Spots(places, np.array([self.at_ear(head, side) for head in heads])[:, None, :])

    def guided(self, count: int, side: int, camera_m: float) -> Spots:
        """The first `count` of the places the app asks for, each reached a centimetre or so off."""
        heads = [Head(tuple(self.seat + OUT_M * np.array([*way, 0.0]) + rms(0.01, self.rng)),
                      float(self.rng.uniform(-TURN_DEG, TURN_DEG))) for way, _ in PLACES[:count]]
        places = np.array([head.ears()[side] for head in heads]) + rms(camera_m, self.rng, (count, 3))
        return Spots(places, np.array([self.at_ear(head, side) for head in heads])[:, None, :])

    def still(self, count: int, side: int, camera_m: float) -> Spots:
        """The head stays put and the phone goes about beside the ear."""
        still = Head(tuple(self.seat))
        ear = still.ears()[side]
        where = self.rng.uniform(-1.0, 1.0, (count, 3)) * STILL_BOX_M
        where[:, 0] = SIDES[side] * self.rng.uniform(0.005, STILL_BOX_M[0], count)
        points = outside_head(ear + where, self.seat)
        sound = field(self.room, self.noise, still, points, self.hz)  # all at once: the head does not move
        heard = np.array([misread(row, self.rng) for row in sound])
        places = points - [SIDES[side] * OFF_EAR_M, 0.0, 0.0]  # the ear this is taken to stand for
        return Spots(places + rms(camera_m, self.rng, (count, 3)), heard[:, None, :])

    def score(self, head: Head, ears: list[EarResponse], share: float = 1.0) -> float:
        true = field(self.room, self.noise, head, head.ears(), self.hz)
        command = share * aim(ears, 1.0, self.limit, LIVE_CAUTION)
        return reduction_db(true[:, 0], true[:, 1:] @ command)


def one_case(case: int, frequency_hz: float, args: argparse.Namespace) -> dict[str, list[float]]:
    """Decibels at both ears after each of `MOVES_CM`, for each way."""
    desk = Desk(case, frequency_hz)
    camera_m = args.camera_cm / 100.0
    seated = Head(tuple(desk.seat))
    one = [EarResponse(row[0], row[1:]) for row in (desk.at_ear(seated, side) for side in (0, 1))]
    counts = args.spots
    moving = [desk.moving(max(counts), side, camera_m) for side in (0, 1)]
    still = [desk.still(max(counts), side, camera_m) for side in (0, 1)]
    guided = {count: [desk.guided(count, side, camera_m) for side in (0, 1)] for count in (5, 9)}

    direction = desk.rng.normal(size=3) * (1.0, 1.0, 1.0 / 3.0)
    direction /= np.linalg.norm(direction)
    turn = float(desk.rng.uniform(-TURN_DEG, TURN_DEG))
    lag_m = args.lag_sec * args.speed_cm_s / 100.0
    out: dict[str, list[float]] = {}
    for move_cm in MOVES_CM:
        move = direction * move_cm / 100.0
        head = Head(tuple(desk.seat + move), turn if move_cm else 0.0)
        # What the camera says: the ears a moment ago, on the way here, and wrong by its error.
        behind = direction * min(lag_m, move_cm / 100.0)
        seen = head.ears() - behind + rms(camera_m, desk.rng, (2, 3))
        away = float(np.linalg.norm(move + rms(camera_m, desk.rng)))
        ways = {"one": desk.score(head, one), "guarded": desk.score(head, one, high_tone_share(desk.hz, away))}
        for count, spots in guided.items():
            ways[f"{count} guided"] = desk.score(head, [ears_at_spots(spots[side], seen[side], 4)[0]
                                                        for side in (0, 1)])
        for count in counts:
            for name, near in (("nearest", 1), ("blend", 4)):
                ears = [ears_at_spots(moving[side].first(count), seen[side], near)[0] for side in (0, 1)]
                ways[f"{name} {count}"] = desk.score(head, ears)
        ears = [ears_at_spots(still[side], seen[side], 1)[0] for side in (0, 1)]
        ways[f"held still {max(counts)}"] = desk.score(head, ears)
        for way, db in ways.items():
            out.setdefault(way, []).append(db)
    return out


def apart_cm(count: int, draws: int = 400) -> float:
    """From a place in the measured area to the nearest of `count` spots, half the time under this."""
    rng = np.random.default_rng(2)
    spots = rng.uniform(-1.0, 1.0, (draws, count, 3)) * AREA_M
    places = rng.uniform(-1.0, 1.0, (draws, 1, 3)) * AREA_M
    return float(np.median(np.linalg.norm(spots - places, axis=2).min(axis=1)) * 100.0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[450, 600, 750, 900])
    parser.add_argument("--spots", type=int, nargs="+", default=list(SPOTS))
    parser.add_argument("--cases", type=int, default=150)
    parser.add_argument("--camera-cm", type=float, default=1.0)
    parser.add_argument("--lag-sec", type=float, default=0.2)
    parser.add_argument("--speed-cm-s", type=float, default=0.0)
    args = parser.parse_args()
    print("nearest spot, half the time within: "
          + ", ".join(f"{count} spots {apart_cm(count):.1f} cm" for count in args.spots))
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            rows = list(pool.map(partial(one_case, frequency_hz=frequency_hz, args=args), range(args.cases),
                                 chunksize=4))
            print(f"\n{frequency_hz:g} Hz: median dB over both ears (share of rooms louder), moved "
                  + " ".join(f"{move} cm" for move in MOVES_CM))
            for way in rows[0]:
                values = np.array([row[way] for row in rows])
                print(f"{way:>16} " + " ".join(f"{db:6.1f} ({louder:3.0%})" for db, louder in
                                               zip(np.median(values, axis=0), np.mean(values < 0, axis=0),
                                                   strict=True)), flush=True)


if __name__ == "__main__":
    main()
