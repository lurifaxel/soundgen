"""What would other devices add, as speakers beside the MacBook's own two? Start at `main`.

    python -m noise_cancelling.simulate_devices

In each made-up room with one steady tone, both ears are measured once with a phone, and the speakers are
aimed at both ears as live mode aims them. The head then stays, or moves a few centimetres. Scored is the
worse ear. The setups add to the Mac's two speakers:

- jbl: one Bluetooth speaker beside the right ear
- mac2: a second MacBook's two speakers, behind and to the left of the head
- phones: a phone 12 cm from each ear, which can play only `PHONE_REACH` times as loud as the noise there

A device with a clock of its own drifts between the measurement and the cancelling: all its paths turn by the
same angle (`--turn`). The room is made up (`room/`), so only the differences between setups mean much.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial

import numpy as np

from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import loudest_command
from noise_cancelling.simulate_ears import Scene, moved, noise_position, random_room
from noise_cancelling.simulate_setups import rough
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.steady_follow import LIVE_CAUTION

# Places from the head's centre in metres: x to the right, y to the screen, z up.
JBL = ((0.3, 0.0, -0.15),)
MAC2 = ((-0.48, -0.2, -0.3), (-0.22, -0.2, -0.3))
PHONES = ((-0.21, 0.02, -0.02), (0.21, 0.02, -0.02))
PHONE_REACH = (0.5, 1.0, 2.0)  # not measured: a guess at what a phone's small speaker manages down here
MOVES_CM = (0, 3, 8)


@dataclass(frozen=True)
class Setup:
    extra: tuple = ()
    reach: float = 0.0  # 0: as loud as the Mac; else times the noise at the ear
    mac: bool = True  # the Mac's own speakers play too


def setups() -> dict[str, Setup]:
    found = {"Mac alone": Setup(), "Mac + jbl": Setup(JBL), "Mac + mac2": Setup(MAC2),
             "Mac + jbl + mac2": Setup(JBL + MAC2), "mac2 alone": Setup(MAC2, mac=False)}
    for reach in PHONE_REACH:
        found[f"Mac + phones x{reach:g}"] = Setup(PHONES, reach)
    found["phones alone x2"] = Setup(PHONES, 2.0, mac=False)
    return found


def paths_to_ears(scene: Scene, speakers: np.ndarray, head: Head, frequency_hz: float) -> np.ndarray:
    """(ear, speaker) sound at each ear per unit of command, on the scale of `loudest_command`."""
    sound = sound_at(speakers, head.ears(), head, scene.room, frequency_hz)
    mac_m = np.linalg.norm(np.mean(scene.speakers, axis=0) - np.asarray(scene.head.center))
    return sound * mac_m / 2.0


def limits(setup: Setup, noise: np.ndarray, paths: np.ndarray, limit: float) -> np.ndarray:
    """The loudest command for each speaker: a phone's is set by what it manages at the ear beside it."""
    found = np.full(paths.shape[1], limit)
    if setup.reach:
        first = paths.shape[1] - len(setup.extra)
        for i in range(first, paths.shape[1]):
            ear = (i - first) % 2
            found[i] = min(limit, setup.reach * abs(noise[ear]) / abs(paths[ear, i]))
    return found


EVERY = (*Scene().speakers, *(tuple(np.add(Scene().head.center, p)) for p in JBL + MAC2 + PHONES))


def columns(setup: Setup) -> list[int]:
    """Which of `EVERY` the setup plays: the Mac's two first."""
    every = JBL + MAC2 + PHONES
    return ([0, 1] if setup.mac else []) + [2 + every.index(p) for p in setup.extra]


def room_sound(number: int, frequency_hz: float) -> tuple[Scene, list[tuple[np.ndarray, np.ndarray]]]:
    """The room, and the noise and every speaker's paths at the ears: as measured, then after each move."""
    rng = np.random.default_rng([6, number, int(frequency_hz)])
    scene = random_room(Scene(), rng)
    noise_at = noise_position(scene, rng)
    frequency = frequency_hz * rng.uniform(0.97, 1.03)
    head = scene.head
    noise_distance = np.linalg.norm(noise_at - np.asarray(head.center))
    heads = [head] + [moved(head, m / 100.0, np.random.default_rng([7, number, i])) for i, m in enumerate(MOVES_CM)]
    heard = [(sound_at(noise_at, h.ears(), h, scene.room, frequency)[:, 0] * noise_distance,
              paths_to_ears(scene, np.array(EVERY), h, frequency)) for h in heads]
    return scene, heard


def one_room(number: int, frequency_hz: float, turn_deg: float, reading: float) -> np.ndarray:
    """(setup, move) worse-ear decibels."""
    scene, ((noise, every), *later) = room_sound(number, frequency_hz)
    found = np.zeros((len(setups()), len(MOVES_CM)))
    for s, setup in enumerate(setups().values()):
        rng = np.random.default_rng([8, number, int(frequency_hz)])  # the same errors for every setup
        chosen = columns(setup)
        paths = every[:, chosen]
        each = limits(setup, noise, paths, loudest_command(frequency_hz, scene.headroom_db))
        wrong_noise, wrong = rough(noise, reading, rng), rough(every, reading, rng)[:, chosen]
        ears = [EarResponse(wrong_noise[i], wrong[i] * each) for i in (0, 1)]
        commands = aim(ears, 1.0, 1.0, LIVE_CAUTION) * each
        turn = np.ones(len(chosen), dtype=complex)
        if setup.extra:
            turn[len(chosen) - len(setup.extra):] = np.exp(1j * np.radians(turn_deg) * rng.choice((-1.0, 1.0)))
        for m, (now_noise, now_paths) in enumerate(later):
            left = now_noise + (now_paths[:, chosen] * turn) @ commands
            gained = -20.0 * np.log10(np.maximum(np.abs(left) / np.abs(now_noise), 1e-3))
            found[s, m] = gained.min()
    return found


def table(found: np.ndarray) -> str:
    """`found` is (room, setup, move)."""
    lines = [f"{'':<22}" + "".join(f"{f'moved {m} cm':>24}" for m in MOVES_CM),
             f"{'':<22}" + "".join(f"{'dB / gain / 10 dB+':>24}" for _ in MOVES_CM)]
    for s, name in enumerate(setups()):
        cells = []
        for m in range(len(MOVES_CM)):
            here = found[:, s, m]
            gain = np.median(here - found[:, 0, m])  # over Mac alone, room by room
            cells.append(f"{np.median(here):>8.1f} {gain:>+6.1f} {np.mean(here >= 10):>6.0%}")
        lines.append(f"{name:<22}" + "".join(f"{c:>24}" for c in cells))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[150, 300, 450])
    parser.add_argument("--rooms", type=int, default=200)
    parser.add_argument("--turn", type=float, nargs="+", default=[0, 10, 30], help="degrees an own clock drifts")
    parser.add_argument("--reading", type=float, default=0.04, help="share each measured path and noise is off by")
    args = parser.parse_args()
    print("worse ear, median dB; gain over the Mac alone; share of rooms with 10 dB or more")
    with ProcessPoolExecutor() as pool:
        for turn in args.turn:
            for frequency_hz in args.frequencies:
                job = partial(one_room, frequency_hz=frequency_hz, turn_deg=turn, reading=args.reading)
                found = np.array(list(pool.map(job, range(args.rooms))))
                print(f"\n{frequency_hz:g} Hz, own clocks off by {turn:g} degrees\n{table(found)}", flush=True)


if __name__ == "__main__":
    main()
