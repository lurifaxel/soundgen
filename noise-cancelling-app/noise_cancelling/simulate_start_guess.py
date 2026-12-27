"""What would let the app fade more hums with no calibration? Start at `main`.

    python -m noise_cancelling.simulate_start_guess --runs ear-data/*/2026* --recordings recordings/*/*.mp3

The errors the always-on guess makes are those of `simulate_always_on.py`: made-up rooms, and the desk. On the
low tones of recorded home sounds this compares ways of getting more out of the same guess: more strength, one or
a few answers from the listener, telling from the Mac's own microphone where the guess is good, a wider band of
pitches, and taking what was learnt at one hum to another pitch or a later hum. Following is taken to be perfect.

The listener is made up: they notice `NOTICES_DB` of loudness, no less.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from noise_cancelling import simulate_always_on as on
from noise_cancelling.listen.hum_check import check, stands_out_db
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room
from noise_cancelling.solve.start_guess import start_guess

NOTICES_DB = 1.5
CASES = 100
WIDE_HZ = (90.0, 250.0)
CANDIDATES = (0.0, 90.0, -90.0, 180.0)  # degrees from the guess, tried in this order, each at full strength
NEIGHBOURS = tuple(2.0 ** (step / 12.0) for step in (-4, -2, 0, 2, 4))


def room(case: int, noise_draw: int = 1):
    rng = np.random.default_rng((1, case))
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    if noise_draw != 1:  # the same room and desk, the noise from somewhere else
        noise = noise_position(scene, np.random.default_rng((noise_draw, case)))
    return scene, noise


def needs(hz: float, case: int, noise_draw: int = 1) -> np.ndarray:
    """What each ear needs, as a factor on the command that cancels at the MacBook microphone."""
    scene, noise = room(case, noise_draw)
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])
    sound = sound_at(np.vstack([noise, scene.speakers]), places, scene.head, scene.room, hz)
    ratio = sound[:, 0] / sound[:, 1:].sum(axis=1)
    return ratio[1:] / ratio[0]


def seen_at_mac(hz: float, case: int) -> list[float]:
    """What short test tones around `hz` tell the Mac: nothing here needs the ears or the noise."""
    scene, _ = room(case)
    paths = np.array([sound_at(np.array(scene.speakers), np.array([MAC_MICROPHONE]), scene.head, scene.room,
                               hz * ratio)[0] for ratio in NEIGHBOURS])
    both = paths.sum(axis=1)
    level = 20.0 * np.log10(np.abs(both))
    turns = np.angle(both[1:] / both[:-1])
    apart = 20.0 * np.log10(np.abs(paths[2]).max() / np.abs(paths[2]).min())
    return [float(np.std(level)), float(level[2] - np.median(level)), float(np.std(turns)), float(apart)]


def knob(hz: float) -> complex:
    return start_guess(hz, "general")


def left(need: np.ndarray, command: complex) -> np.ndarray:
    return np.abs(1.0 - command / need)


def heard(at_ears: np.ndarray) -> float:
    return on.heard_change_db(at_ears)


def passive(strength: float):
    return lambda hz, need: left(need, strength * knob(hz))


def asked_once(hz: float, need: np.ndarray) -> np.ndarray:
    """Half strength, then "quieter?": yes goes to full, "worse" switches that pitch off."""
    at = left(need, 0.5 * knob(hz))
    if heard(at) <= -NOTICES_DB:
        full = left(need, knob(hz))
        return full if heard(full) <= heard(at) else at
    return np.ones(2) if heard(at) >= NOTICES_DB else at


def tries(count: int):
    """Up to `count` settings are played in turn; the first heard to be quieter stays, else the guess at half."""
    def way(hz: float, need: np.ndarray) -> np.ndarray:
        for degrees in CANDIDATES[:count]:
            at = left(need, knob(hz) * np.exp(1j * np.radians(degrees)))
            if heard(at) <= -NOTICES_DB:
                return at
        return np.ones(2)
    return way


def tries_softly(hz: float, need: np.ndarray) -> np.ndarray:
    """As always-on does it: the settings at half strength, and the one heard to be quieter then in full."""
    for degrees in CANDIDATES:
        turned = knob(hz) * np.exp(1j * np.radians(degrees))
        soft = left(need, 0.5 * turned)
        if heard(soft) <= -NOTICES_DB:
            full = left(need, turned)
            return full if heard(full) <= heard(soft) else soft
    return np.ones(2)


def what_holds_back(path: Path) -> str:
    """The first of these that is true of a recording, on the 8 s that `simulate_always_on.low_tones` reads."""
    noise = on.desk.load(path)
    noise = np.resize(noise, max(noise.size, 18 * on.desk.RATE))[10 * on.desk.RATE : 18 * on.desk.RATE]
    if np.abs(noise).max() < 1e-5:
        return "no tone at all, only rush or other sound"
    tones = check(noise, on.desk.RATE).tones
    clear = [t.frequency_hz for t in tones
             if t.steady and stands_out_db(noise, t.frequency_hz, on.desk.RATE) >= on.STANDS_OUT_DB]
    for name, low, high in (("a clear steady tone at 90 to 160 Hz", 90.0, 160.0),
                            ("only above that, up to 250 Hz", 160.0, 250.0),
                            ("only higher than 250 Hz", 250.0, 1e9), ("only lower than 90 Hz", 0.0, 90.0)):
        if any(low <= hz <= high for hz in clear):
            return name
    if any(t.steady for t in tones):
        return "a steady tone, but buried in the other sound"
    return "tones that wander or come and go" if tones else "no tone at all, only rush or other sound"


def low_tones(path: Path) -> list[tuple[float, float]]:
    on.LOWEST_HZ, on.HIGHEST_HZ = WIDE_HZ
    return on.low_tones(path)


def table(found, ways, lowest=90.0, highest=160.0) -> None:
    """Per 100 recordings: the loudest tone taken 3 dB fainter or louder, and the whole sound 1 dB(A) quieter."""
    print(f"  {'':34}{'fainter':>9}{'louder':>8}{'whole -1':>9}{'whole +1':>9}")
    taken = [[(hz, share) for hz, share in tones if lowest <= hz <= highest] for tones in found]
    for name, way in ways:
        changes = []
        for tones in taken:
            for case in range(CASES) if tones else ():
                factors = np.array([way(hz, need_of(hz, case)) for hz, _ in tones])
                changes.append(on.recording_changes(tones, factors))
        changes = np.array(changes) if changes else np.zeros((1, 2))
        share = sum(bool(t) for t in taken) / len(found)
        print(f"  {name:34}{100 * share * np.mean(changes[:, 1] <= -3):>9.0f}"
              f"{100 * share * np.mean(changes[:, 1] >= 3):>8.0f}{100 * share * np.mean(changes[:, 0] <= -1):>9.0f}"
              f"{100 * share * np.mean(changes[:, 0] >= 1):>9.0f}")


_needs: dict = {}


def need_of(hz: float, case: int) -> np.ndarray:
    if (hz, case) not in _needs:
        _needs[hz, case] = needs(hz, case)
    return _needs[hz, case]


def told_apart() -> None:
    """Can the Mac tell where the guess is good? A linear score fitted on half the rooms, tried on the other."""
    rows, good = [], []
    for hz in on.PITCHES:
        for case in range(on.ROOMS):
            rows.append([1.0, hz / 100.0, *seen_at_mac(hz, case)])
            good.append(float(heard(left(need_of(hz, case), knob(hz))) <= -3))
    rows, good = np.array(rows), np.array(good)
    half = np.arange(len(good)) % 2 == 0
    weights = np.linalg.lstsq(rows[half], good[half], rcond=None)[0]
    score = rows[~half] @ weights
    print(f"the guess is 3 dB fainter in {100 * good[~half].mean():.0f} of 100 rooms and pitches")
    for share in (0.25, 0.5):
        best = good[~half][np.argsort(score)[::-1][: int(share * score.size)]]
        print(f"  in {100 * best.mean():.0f} of 100 of the {share:.0%} that the Mac rates highest")


def elsewhere() -> None:
    """What a listener found at one hum, used at another: how often 3 dB fainter."""
    ways = {"the guess": lambda case, hz, draw: knob(hz),
            "found at 100 Hz, same hum": lambda case, hz, draw: need_of(100.0, case).mean(),
            "as a correction of the guess": lambda case, hz, draw: knob(hz) * need_of(100.0, case).mean() / knob(100.0)}
    for draw, where in ((1, "another pitch of the same hum"), (2, "a later hum from another place")):
        print(where)
        for name, way in ways.items():
            for hz in (120.0, 150.0) if draw == 1 else (100.0,):
                got = [heard(left(needs(hz, case, draw), way(case, hz, draw))) for case in range(on.ROOMS)]
                print(f"  {name:34}{hz:4.0f} Hz: fainter {100 * np.mean(np.array(got) <= -3):3.0f}, "
                      f"louder {100 * np.mean(np.array(got) >= 3):3.0f}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, nargs="*", default=[])
    parser.add_argument("--recordings", type=Path, nargs="+", required=True)
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        found = list(pool.map(low_tones, args.recordings))
        held = Counter(pool.map(what_holds_back, args.recordings))
    print("per 100 recordings, the first that is true of each:")
    for name, count in held.most_common():
        print(f"  {100 * count / len(args.recordings):3.0f}  {name}")
    ways = [("passive, half strength (today)", passive(0.5)), ("passive, full strength", passive(1.0)),
            ("asked once: quieter?", asked_once), ("up to 2 settings tried", tries(2)),
            ("up to 4 settings tried", tries(4)), ("the same at half strength first", tries_softly),
            ("measured and followed (ceiling)", lambda hz, need: np.full(2, on.CALIBRATED))]
    print(f"of 100 recordings ({len(found)} in all), 90 to 160 Hz")
    table(found, ways)
    print("the same, up to 250 Hz")
    table(found, ways, *WIDE_HZ)
    told_apart()
    elsewhere()
    if measured := on.desk_needs(args.runs):
        print(f"at axel's desk, {len(measured)} tones: 3 dB fainter / 3 dB louder")
        for name, way in ways[:-1]:
            got = np.array([heard(way(150.0, need)) for need in measured])
            print(f"  {name:34}{100 * np.mean(got <= -3):>5.0f}{100 * np.mean(got >= 3):>5.0f}")


if __name__ == "__main__":
    main()
