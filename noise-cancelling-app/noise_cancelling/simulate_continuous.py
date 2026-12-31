"""Would following the noise all the time cancel more of a drifting hum than ear mode does? Start at `compare`.

    python -m noise_cancelling.simulate_continuous recordings/*.mp3

Ear mode corrects its anti-tones every 0.6 s and holds each tone's level as heard in silence.
`solve/continuous_follow.py`, behind `live_cancel.py --ears --continuous`, corrects every 0.1 s, level and pitch too.

Scored as `score_hums`: dB(A) off the whole sound at both ears. Where the desk does not suit continuous following
(its `LOUDEST`), the app's own code falls back to ear mode as today.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.loop_sound import continued
from noise_cancelling.solve.continuous_follow import ContinuousFollower
from noise_cancelling.solve.ear_positions import turn_down_high_tones

RATE = desk.RATE
SECONDS, SETTLE = 60.0, 12.0
# The paths at the speaker test's level against those at an anti-tone's, as on axel's Mac (turns and sizes).
OFF = (1 / (1.09 * np.exp(0.11j)), 1 / 1.18, 1 / (0.93 * np.exp(-0.3j)), 1 / 1.1, np.exp(0.2j) / 1.1)
# How much louder the MacBook hears its speakers than usual, how its paths are off, and the delay assumed for
# the sound's way out (the true one is `desk.OUTPUT_SEC`, 0.03 s).
DESKS = {"ideal": (1.0, (), 0.03, 0.0), "paths off": (1.0, OFF, 0.03, 0.0), "delay off": (1.0, OFF, 0.08, 0.0),
         "mic near noise": (0.3, OFF, 0.03, 0.0), "speakers 3x": (3.0, OFF, 0.03, 0.0),
         "head 4 cm": (1.0, OFF, 0.03, 0.04), "head 8 cm": (1.0, OFF, 0.03, 0.08)}


def follow_continuously(noise: np.ndarray, name: str) -> float:
    """dB(A) quieter at the ears on the desk `name`, with the app's own loop, high tone guard and runaway guard."""
    mac_hears, off, delay_sec, moved_m = DESKS[name]
    args = ear_session.parse_args([])
    settings = desk.Settings(seconds=SECONDS)
    looped = continued(noise, int((SECONDS + 30.0) * RATE), RATE)
    rig = desk.Rig(desk._scaled(looped, settings, args.max_anti_amplitude))
    rig.mac_hears, rig.at_test_level = mac_hears, off
    if not rig.find_tones(desk.LISTEN_SEC, settings.max_tones, settings.floor_db):
        return 0.0
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    kind = type("Assumed", (ContinuousFollower,), {"delay_sec": delay_sec})
    ears = rig.ears(settings.path_error, moved_m=moved_m)
    followers = ear_session.start_following(args, rig, references, ears, kind)
    began = rig.done
    try:
        guard = RunawayGuard(rig, lambda followers: turn_down_high_tones(followers, rig.frequencies, moved_m))
        ear_session.follow(rig, followers, SECONDS - 5.0, guard)
    except Runaway:
        pass
    first = began + int(SETTLE * RATE)
    if rig.done - first < RATE:
        return 0.0
    return float(np.mean([desk.scores(rig.noise[p][first : rig.done], rig.noise[p][first : rig.done]
                                      + rig.anti[p][first : rig.done], 100.0)["whole_a"] for p in desk.EARS]))


def compare(path: Path, desks: list[str]) -> list:
    """Ear mode on the usual desk, then continuous following on each desk."""
    noise = desk.load(path)
    today = desk.run(continued(noise, max(noise.size, 30 * RATE), RATE), desk.Settings(seconds=40.0))["ears"]
    now = float(np.mean([ear["whole_a"] for ear in today.values()])) if today else 0.0
    return [path.stem, round(now, 1), *[round(follow_continuously(noise, name), 1) for name in desks]]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    parser.add_argument("--desks", nargs="+", default=list(DESKS), choices=list(DESKS))
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(partial(compare, desks=args.desks), args.recordings))
    print(" | ".join(["recording", "ear mode today", *args.desks]))
    for row in rows:
        print(" | ".join(str(value) for value in row))
    values = np.array([row[1:] for row in rows], dtype=float)
    for label, found in (("mean", values.mean(axis=0).round(2)), ("at least 1 dB", (values >= 1).sum(axis=0)),
                         ("at least 3 dB", (values >= 3).sum(axis=0))):
        print(" | ".join([label, *[str(value) for value in found]]))


if __name__ == "__main__":
    main()
