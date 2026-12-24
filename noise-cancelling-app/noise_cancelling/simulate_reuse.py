"""Simulate using a saved calibration again after a restart, with the desk changed or not.

The sound system's delay and volume differ after a restart. The speaker test hears both at the
MacBook microphone and the saved speaker paths are corrected by it (`first_run/calibration.py`).
The Mac (speakers and microphone together) or the noise source may also have moved.

    python -m noise_cancelling.simulate_reuse
"""

from __future__ import annotations

import argparse
import cmath
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from noise_cancelling.first_run.calibration import ear_still_fits, speaker_change
from noise_cancelling.first_run.checks import PATH_CHANGE
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room, reduction_db

MOVED_CM = (0.0, 1.0, 2.0, 5.0, 10.0, 30.0)
WHAT = ("Mac", "noise")


def run_room(job: tuple[float, str, float, int]) -> tuple[float, float, float, float]:
    """One room: dB with the saved calibration and with a fresh one, how unlike the two speakers changed, and
    whether the ear check would say the calibration no longer fits (1.0) or not."""
    frequency_hz, what, moved_m, number = job
    rng = np.random.default_rng([1, number])
    scene = random_room(Scene(), rng)
    noise_at = noise_position(scene, rng)
    tone = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    direction = rng.normal(size=3) * (1.0, 1.0, 0.0)
    shift = moved_m * direction / np.linalg.norm(direction)
    mac_shift, noise_shift = (shift, 0.0) if what == "Mac" else (0.0, shift)
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])

    def hear(mac: np.ndarray | float, noise: np.ndarray | float) -> np.ndarray:
        """Rows: MacBook microphone, left ear, right ear. Columns: noise, left and right speaker."""
        here = places.copy()
        here[0] += mac
        sources = np.vstack([noise_at + noise, np.asarray(scene.speakers) + mac])
        sound = sound_at(sources, here, scene.head, scene.room, tone)
        center = np.asarray(scene.head.center)
        sound[:, 0] *= np.linalg.norm(sources[0] - center)
        sound[:, 1:] *= np.linalg.norm(np.mean(scene.speakers, axis=0) - center) / 2.0
        return sound

    def misread(values: np.ndarray) -> np.ndarray:
        wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / math.sqrt(2.0)
        return values * (1.0 + 0.02 * wrong)

    delay = cmath.exp(1j * rng.uniform(-math.pi, math.pi)) * 10.0 ** (rng.uniform(-3.0, 3.0) / 20.0)
    before, after = hear(0.0, 0.0), hear(mac_shift, noise_shift)
    after[:, 1:] *= delay
    limit = loudest_command(tone, scene.headroom_db)

    def cancel(truth: np.ndarray, noise: np.ndarray, paths: np.ndarray) -> np.ndarray:
        """What the speakers add at the ears, aimed by a calibration: noise per unit at the Mac, and ear paths."""
        return truth[1:, 1:] @ best_commands(paths, noise * truth[0, 0], limit)

    def per_ear(truth: np.ndarray, added: np.ndarray) -> np.ndarray:
        return 20.0 * np.log10(np.abs(truth[1:, 0]) / np.abs(truth[1:, 0] + added))

    saved_reference, new_reference = misread(before[0, 1:]), misread(after[0, 1:])
    saved_noise, saved_paths = misread(before[1:, 0] / before[0, 0]), misread(before[1:, 1:])
    ratio, seen = speaker_change(saved_reference, new_reference)
    fresh = cancel(after, misread(after[1:, 0] / after[0, 0]), misread(after[1:, 1:]))
    then = per_ear(before, cancel(before, saved_noise, saved_paths))
    saved = cancel(after, saved_noise, saved_paths * ratio)
    flagged = float(not all(map(ear_still_fits, then, per_ear(after, saved))))
    return reduction_db(after[1:, 0], saved), reduction_db(after[1:, 0], fresh), seen, flagged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 200, 300, 500])
    parser.add_argument("--rooms", type=int, default=100)
    args = parser.parse_args()
    print(f"{'Hz':>5}{'moved':>7}{'cm':>5}{'saved dB':>10}{'fresh dB':>10}{'short':>7}{'over 3 dB':>11}"
          f"{'test flags':>12}{'check flags':>13}{'caught':>8}")
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            for what in WHAT:
                for cm in MOVED_CM:
                    jobs = [(frequency_hz, what, cm / 100.0, n) for n in range(args.rooms)]
                    saved, fresh, seen, check = np.array(list(pool.map(run_room, jobs))).T
                    short = fresh - saved
                    bad, flagged = short > 3.0, check > 0.5
                    caught = f"{np.mean(flagged[bad]):>8.0%}" if bad.any() else f"{'-':>8}"
                    print(f"{frequency_hz:>5.0f}{what:>7}{cm:>5.0f}{np.median(saved):>10.1f}{np.median(fresh):>10.1f}"
                          f"{np.median(short):>7.1f}{np.mean(bad):>11.0%}{np.mean(seen > PATH_CHANGE):>12.0%}"
                          f"{np.mean(flagged):>13.0%}{caught}", flush=True)


if __name__ == "__main__":
    main()
