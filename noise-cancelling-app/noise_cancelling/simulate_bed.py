"""A Mac on a bedside table and a head on a pillow: what do steady tones lose at the ears? Start at `main`.

    python -m noise_cancelling.simulate_bed

The Mac stands 40 to 80 cm to one side of the head. Each pitch is run in made-up bedrooms (`room/`: a ball for
a head, echoes off six walls), with a steady noise at least a metre away. Each ear that counts is measured once
with the phone held off it, and the anti-tones are worked out by the app's own `solve/ear_aim.aim`, held back as
in live mode. The speakers' limit follows the measured speaker map.

Poses: on the back, both ears count, and the worse one is given. On the side, only the upper ear counts: the
other is in the pillow. Then the head shifts, or rolls over, while the anti-tones stay as they were.

Speakers: the Mac's two, or those and one ordinary speaker on the other side of the head. A volume limit holds
each speaker's anti-tone at each ear to `CAP` times the noise measured there, and what arrives of all of them
together to `TOGETHER` times it.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np

from noise_cancelling import speaker_map
from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.head import HEAD_RADIUS, Head
from noise_cancelling.simulate_ears import Scene, noise_position, random_room
from noise_cancelling.simulate_phone_sweep import outside_head
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.steady_follow import LIVE_CAUTION

POSES = {"back": np.array([1.0, 0.0, 0.0]), "side": np.array([0.0, 0.0, 1.0])}  # from the middle to an ear
COUNTED = {"back": (0, 1), "side": (1,)}  # which ears: on the side, the upper one
MOVES_CM = (0, 5, 10, 20)
SPEAKERS = ("mac", "mac + 1")
CAP = 2.0  # each speaker's anti-tone at an ear, at most this times the noise there,
TOGETHER = 1.2  # and all of them as they arrive
HEADROOM_DB = 15.0  # where the speakers are at their best, how far above the noise one can play from 55 cm
REFERENCE_M = 0.55
OFF_EAR_M, HOLD_M = 0.03, 0.01
PILLOW = (1.2, 2.9, 0.65)


def ears(pose: str, center: np.ndarray) -> np.ndarray:
    return center + HEAD_RADIUS * np.array([-POSES[pose], POSES[pose]])


def bedside(rng: np.random.Generator, side: float) -> np.ndarray:
    """A place 40 to 80 cm to one side of the head, a little above it."""
    return np.array(PILLOW) + (side * rng.uniform(0.4, 0.8), rng.uniform(-0.15, 0.15), rng.uniform(0.05, 0.25))


def one_case(case: int, frequency_hz: float, args: argparse.Namespace) -> dict:
    rng = np.random.default_rng((args.seed, case))
    echo = Room((3.4, 3.6, 2.4), echo_time_sec=(0.25, 0.35, 0.5)[case % 3], max_bounces=args.bounces)
    scene = random_room(Scene(room=echo, head=Head(PILLOW)), rng)
    noise = noise_position(scene, rng)
    tone_hz = frequency_hz * rng.uniform(0.97, 1.03)
    mac, other = bedside(rng, 1.0), bedside(rng, -1.0)
    sources = np.array([noise, mac + (0, -0.13, 0), mac + (0, 0.13, 0), other])
    seat = np.array(PILLOW)
    response = speaker_map.rolloff(speaker_map.MEASURED, np.array([tone_hz]), "phone")[0]
    limit = 10.0 ** (args.headroom_db / 20.0) * response

    def field(center: np.ndarray, points: np.ndarray) -> np.ndarray:
        """At each point: the noise, the Mac's two speakers and the other one."""
        sound = sound_at(sources, points, Head(tuple(center)), scene.room, tone_hz)
        sound[:, 0] *= np.linalg.norm(noise - seat)
        sound[:, 1:] *= REFERENCE_M / 2.0
        return sound

    def misread(values: np.ndarray) -> np.ndarray:
        wrong = (rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)) / np.sqrt(2.0)
        return values * (1.0 + args.reading * wrong)

    measured = {}
    for pose in POSES:
        outwards = np.array([-POSES[pose], POSES[pose]])
        phone = ears(pose, seat) + OFF_EAR_M * outwards + rng.normal(scale=HOLD_M, size=(2, 3))
        measured[pose] = misread(field(seat, outside_head(phone, seat)))

    direction = rng.normal(size=3) * (1.0, 1.0, 1.0 / 3.0)  # along the pillow more than up or down
    direction /= np.linalg.norm(direction)
    shifted = [seat + direction * cm / 100.0 for cm in MOVES_CM]
    true = {pose: [field(center, ears(pose, center)) for center in shifted] for pose in POSES}
    at_mic = [field(center, mac[None])[0] for center in shifted]  # the Mac's own microphone

    return score(measured, true, at_mic, limit, args.cap)


def score(measured: dict, true: dict, at_mic: list[np.ndarray], limit: float, most: float) -> dict:
    """Each pose and set of speakers, with and without the volume limit."""
    out: dict = {}
    for pose in POSES:
        for count, speakers in zip((2, 3), SPEAKERS, strict=True):
            out.update(one_setup(measured, true, at_mic, limit, most, pose, count, speakers))
    return out


def one_setup(measured: dict, true: dict, at_mic: list[np.ndarray], limit: float, most: float, pose: str,
              count: int, speakers: str) -> dict:
    """One pose with the first `count` speakers: an aim without the volume limit, and one with it."""
    free, level = commands(measured[pose], pose, count, limit, None)
    played = commands(measured[pose], pose, count, limit, most)[0]
    rolled = "side" if pose == "back" else "back"  # rolled onto the side, or back, on the old aim
    return {
        (pose, speakers, "free"): [float(gains(at, pose, free).min()) for at in true[pose]],
        (pose, speakers, "limited"): [float(gains(at, pose, played).min()) for at in true[pose]],
        (pose, speakers, "level"): level,
        (pose, speakers, "rolled"): float(gains(true[rolled][0], rolled, free).min()),
        (pose, speakers, "loudest"): loudest(true[pose], pose, played),
        (pose, "hum alone"): loudest(true[pose], pose, 0 * played),
        (pose, speakers, "mic"): mic_changes(at_mic, played),
    }


def commands(measured: np.ndarray, pose: str, count: int, limit: float, cap: float | None) -> tuple[np.ndarray, float]:
    """What each speaker plays, and the loudest one speaker alone is at an ear, against the noise there."""
    heard = measured[list(COUNTED[pose]), : 1 + count]
    out = np.zeros(3, dtype=complex)
    out[:count] = aim([EarResponse(row[0], row[1:]) for row in heard], 1.0, limit, LIVE_CAUTION)
    at_ears = heard[:, 1:] * out[:count] / heard[:, :1]
    level = float(np.abs(at_ears).max())
    if cap is not None:
        out *= min(1.0, cap / level, TOGETHER / float(np.abs(at_ears.sum(axis=1)).max()))
    return out, level


def gains(true: np.ndarray, pose: str, played: np.ndarray) -> np.ndarray:
    """Decibels quieter at each ear that counts."""
    rows = true[list(COUNTED[pose])]
    left = np.abs(rows[:, 0] + rows[:, 1:] @ played) / np.abs(rows[:, 0])
    return -20.0 * np.log10(np.maximum(left, 1e-3))


def loudest(shifted: list[np.ndarray], pose: str, played: np.ndarray) -> float:
    """The loudest an ear gets anywhere it shifts to, in dB over the noise where that ear was measured."""
    rows = list(COUNTED[pose])
    before = np.abs(shifted[0][rows, 0])
    return float(max((20.0 * np.log10(np.abs(at[rows, 0] + at[rows, 1:] @ played) / before)).max()
                     for at in shifted))


def mic_changes(at_mic: list[np.ndarray], played: np.ndarray) -> list[float]:
    """How much what the Mac's microphone hears differs when the head shifts, against the noise there."""
    now = [row[0] + row[1:] @ played for row in at_mic]
    return [float(abs(value - now[0]) / abs(at_mic[0][0])) for value in now]


def report(frequency_hz: float, cases: list[dict]) -> None:
    print(f"\n{frequency_hz:g} Hz, {len(cases)} rooms: dB quieter, median (worst quarter), share made louder")
    print(f"{'':22}" + "".join(f"{f'shift {cm} cm':>20}" for cm in MOVES_CM))
    for pose in POSES:
        for speakers in SPEAKERS:
            for name in ("free", "limited"):
                rows = np.array([c[pose, speakers, name] for c in cases])
                cells = [f"{np.median(col):5.1f} ({np.percentile(col, 25):5.1f}) {np.mean(col < 0):3.0%}"
                         for col in rows.T]
                print(f"{pose + ', ' + speakers + ', ' + name:22}" + "".join(f"{c:>20}" for c in cells))
    for pose in POSES:
        for speakers in SPEAKERS:
            rolled = np.array([c[pose, speakers, "rolled"] for c in cases])
            level = 20 * np.log10([c[pose, speakers, "level"] for c in cases])
            mic = np.median([c[pose, speakers, "mic"] for c in cases], axis=0)
            print(f"{pose}, {speakers}: rolled over {np.median(rolled):.1f} dB (louder in {np.mean(rolled < 0):.0%}, "
                  f"worst tenth {np.percentile(rolled, 10):.1f}); one speaker unlimited reaches "
                  f"{np.median(level):+.1f} dB of the noise (top tenth {np.percentile(level, 90):+.1f}); Mac mic "
                  "changes " + ", ".join(f"{m:.2%}" for m in mic[1:]))
            peak = np.array([c[pose, speakers, "loudest"] for c in cases])
            alone = np.array([c[pose, "hum alone"] for c in cases])
            print(f"    limited, loudest at any shift over the hum as measured: {np.percentile(peak, 99):+.1f} dB "
                  f"in 99 rooms of 100 (the hum alone {np.percentile(alone, 99):+.1f}), worst {peak.max():+.1f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 300, 450])
    parser.add_argument("--cases", type=int, default=120)
    parser.add_argument("--headroom-db", type=float, default=HEADROOM_DB)
    parser.add_argument("--reading", type=float, default=0.04, help="how far off each level and phase read is")
    parser.add_argument("--bounces", type=int, default=10, help="echoes followed")
    parser.add_argument("--cap", type=float, default=CAP, help="the volume limit for one speaker alone")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            report(frequency_hz, list(pool.map(partial(one_case, frequency_hz=frequency_hz, args=args),
                                               range(args.cases))))


if __name__ == "__main__":
    main()
