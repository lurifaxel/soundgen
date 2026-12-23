"""Simulate ways to work out the sound at the ears from microphones that are not there.

The microphones are the phone and the one in the MacBook. Every method then plays what
should silence the ears if its estimate were true:

- phone only: no estimate, just silence at the phone. This is what the canceller does today.
- geometry: only the positions are known. Assumes noise from any direction and no echoes.
- other noises: the ears were measured earlier in this room, with noises in other places.
- this noise: the ears were measured earlier with this very noise, still in the same place.

The last two measure the speakers at the ears as well, by holding the phone at each ear.
Since then the head has moved by `--moved-cm`. Steady tones, one noise source at a time.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace

import numpy as np

from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.estimate import from_many_noises, from_this_noise
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, moved, noise_position, random_room, reduction_db, summarize

METHODS = (
    "phone only", "geometry, phone", "other noises, phone", "other noises, phone+Mac", "this noise, phone",
)
PHONE_PLACES = {"desk": Scene.phone, "head": (2.3, 1.35, 1.15)}  # by the head: 11 cm from the right ear
MAC_MICROPHONE = (1.95, 1.75, 0.92)
OPEN_SPACE = Room(echo_time_sec=0.0)


@dataclass
class Trial:
    scene: Scene
    phone: tuple[float, float, float]
    signals: int = 2  # 1: the same on both speakers
    moved_m: float = 0.02  # how far the head moved since the ears were measured
    error: float = 0.05  # of every response measured beforehand, as a share of it
    examples: int = 30  # noises used by "other noises"
    tests: int = 6  # noises tried in each room


@dataclass
class Heard:
    """Sound at the microphones (phone first) and at the ears. One column per source."""

    microphones: np.ndarray
    ears: np.ndarray


def main() -> None:
    args = parse_args()
    trial = Trial(Scene(headroom_db=args.headroom_db), PHONE_PLACES[args.phone], args.signals,
                  args.moved_cm / 100.0, args.error)
    results = compare(trial, args.frequencies, args.rooms, args.seed)
    print(json.dumps(results, indent=2) if args.json else as_table(results))


def compare(trial: Trial, frequencies: list[float], rooms: int = 12, seed: int = 1) -> list[dict[str, object]]:
    """Reduction over both true ears for each frequency and method."""
    results = []
    for frequency_hz in frequencies:
        rng = np.random.default_rng(seed)  # the same rooms for every frequency
        rows = np.vstack([_one_room(trial, frequency_hz, rng) for _ in range(rooms)])
        results += [summarize(frequency_hz, method, values) for method, values in zip(METHODS, rows.T, strict=True)]
    return results


def _one_room(trial: Trial, frequency_hz: float, rng: np.random.Generator) -> np.ndarray:
    """Decibels gained in one random room: a row per noise, a column per method."""
    scene = random_room(trial.scene, rng)
    frequency_hz *= 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    noises = np.array([noise_position(scene, rng) for _ in range(trial.tests)])
    others = np.array([noise_position(scene, rng) for _ in range(trial.examples)])
    speakers = np.array(scene.speakers)
    head_now = moved(scene.head, trial.moved_m, rng)

    now, paths_now = (_hear(trial, scene, s, head_now, frequency_hz) for s in (noises, speakers))
    before, examples, paths_before = (
        _with_errors(_hear(trial, scene, s, scene.head, frequency_hz), trial.error, rng)
        for s in (noises, others, speakers)
    )
    open_space = replace(scene, room=OPEN_SPACE)
    around, paths_open = (_hear(trial, open_space, s, scene.head, frequency_hz)
                          for s in (_all_around(scene.head), speakers))

    phone = slice(0, 1)
    by_geometry = from_many_noises(around.microphones[phone], around.ears)
    by_others = from_many_noises(examples.microphones[phone], examples.ears)
    by_others_with_mac = from_many_noises(examples.microphones, examples.ears)

    rows = []
    for i in range(trial.tests):
        microphones = now.microphones[:, i]
        by_this = from_this_noise(before.microphones[phone, i], before.ears[:, i])
        # What each method tries to silence, and how it thinks the speakers sound there.
        aims = [
            (paths_now.microphones[phone], microphones[phone]),
            (paths_open.ears, by_geometry @ microphones[phone]),
            (paths_before.ears, by_others @ microphones[phone]),
            (paths_before.ears, by_others_with_mac @ microphones),
            (paths_before.ears, by_this @ microphones[phone]),
        ]
        limit = loudest_command(frequency_hz, scene.headroom_db)
        commands = [_play(paths, noise, limit, trial.signals if n else 1) for n, (paths, noise) in enumerate(aims)]
        rows.append([reduction_db(now.ears[:, i], paths_now.ears @ c) for c in commands])
    return np.array(rows)


def _hear(trial: Trial, scene: Scene, sources: np.ndarray, head: Head, frequency_hz: float) -> Heard:
    """Each source scaled to reach the head, in open space, at level 1. A pair of speakers counts as one."""
    places = np.vstack([trial.phone, MAC_MICROPHONE, head.ears()])
    distance = np.linalg.norm(sources - np.asarray(scene.head.center), axis=1)
    share = 0.5 if len(sources) == 2 else 1.0
    sound = sound_at(sources, places, head, scene.room, frequency_hz) * distance * share
    return Heard(sound[:2], sound[2:])


def _with_errors(heard: Heard, error: float, rng: np.random.Generator) -> Heard:
    def disturb(values: np.ndarray) -> np.ndarray:
        random = rng.normal(size=(2, *values.shape)) / np.sqrt(2.0)
        return values * (1.0 + error * (random[0] + 1j * random[1]))

    return Heard(disturb(heard.microphones), disturb(heard.ears))


def _all_around(head: Head, count: int = 60) -> np.ndarray:
    """Points spread evenly over a ball two metres from the head."""
    step = np.arange(count) + 0.5
    height = 1.0 - 2.0 * step / count
    turn = np.pi * (1.0 + 5.0**0.5) * step
    flat = np.sqrt(1.0 - height**2)
    return np.asarray(head.center) + 2.0 * np.stack([flat * np.cos(turn), flat * np.sin(turn), height], axis=1)


def _play(paths: np.ndarray, noise: np.ndarray, limit: float, signals: int) -> np.ndarray:
    if signals == 2:
        return best_commands(paths, noise, limit)
    both = np.ones((2, 1))
    return both @ best_commands(paths @ both, noise, limit)


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Reduction over both ears in dB: median (worst tenth), share of cases made louder", ""]
    lines.append(f"{'Hz':>6}" + "".join(f"{m:>25}" for m in METHODS))
    for i in range(0, len(results), len(METHODS)):
        group = results[i : i + len(METHODS)]
        cells = [f"{r['median_db']:.1f} ({r['worst_tenth_db']:.1f}) {r['louder_share']:.0%}" for r in group]
        lines.append(f"{group[0]['frequency_hz']:>6g}" + "".join(f"{c:>25}" for c in cells))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200, 300, 500])
    parser.add_argument("--rooms", type=int, default=12, help="rooms to try, with six noises in each")
    parser.add_argument("--phone", choices=PHONE_PLACES, default="desk", help="where the phone lies")
    parser.add_argument("--signals", type=int, choices=(1, 2), default=2, help="1: same signal on both speakers")
    parser.add_argument("--moved-cm", type=float, default=2.0, help="how far the head moved since it was measured")
    parser.add_argument("--error", type=float, default=0.05, help="error of each earlier measurement, as a share")
    parser.add_argument("--headroom-db", type=float, default=15.0, help="how far above the noise the Mac can play")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    main()
