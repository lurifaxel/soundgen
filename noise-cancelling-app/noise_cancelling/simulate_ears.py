"""Simulate what a listener's two ears hear, for different ways to aim the anti-noise.

For many made-up rooms and noise positions, it works out the anti-tone each strategy would settle
on and compares the ears with it on and off:

- phone: one signal on both speakers, silent at the phone. This is what the canceller does today.
- one signal: the same signal on both speakers, best for both ears together.
- two signals: left and right speakers driven separately, best for both ears together.

The last two are upper limits. They assume that the noise and the speakers are known exactly
for a head `--head-error-cm` away from the true one, which nothing in the app can do yet.
Steady tones only.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field, replace

import numpy as np

from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands, loudest_command

STRATEGIES = ("phone", "one signal", "two signals")


@dataclass
class Scene:
    """Where everything is, in metres from a corner of the room. See `Head` for the axes."""

    room: Room = field(default_factory=Room)
    head: Head = Head((2.1, 1.3, 1.2))
    speakers: tuple = ((1.97, 1.85, 0.9), (2.23, 1.85, 0.9))  # left, right: a MacBook 55 cm away
    phone: tuple = (2.45, 1.75, 0.9)  # on the desk, beside the MacBook
    headroom_db: float = 15.0  # how much louder than the noise the speakers can play


@dataclass
class Sound:
    """One tone in one scene, at the phone and at the ears."""

    noise_at_phone: np.ndarray
    noise_at_ears: np.ndarray
    phone_paths: np.ndarray  # one column per speaker
    ear_paths: np.ndarray


def main() -> None:
    args = parse_args()
    scene = Scene(room=Room(echo_time_sec=args.echo_time_sec), headroom_db=args.headroom_db)
    results = compare(scene, args.frequencies, args.noises, args.head_error_cm / 100.0, args.seed)
    print(json.dumps(results, indent=2) if args.json else as_table(results))


def compare(scene: Scene, frequencies: list[float], noises: int = 100, head_error_m: float = 0.0,
            seed: int = 1) -> list[dict[str, object]]:
    """Reduction over both ears around each frequency, for each strategy, over many cases.

    One room can favour one frequency by luck, so every case is another room, another noise
    position and a tone up to a sixth of an octave away.
    """
    rng = np.random.default_rng(seed)
    cases = [_random_case(scene, head_error_m, rng) for _ in range(noises)]
    results = []
    for frequency_hz in frequencies:
        rows = [_reductions(room, noise, believed, frequency_hz * detune) for room, noise, believed, detune in cases]
        for strategy, values in zip(STRATEGIES, np.transpose(rows), strict=True):
            results.append(summarize(frequency_hz, strategy, values))
    return results


def summarize(frequency_hz: float, strategy: str, values: np.ndarray) -> dict[str, object]:
    return {
        "frequency_hz": frequency_hz,
        "strategy": strategy,
        "median_db": round(float(np.median(values)), 1),
        "worst_tenth_db": round(float(np.percentile(values, 10)), 1),
        "louder_share": round(float(np.mean(values < 0.0)), 2),
    }


def _random_case(scene: Scene, head_error_m: float, rng: np.random.Generator) -> tuple[Scene, np.ndarray, Head, float]:
    """A room with its far walls elsewhere, a noise in it, where the head is thought to be, and a detuning."""
    varied = random_room(scene, rng)
    return varied, noise_position(varied, rng), moved(scene.head, head_error_m, rng), 2.0 ** rng.uniform(-1 / 6, 1 / 6)


def random_room(scene: Scene, rng: np.random.Generator) -> Scene:
    """The same desk in a room of another size."""
    size = tuple(float(s) for s in np.array(scene.room.size) * rng.uniform(0.9, 1.5, 3) * (1.0, 1.0, 0.85))
    return replace(scene, room=replace(scene.room, size=size))


def _reductions(scene: Scene, noise: np.ndarray, believed: Head, frequency_hz: float) -> list[float]:
    """Decibels gained at the true ears by each strategy, in the order of STRATEGIES."""
    true = hear(scene, noise, scene.head, frequency_hz)
    aimed = true if believed == scene.head else hear(scene, noise, believed, frequency_hz)
    limit = loudest_command(frequency_hz, scene.headroom_db)
    both = np.ones((2, 1))
    commands = [
        both @ best_commands(true.phone_paths @ both, true.noise_at_phone, limit),
        both @ best_commands(aimed.ear_paths @ both, aimed.noise_at_ears, limit),
        best_commands(aimed.ear_paths, aimed.noise_at_ears, limit),
    ]
    return [reduction_db(true.noise_at_ears, true.ear_paths @ c) for c in commands]


def hear(scene: Scene, noise: np.ndarray, head: Head, frequency_hz: float) -> Sound:
    """The noise and the speakers, scaled as `loudest_command` describes."""
    places = np.vstack([scene.phone, head.ears()])
    from_noise = sound_at(noise, places, head, scene.room, frequency_hz)[:, 0]
    from_speakers = sound_at(np.array(scene.speakers), places, head, scene.room, frequency_hz)
    from_noise = from_noise * _distance(noise, scene.head.center)
    from_speakers = from_speakers * _distance(np.mean(scene.speakers, axis=0), scene.head.center) / 2.0
    return Sound(from_noise[:1], from_noise[1:], from_speakers[:1], from_speakers[1:])


def reduction_db(noise: np.ndarray, anti: np.ndarray) -> float:
    """Positive when the two ears together get less sound."""
    left_over = np.sum(np.abs(noise + anti) ** 2) / np.sum(np.abs(noise) ** 2)
    return -10.0 * math.log10(max(float(left_over), 1e-6))  # 60 dB is as good as silent


def noise_position(scene: Scene, rng: np.random.Generator) -> np.ndarray:
    """A random place in the room, at least a metre from the head and 20 cm from the walls."""
    while True:
        position = rng.uniform(0.2, np.array(scene.room.size) - 0.2)
        if _distance(position, scene.head.center) >= 1.0:
            return position


def moved(head: Head, distance_m: float, rng: np.random.Generator) -> Head:
    if distance_m == 0.0:
        return head
    direction = rng.normal(size=3)
    center = np.asarray(head.center) + distance_m * direction / np.linalg.norm(direction)
    return Head(tuple(center), head.turn_deg)


def _distance(a, b) -> float:
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Reduction over both ears in dB: median (worst tenth), share of cases made louder", ""]
    lines.append(f"{'Hz':>6}" + "".join(f"{s:>24}" for s in STRATEGIES))
    for i in range(0, len(results), len(STRATEGIES)):
        group = results[i : i + len(STRATEGIES)]
        cells = [f"{r['median_db']:.1f} ({r['worst_tenth_db']:.1f}) {r['louder_share']:.0%}" for r in group]
        lines.append(f"{group[0]['frequency_hz']:>6g}" + "".join(f"{c:>24}" for c in cells))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[80, 100, 150, 200, 300, 500])
    parser.add_argument("--noises", type=int, default=100, help="rooms and noise positions to try")
    parser.add_argument("--echo-time-sec", type=float, default=0.4, help="0 for a space without echoes")
    parser.add_argument("--headroom-db", type=float, default=15.0, help="how far above the noise the Mac can play")
    parser.add_argument("--head-error-cm", type=float, default=2.0, help="how far off the assumed head position is")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    main()
