"""Predict which speaker setup to try next, with levels taken from the runs of 2026-12-25.

In each made-up room, with a steady tone from across it, the two speakers are aimed at both ears within
the app's loudness limit, from a measurement that is off by as much as the real runs were. Speakers: the
Mac's, sitting back or up close, or two small wired ones 30 cm either side of the head.

Unlike the other simulators, levels are in the app's own units: what the phone read, per unit of command.

    python -m noise_cancelling.simulate_next_try
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands
from noise_cancelling.simulate_ears import Scene, moved, noise_position, random_room
from noise_cancelling.simulate_setups import FRONT, hear, rough

CAP = 0.06  # the app's --max-anti-amplitude, per speaker
# Each part of a reading is off by this share: it reproduces the up-close runs of 2026-12-25 within 4 dB.
ERROR = 0.15
# What the phone read at the ear per unit of command, Mac speakers at volume 40 (runs of 24 and 25 December).
MAC_PATH = {100.0: 0.0047, 400.0: 0.0153}
# The noise at the ears in the same units: the room's hum, and the tone from another phone.
NOISES = {
    100.0: (("hum, as at the ear hold of 24 December", 7e-4), ("hum half as strong, as recorded", 3.5e-4)),
    400.0: (("tone as at 10:35 and 10:57", 5e-4), ("tone 12 dB quieter, as at 10:45", 1.25e-4)),
}
BACK = (0.0, 0.0, 0.0)  # the head 55 cm from the Mac's speakers
CLOSE = (0.0, 0.25, 0.0)  # 30 cm
# name: (where the head is, speakers from the head's centre or None for the Mac's, how much louder)
SETUPS = {
    "Mac, sitting back": (BACK, None, 1.0),
    "Mac, up close": (CLOSE, None, 1.0),
    "pair beside head": (BACK, FRONT, 1.0),
    "pair, knob 6 dB up": (BACK, FRONT, 2.0),
    "Mac, sitting back, volume 75": (BACK, None, 4.0),  # about 12 dB, read off 40 to 100 giving 20 dB
}
MOVES_M = (0.0, 0.05)


def cancel(noise: np.ndarray, paths: np.ndarray, then: tuple[np.ndarray, np.ndarray],
           rng: np.random.Generator) -> tuple[float, float]:
    """The worse ear's gain in dB, and the loudest command as a share of the cap.

    `noise` and `paths` are what was measured; `then` is what they are while cancelling.
    """
    commands = best_commands(rough(paths, ERROR, rng), rough(noise, ERROR, rng), CAP)
    later_noise, later_paths = then
    left = np.abs(later_noise + later_paths @ commands)
    return float(np.min(20 * np.log10(np.abs(later_noise) / np.maximum(left, 1e-12)))), float(
        np.abs(commands).max() / CAP)


def room_paths(number: int, frequency_hz: float) -> dict[str, list]:
    """For each setup: the noise and speaker paths where the head was measured, and after each move."""
    rng = np.random.default_rng([5, number, int(frequency_hz)])
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    frequency = frequency_hz * 2.0 ** rng.uniform(-1 / 24, 1 / 24)
    found = {}
    for name, (shift, offsets, _) in SETUPS.items():
        head = Head(tuple(np.add(scene.head.center, shift)))
        speakers = np.array(scene.speakers) if offsets is None else np.add(head.center, offsets)
        places = []
        for distance in MOVES_M:
            now = head if distance == 0.0 else moved(head, distance, np.random.default_rng([6, number]))
            places.append(hear(replace(scene, head=head), noise, speakers, now.ears(), now, frequency))
        sources = np.vstack([noise, speakers])
        # `hear` scales each source to 1 at the head's centre; undo that for the speakers, so near is loud.
        away = np.linalg.norm(sources - np.asarray(head.center), axis=1)[1:]
        found[name] = [(d, paths / away) for d, paths in places]
    return found


def predict(rooms: list[dict], frequency_hz: float, level: float, seed: int = 1) -> dict[str, np.ndarray]:
    """For each setup: (room, move, worse ear's dB or share of the cap)."""
    # One scale for all setups, so that the Mac's paths are as strong as measured.
    mac = [np.abs(room[name][0][1]) for room in rooms for name in ("Mac, sitting back", "Mac, up close")]
    scale = MAC_PATH[frequency_hz] / np.median(mac)
    found = {name: np.zeros((len(rooms), len(MOVES_M), 2)) for name in SETUPS}
    for number, room in enumerate(rooms):
        # The noise is as strong as measured where the head sits back, and the same noise for every setup.
        loud = level / np.sqrt(np.prod(np.abs(room["Mac, sitting back"][0][0])))
        for name, (_, _, gain) in SETUPS.items():
            noise, paths = room[name][0]
            for h, (later_noise, later_paths) in enumerate(room[name]):
                then = (later_noise * loud, later_paths * scale * gain)
                found[name][number, h] = cancel(noise * loud, paths * scale * gain, then,
                                                np.random.default_rng([seed, number]))
    return found


def table(frequency_hz: float, noise_name: str, found: dict[str, np.ndarray]) -> str:
    lines = [f"\n{frequency_hz:g} Hz, {noise_name}",
             f"{'':<30}{'median dB':>10}{'6 dB both':>11}{'at the cap':>12}{'moved 5 cm':>18}"]
    for name, values in found.items():
        db, share = values[:, 0, 0], values[:, 0, 1]
        after = values[:, 1, 0]
        lines.append(f"{name:<30}{np.median(db):>10.1f}{np.mean(db >= 6):>11.0%}{np.mean(share > 0.99):>12.0%}"
                     f"{np.median(after):>10.1f} /{np.mean(after >= 6):>5.0%}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=400)
    args = parser.parse_args()
    print("the worse ear's gain: median dB, share of runs with 6 dB at both ears, share held back by the cap")
    with ProcessPoolExecutor() as pool:
        for frequency_hz, noises in NOISES.items():
            rooms = list(pool.map(room_paths, range(args.rooms), [frequency_hz] * args.rooms))
            for noise_name, level in noises:
                print(table(frequency_hz, noise_name, predict(rooms, frequency_hz, level)))


if __name__ == "__main__":
    main()
