"""With no calibration, how often does a hum get fainter at the ears, and how often louder? Start at `main`.

    python -m noise_cancelling.simulate_always_on --runs ear-data/*/2026* --recordings recordings/*/*.mp3

The app knows what cancels at the MacBook microphone and plays `always_on/profile.py`'s guess of what the ears
need against that, times a strength. What the ears really need comes from two places: ears measured in real runs
(one desk, one person), and made-up rooms of other sizes with the noise in another place. Both speakers play the
same. Following is taken to be perfect, so this is the best the guess can do.

For recordings, the same errors are put on their low steady tones, and the change of the whole sound in dB(A) at
the worse ear is reported.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.always_on.decide import in_a_dip
from noise_cancelling.always_on.profile import HIGHEST_HZ, LOWEST_HZ, predicted_knob
from noise_cancelling.listen.hum_check import a_weight, check, stands_out_db
from noise_cancelling.replay_by_ear import mac_paths, measurements
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.simulate_by_ear import loudness_db
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room

STRENGTHS = (1.0, 0.7, 0.5, 0.35)
CALIBRATED = 10.0 ** (-10.0 / 20.0)  # what a measured and followed tone is left at, for comparison
FLOOR = 0.03  # of the tone: under this nothing more is heard
ROOMS = 400
PITCHES = (100.0, 120.0, 150.0)
STANDS_OUT_DB = 6.0
DRAWS = 100  # rooms tried on each recording


def room_needs(hz: float, case: int) -> np.ndarray:
    """What each ear needs, as a factor on the command that cancels at the MacBook microphone."""
    rng = np.random.default_rng((1, case))
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])
    sound = sound_at(np.vstack([noise, scene.speakers]), places, scene.head, scene.room, hz)
    both = sound[:, 1:].sum(axis=1)
    ratio = sound[:, 0] / both
    return ratio[1:] / ratio[0]


def speaker_path(hz: float, case: int) -> complex:
    """Both speakers to the MacBook microphone in a made-up room."""
    rng = np.random.default_rng((1, case))
    scene = random_room(Scene(), rng)
    noise_position(scene, rng)
    return complex(sound_at(np.array(scene.speakers), np.array([MAC_MICROPHONE]), scene.head, scene.room, hz).sum())


def desk_needs(folders: list[Path]) -> list[np.ndarray]:
    """The same from real runs, tones from `LOWEST_HZ` to `HIGHEST_HZ`."""
    found = []
    for folder in folders:
        if not (folder / "report.json").is_file() or not (tones := measurements(folder)):
            continue
        if not (macs := mac_paths(folder, len(tones))):
            continue
        found += [noise * np.sum(macs[i]) / paths.sum(axis=1)
                  for i, (hz, noise, paths) in enumerate(tones) if LOWEST_HZ <= hz <= HIGHEST_HZ]
    return found


def left(needs: np.ndarray, strength: float, hz: float = 150.0) -> np.ndarray:
    """What is left at each ear, as a factor on the tone's amplitude there."""
    return np.abs(1.0 - strength * predicted_knob("stand-in", hz) / needs)


def heard_change_db(at_ears: np.ndarray) -> float:
    """How much louder the tone sounds to the two ears together; negative is fainter."""
    return loudness_db(at_ears, FLOOR) - loudness_db(np.ones(2), FLOOR)


def tone_table(needs: list[np.ndarray]) -> str:
    rows = [f"  {'strength':>10}{'3 dB fainter':>14}{'1 dB louder':>13}{'3 dB louder':>13}{'worst ear +3':>14}"]
    for strength in STRENGTHS:
        ears = np.array([left(n, strength) for n in needs])
        heard = np.array([heard_change_db(e) for e in ears])
        worst = 20.0 * np.log10(ears.max(axis=1))
        rows.append(f"  {strength:>10g}{np.mean(heard <= -3):>14.0%}{np.mean(heard >= 1):>13.0%}"
                    f"{np.mean(heard >= 3):>13.0%}{np.mean(worst >= 3):>14.0%}")
    return "\n".join(rows)


def low_tones(path: Path) -> list[tuple[float, float]]:
    """The pitch and share of the A-weighted sound of each tone the app would take, from 8 s of a recording."""
    noise = desk.load(path)
    noise = np.resize(noise, max(noise.size, 18 * desk.RATE))[10 * desk.RATE : 18 * desk.RATE]
    if np.abs(noise).max() < 1e-5:
        return []
    power = np.abs(np.fft.rfft(noise - noise.mean())) ** 2
    hz = np.fft.rfftfreq(noise.size, 1.0 / desk.RATE)
    weighted = power * a_weight(hz)
    return [(t.frequency_hz, float(weighted[np.abs(hz - t.frequency_hz) <= 1.5].sum() / weighted.sum()))
            for t in check(noise, desk.RATE).tones
            if t.steady and LOWEST_HZ <= t.frequency_hz <= HIGHEST_HZ
            and stands_out_db(noise, t.frequency_hz, desk.RATE) >= STANDS_OUT_DB]


def recording_changes(tones: list[tuple[float, float]], factors: np.ndarray) -> tuple[float, float]:
    """The whole sound at the worse ear in dB(A), and the loudest tone to both ears, as (change, change).

    `factors`: tones by ears, the share of each tone's amplitude left."""
    shares = np.array([share for _, share in tones])
    whole = 1.0 + shares @ (factors**2 - 1.0)
    return float(10.0 * np.log10(max(whole.max(), 1e-3))), heard_change_db(factors[int(np.argmax(shares))])


def recording_table(found: list[list[tuple[float, float]]]) -> str:
    """Every recording that has a tone, in `DRAWS` made-up rooms."""
    needs = {(hz, case): room_needs(hz, case) for tones in found for hz, _ in tones for case in range(DRAWS)}
    ways = [(f"guess x{s:g}", lambda hz, case, s=s: left(needs[hz, case], s, hz)) for s in STRENGTHS]
    ways.append(("calibrated", lambda hz, case: np.full(2, CALIBRATED)))
    rows = [f"  {'':12}{'tone fainter':>13}{'tone louder':>12}{'whole -1 dB':>12}{'whole +1 dB':>12}"]
    for name, way in ways:
        changes = np.array([recording_changes(tones, np.array([way(hz, case) for hz, _ in tones]))
                            for tones in found if tones for case in range(DRAWS)])
        with_tone = sum(bool(t) for t in found) / len(found)
        rows.append(f"  {name:12}{with_tone * np.mean(changes[:, 1] <= -3):>13.0%}"
                    f"{with_tone * np.mean(changes[:, 1] >= 3):>12.0%}"
                    f"{with_tone * np.mean(changes[:, 0] <= -1):>12.0%}"
                    f"{with_tone * np.mean(changes[:, 0] >= 1):>12.0%}")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, nargs="*", default=[])
    parser.add_argument("--recordings", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    if measured := desk_needs(args.runs):
        print(f"{len(measured)} tones at ears measured in real runs\n{tone_table(measured)}")
    for hz in PITCHES:
        print(f"{ROOMS} made-up rooms, {hz:g} Hz\n{tone_table([room_needs(hz, c) for c in range(ROOMS)])}")
        sure = [c for c in range(ROOMS) if not in_a_dip(lambda f, c=c: speaker_path(f, c), hz)]
        print(f"the {len(sure)} of them where the microphone is in no dip\n"
              f"{tone_table([room_needs(hz, c) for c in sure])}")
    if args.recordings:
        with ProcessPoolExecutor() as pool:
            found = list(pool.map(low_tones, args.recordings))
        print(f"{len(found)} recordings, {sum(bool(t) for t in found)} with a tone to take; "
              f"shares are of all recordings\n{recording_table(found)}")


if __name__ == "__main__":
    main()
