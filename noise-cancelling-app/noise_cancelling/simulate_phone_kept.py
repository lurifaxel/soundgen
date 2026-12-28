"""How long does a setting measured by the phone beside the head hold for always-on? Start at `main`.

    python -m noise_cancelling.simulate_phone_kept      # about half an hour on one core

The phone lies 20 cm to the side of an ear, and the setting that cancels there, at 0.7 strength, is kept as so many
times what would cancel at the Mac (`always_on/saved.py`). Later the head or the Mac has moved, or the pitch is a
little off. Made-up rooms. The change at the two ears and at the phone's spot, against the desk guess.
"""

from __future__ import annotations

from functools import cache

import numpy as np

from noise_cancelling import simulate_always_on as on
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.simulate_ears import moved
from noise_cancelling.solve.start_guess import start_guess

ROOMS = 100
STRENGTH = 0.7  # as `live_ears_beside.py`
BESIDE = np.array([-0.2, 0.0, 0.0])  # from the left ear
ERROR = 0.05  # of each measured level and path


@cache
def room(case: int):
    rng = np.random.default_rng((1, case))
    scene = on.random_room(on.Scene(), rng)
    return scene, on.noise_position(scene, rng)


def heard(case: int, hz: float, head_cm: float, mac_cm: float):
    """Noise and speakers at: the Mac, the left ear, the right ear, the phone's spot (which does not move)."""
    scene, noise = room(case)
    rng = np.random.default_rng((5, case))
    head = moved(scene.head, head_cm / 100.0, rng)
    way = rng.uniform(0, 2 * np.pi)
    shift = mac_cm / 100.0 * np.array([np.cos(way), np.sin(way), 0.0])
    places = np.vstack([on.MAC_MICROPHONE + shift, head.ears(), scene.head.ears()[0] + BESIDE])
    sound = sound_at(np.vstack([noise, np.array(scene.speakers) + shift]), places, head, scene.room, hz)
    return sound[:, 0], sound[:, 1:]


def kept(case: int, hz: float) -> tuple[np.ndarray, complex]:
    """What beside saves, per speaker, and how the Mac heard its two speakers then, one against the other."""
    rng = np.random.default_rng((6, case))
    noise, paths = heard(case, hz, 0.0, 0.0)

    def measured(value):
        return value * (1 + ERROR / np.sqrt(2) * (rng.standard_normal(np.shape(value))
                                                  + 1j * rng.standard_normal(np.shape(value))))

    spot, mac = measured(paths[3]), measured(paths[0])
    command = -STRENGTH * measured(noise[3]) * np.conj(spot) / np.sum(np.abs(spot) ** 2)
    return command / (-measured(noise[0]) / mac.sum()), complex(mac[0] / mac[1])


def change(case: int, hz: float, times: np.ndarray, head_cm: float, mac_cm: float) -> tuple[float, float]:
    """The change at the ears and at the phone's spot when `times` is played now."""
    noise, paths = heard(case, hz, head_cm, mac_cm)
    command = times * (-noise[0] / paths[0].sum())
    left = np.abs((noise + paths @ command) / noise)
    return on.heard_change_db(left[1:3]), float(20 * np.log10(max(left[3], 0.03)))


def row(name: str, hz: float, off_hz: float = 0.0, head_cm: float = 0.0, mac_cm: float = 0.0) -> str:
    ears, spot, guessed, turned = [], [], [], []
    for case in range(ROOMS):
        times, ratio = kept(case, hz)
        for found, setting in ((ears, times), (guessed, np.full(2, start_guess(hz + off_hz, "MacBookPro18,3")))):
            at_ears, at_spot = change(case, hz + off_hz, setting, head_cm, mac_cm)
            found.append(at_ears)
            if setting is times:
                spot.append(at_spot)
        now = heard(case, hz + off_hz, head_cm, mac_cm)[1][0]
        turned.append(abs(np.degrees(np.angle(now[0] / now[1] / ratio))))
    cells = [f"{np.median(found):+6.1f} {np.mean(np.array(found) >= 1):5.0%}" for found in (ears, guessed)]
    return (f"{name:22} {hz:4.0f} | {cells[0]} | {cells[1]} | {np.median(spot):+6.1f} | "
            f"{np.median(turned):4.0f} {np.percentile(turned, 90):4.0f}")


def main() -> None:
    print("median dB at the ears, share 1 dB louder or more; dB at the phone's spot; how far the Mac's two speaker")
    print("paths have turned against each other since, degrees (median, 9 in 10)")
    print(f"{'since it was measured':27} |   kept      |   guess      | spot   | turned")
    for hz in (100.0, 150.0):
        print(row("nothing", hz))
        for cm in (3, 10):
            print(row(f"head moved {cm} cm", hz, head_cm=cm))
        for cm in (1, 3, 10):
            print(row(f"Mac moved {cm} cm", hz, mac_cm=cm))
        for off in (0.5, 2, 5, 10, 20):
            print(row(f"pitch {off:g} Hz higher", hz, off_hz=off))


if __name__ == "__main__":
    main()
