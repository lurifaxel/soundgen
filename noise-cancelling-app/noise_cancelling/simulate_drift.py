"""Compare microphones near the ears with speakers beside the head, when the Mac's microphone drifts.

Today the noise at the ears is worked out from the Mac's microphone, by a ratio measured once. In the
10-minute run of 2026-12-25 the level there fell 30% while the phone's stayed, so the anti-tones came out
too weak. A microphone left near each ear hears the noise where it matters and does not need that ratio.
Levels, caps and errors are those of `simulate_next_try`.

    python -m noise_cancelling.simulate_drift
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from noise_cancelling import simulate_next_try as next_try
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands
from noise_cancelling.simulate_ears import Scene, noise_position, random_room
from noise_cancelling.simulate_setups import follow, hear, outwards, rough
from noise_cancelling.solve.ear_aim import EarResponse, aim

DRIFTS = (0.0, 0.15, 0.3)  # how far the ratio of noise at the ears to noise at the Mac has moved
MIC_M = 0.055  # a microphone left this far out from each ear, as on a headrest
SPEAKERS = ("Mac, sitting back", "Mac, up close", "pair beside head")


def room_paths(number: int, frequency_hz: float) -> dict[str, tuple]:
    """For each speaker setup: noise and paths at the ears, and at a microphone out from each ear."""
    rng = np.random.default_rng([5, number, int(frequency_hz)])  # the rooms of `simulate_next_try`
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    frequency = frequency_hz * 2.0 ** rng.uniform(-1 / 24, 1 / 24)
    found = {}
    for name in SPEAKERS:
        shift, offsets, _ = next_try.SETUPS[name]
        head = Head(tuple(np.add(scene.head.center, shift)))
        speakers = np.array(scene.speakers) if offsets is None else np.add(head.center, offsets)
        away = np.linalg.norm(speakers - np.asarray(head.center), axis=1)
        places = np.vstack([head.ears(), outwards(head, MIC_M)])
        d, paths = hear(replace(scene, head=head), noise, speakers, places, head, frequency)
        found[name] = (d, paths / away)
    return found


def left_over_db(noise: np.ndarray, paths: np.ndarray, commands: np.ndarray) -> float:
    """The worse ear's gain."""
    left = np.abs(noise + paths @ commands)
    return float(np.min(20 * np.log10(np.abs(noise) / np.maximum(left, 1e-12))))


def judge(noise: np.ndarray, paths: np.ndarray, rng: np.random.Generator) -> list[float]:
    """The worse ear's gain: from the Mac's microphone at each drift, then with microphones near the ears.

    `noise` and `paths` have the two ears first, then the two microphones.
    """
    believed = rough(paths, next_try.ERROR, rng)
    measured = rough(noise, next_try.ERROR, rng)
    ears = [EarResponse(noise=measured[i], paths=believed[i]) for i in (0, 1)]
    planned = aim(ears, 1.0, next_try.CAP)
    way = np.exp(2j * np.pi * rng.random())  # a drift can go any way in size and timing
    gains = [left_over_db(noise[:2], paths[:2], planned * (1.0 + drift * way)) for drift in DRIFTS]
    # Following by the ear microphones ends where they hear least, if it settles at all.
    settles = np.any(follow(paths[2:], noise[2:], believed[2:], next_try.CAP))
    commands = best_commands(paths[2:], noise[2:], next_try.CAP) if settles else np.zeros(2)
    return [*gains, left_over_db(noise[:2], paths[:2], commands)]


def predict(rooms: list[dict], frequency_hz: float, level: float) -> dict[str, np.ndarray]:
    """For each speaker setup: (room, way of following) the worse ear's dB."""
    mac = [np.abs(room[name][1][:2]) for room in rooms for name in SPEAKERS[:2]]
    scale = next_try.MAC_PATH[frequency_hz] / np.median(mac)
    found = {}
    for name in SPEAKERS:
        rows = []
        for number, room in enumerate(rooms):
            loud = level / np.sqrt(np.prod(np.abs(room[SPEAKERS[0]][0][:2])))
            noise, paths = room[name]
            rows.append(judge(noise * loud, paths * scale, np.random.default_rng([1, number])))
        found[name] = np.array(rows)
    return found


def table(frequency_hz: float, noise_name: str, found: dict[str, np.ndarray]) -> str:
    ways = [f"Mac mic, {drift:.0%} drift" for drift in DRIFTS] + ["ear mics"]
    lines = [f"\n{frequency_hz:g} Hz, {noise_name}", f"{'':<20}" + "".join(f"{way:>22}" for way in ways)]
    for name, gains in found.items():
        cells = [f"{np.mean(gains[:, i] >= 6):>6.0%} {np.median(gains[:, i]):>5.1f} dB" for i in range(len(ways))]
        lines.append(f"{name:<20}" + "".join(f"{cell:>22}" for cell in cells))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=400)
    args = parser.parse_args()
    print("share of runs with 6 dB at both ears, and the worse ear's median gain")
    with ProcessPoolExecutor() as pool:
        for frequency_hz, noises in next_try.NOISES.items():
            rooms = list(pool.map(room_paths, range(args.rooms), [frequency_hz] * args.rooms))
            for noise_name, level in noises[:1]:
                print(table(frequency_hz, noise_name, predict(rooms, frequency_hz, level)))


if __name__ == "__main__":
    main()
