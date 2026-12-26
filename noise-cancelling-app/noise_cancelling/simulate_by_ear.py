"""Can a listener find the anti-tone by ear, with no phone and no calibration? Start at `main`.

    python -m noise_cancelling.simulate_by_ear

The listener turns two knobs, the level and the timing of one anti-tone played by both speakers, and keeps
whatever sounds quieter. Nothing is ever measured at the ears. The MacBook microphone only holds the pitch
and how the noise turns against the Mac's clock.

The made-up listener compares the setting with the one before, both ears together, and misjudges each
comparison by `--judge-db` (standard deviation). Under `--floor-db` below the noise they hear no difference:
the room's other sounds, or their hearing, cover it. Meanwhile the noise at the ears creeps by `--creep-deg`
a comparison against what the Mac hears.

Reported for each way: the reduction at the worse of the two ears, median over made-up rooms, and the share of
rooms where both ears gain 6 dB.
"""

from __future__ import annotations

import argparse

import numpy as np

from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room
from noise_cancelling.solve.by_ear_search import KnobSearch

MONO = np.ones((2, 1))  # one signal on both speakers
APART = np.eye(2)  # each speaker by itself: four knobs
WAYS = ("Mac mic only", "perfect knobs", "ear 20", "ear 40", "ear 80", "ear 80, 4 knobs")


def room(frequency_hz: float, case: int, headroom_db: float) -> tuple:
    """The noise and both speakers at the MacBook microphone and at the two ears, and the loudest command."""
    rng = np.random.default_rng((1, case))
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    tone_hz = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])
    seat = np.array(scene.head.center)
    speakers = np.array(scene.speakers)
    sound = sound_at(np.vstack([noise, speakers]), places, scene.head, scene.room, tone_hz)
    sound[:, 0] *= np.linalg.norm(noise - seat)
    sound[:, 1:] *= np.linalg.norm(speakers.mean(axis=0) - seat) / 2.0
    return sound[:, 0], sound[:, 1:], loudest_command(tone_hz, headroom_db)


def left(noise: np.ndarray, paths: np.ndarray, command: np.ndarray) -> np.ndarray:
    """What is left at each ear, as a share of the noise there."""
    return np.abs(noise + paths @ command) / np.abs(noise)


def loudness_db(at_ears: np.ndarray, floor: float) -> float:
    """How loud a tone at the two ears sounds, in dB: each ear's share grows as its level to the power 0.6."""
    return float(20.0 / 0.6 * np.log10(np.sum(np.hypot(at_ears, floor) ** 0.6)))


def search(noise, paths, knobs, step, limit, trials, args, rng) -> tuple[np.ndarray, np.ndarray]:
    """The command `KnobSearch` ends at with the made-up listener, and the noise as it has crept by then."""
    floor = float(np.mean(np.abs(noise))) * 10.0 ** (-args.floor_db / 20.0)
    found = KnobSearch(step, limit, knobs.shape[1])
    noise = noise.copy()
    for _ in range(trials):
        noise = noise * np.exp(1j * np.radians(args.creep_deg) * rng.standard_normal())
        before = loudness_db(np.abs(noise + paths @ knobs @ found.best), floor)
        after = loudness_db(np.abs(noise + paths @ knobs @ found.candidate()), floor)
        found.answer(after + args.judge_db * rng.standard_normal() < before)
    return knobs @ found.best, noise


def one_case(frequency_hz: float, case: int, args) -> list[np.ndarray]:
    """What is left at each ear for each of `WAYS`."""
    sound, speakers, limit = room(frequency_hz, case, args.headroom_db)
    mac_noise, mac_paths, noise, paths = sound[0], speakers[0], sound[1:], speakers[1:]
    at_mac = MONO @ best_commands((mac_paths[None, :] @ MONO), np.array([mac_noise]), limit)
    perfect = MONO @ best_commands(paths @ MONO, noise, limit)
    found = [left(noise, paths, at_mac), left(noise, paths, perfect)]
    step = min(limit, float(abs(mac_noise / np.sum(mac_paths))))  # what would cancel at the Mac: known to the app
    for way, (knobs, trials) in enumerate(((MONO, 20), (MONO, 40), (MONO, 80), (APART, 80))):
        rng = np.random.default_rng((2, case, way))
        command, crept = search(noise, paths, knobs, step, limit, trials, args, rng)
        found.append(left(crept, paths, command))
    return found


def summary(rows: np.ndarray) -> str:
    """`rows`: cases by ears, the share left."""
    worse = -20.0 * np.log10(np.maximum(rows.max(axis=1), 1e-3))
    return f"{np.median(worse):5.1f} ({np.mean(worse >= 6.0):3.0%})"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200, 300])
    parser.add_argument("--cases", type=int, default=200)
    parser.add_argument("--judge-db", type=float, default=1.0)
    parser.add_argument("--floor-db", type=float, default=30.0)
    parser.add_argument("--creep-deg", type=float, default=2.0)
    parser.add_argument("--headroom-db", type=float, default=15.0)
    args = parser.parse_args()
    print("dB at the worse ear, median (share of rooms with 6 dB at both ears); `ear N` is N comparisons")
    print(f"{'Hz':>5}" + "".join(f"{way:>18}" for way in WAYS))
    for frequency in args.frequencies:
        cases = np.array([one_case(frequency, case, args) for case in range(args.cases)])
        print(f"{frequency:>5g}" + "".join(f"{summary(cases[:, way]):>18}" for way in range(len(WAYS))), flush=True)


if __name__ == "__main__":
    main()
