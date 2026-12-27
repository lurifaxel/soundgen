"""How many recorded hums get quieter, by the delay and by how far off the noise is? Plays nothing. Start at `main`.

    python -m noise_cancelling.simulate_airy_reach folder_of_recordings

The filter is the learned one of `simulate_airy`: a microphone 10 cm from the noise, the Mac's own speakers,
20 s of learning with microphones at the ears, then the head 2 cm moved.
"""

from __future__ import annotations

import argparse
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one solve per core, set before numpy loads

from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from noise_cancelling import simulate_airy as airy

DISTANCES_M = (1.0, 2.0, 3.5, 5.0)  # noise to head
DELAYS_MS = (1.0, 3.0, 5.0, 10.0, 20.0, 42.0, 114.0, 192.0)  # the last two measured on this Mac through Python


def one(job: tuple[float, int, list, tuple]) -> np.ndarray:
    """(recording, delay) dB(A) for one distance and room."""
    distance_m, room, noises, delays = job
    airy.LEARNED_M, airy.LEARNED_MS, airy.SPEAKERS = distance_m, delays, ("Mac",)
    return airy.learned_in_room((room, noises))[:, 0]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rooms", type=int, default=4)
    parser.add_argument("--delays", type=float, nargs="+", default=DELAYS_MS, metavar="MS")
    args = parser.parse_args(argv)
    paths = sorted(args.folder.glob("*.mp3")) + sorted(args.folder.glob("*.wav"))
    with ProcessPoolExecutor() as pool:
        noises = list(pool.map(airy.recorded, paths))
        places = product(DISTANCES_M, range(args.rooms))
        jobs = [(distance, room, noises, tuple(args.delays)) for distance, room in places]
        found = np.array(list(pool.map(one, jobs)))
    found = np.median(found.reshape(len(DISTANCES_M), args.rooms, len(paths), len(args.delays)), axis=1)
    print(f"recordings of {len(paths)} with {airy.CLEARLY_DB:g} dB(A) or more (and with {airy.PARTLY_DB:g} or more)")
    print(f"{'noise':>6}" + "".join(f"{ms:>9g} ms" for ms in args.delays))
    for x, distance in enumerate(DISTANCES_M):
        cells = [f"{(v >= airy.CLEARLY_DB).sum()} ({(v >= airy.PARTLY_DB).sum()})" for v in found[x].T]
        print(f"{distance:>4g} m" + "".join(f"{c:>12}" for c in cells))


if __name__ == "__main__":
    main()
