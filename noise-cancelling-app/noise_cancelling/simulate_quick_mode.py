"""Simulate the quick mode: a saved speaker calibration and the phone as a live microphone near one ear.

The noise is a new hum, never measured. Only the phone, about 10 cm from the left ear, hears it live.
`main` prints decibels gained at each ear. Steady tones; the clocks and the follower are not modelled.

    python -m noise_cancelling.simulate_quick_mode
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, hear, moved, noise_position, random_room

OFF_EAR = np.array([-0.07, 0.07, 0.0])  # 10 cm out from the left ear and forward
# head moved since the calibration (cm), phone off its calibrated spot (cm), error of the saved paths
CASES = ((0, 0, 0.0), (2, 1, 0.05), (5, 3, 0.1))


def main() -> None:
    for head_cm, phone_cm, error in CASES:
        print(f"\nhead moved {head_cm} cm, phone {phone_cm} cm off, saved speaker paths off by {error:.0%}")
        for freq in (100, 150, 200, 300):
            for name, (median, low, louder) in run(freq, head_cm, phone_cm, error).items():
                print(f"{freq:4} Hz  {name:18} left {median[0]:5.1f} right {median[1]:5.1f} dB | worst tenth "
                      f"{low[0]:5.1f} {low[1]:5.1f} | louder {louder[0]:.0%} {louder[1]:.0%}")
    print("\nsaved ear paths from another pitch, head moved 2 cm (aim at the ears)")
    for stale in (0.5, 2, 5, 20):
        for freq in (100, 150):
            median, _, louder = run(freq, 2, 1, 0.05, stale_hz=stale)["aim at the ears"]
            print(f"{freq:4} Hz  {stale:4} Hz off  left {median[0]:5.1f} right {median[1]:5.1f} dB | "
                  f"louder {louder[0]:.0%} {louder[1]:.0%}")


def run(freq: float, head_cm: float, phone_cm: float, error: float, cases: int = 300, seed: int = 1,
        stale_hz: float = 0.0) -> dict:
    """Median, worst tenth and share of rooms made louder, per ear, for each way of aiming."""
    rng = np.random.default_rng(seed)
    base = Scene()
    spot = np.asarray(base.head.ears()[0]) + OFF_EAR
    out = {name: [] for name in ("silence the phone", "aim at the ears", "full calibration")}
    for _ in range(cases):
        room = replace(random_room(base, rng), phone=tuple(spot))
        noise = noise_position(room, rng)
        frequency = freq * 2 ** rng.uniform(-1 / 12, 1 / 12)
        saved = hear(room, noise, room.head, frequency + stale_hz)  # the speaker calibration, from earlier
        shift = rng.normal(size=3)
        shift *= phone_cm / 100 / np.linalg.norm(shift)
        now = hear(replace(room, phone=tuple(spot + shift)), noise, moved(room.head, head_cm / 100, rng), frequency)
        heard = now.noise_at_phone[0] * _off(rng, (), 0.01)
        limit = loudest_command(frequency, base.headroom_db)
        commands = {
            "silence the phone": best_commands(saved.phone_paths * _off(rng, (1, 2), error), np.array([heard]), limit),
            "aim at the ears": best_commands(saved.ear_paths * _off(rng, (2, 2), error), np.array([heard] * 2), limit),
            "full calibration": best_commands(now.ear_paths * _off(rng, (2, 2), error),
                                              now.noise_at_ears * _off(rng, (2,), 0.01), limit),
        }
        for name, command in commands.items():
            anti = now.ear_paths @ command
            out[name].append([_db(now.noise_at_ears[i], anti[i]) for i in (0, 1)])
    return {name: (np.median(v, 0), np.percentile(v, 10, 0), np.mean(np.array(v) < 0, 0)) for name, v in out.items()}


def _db(noise: complex, anti: complex) -> float:
    return float(np.clip(-20 * np.log10(abs(noise + anti) / abs(noise) + 1e-9), -40, 40))


def _off(rng: np.random.Generator, shape: tuple, share: float) -> np.ndarray:
    """A reading error: 1 plus noise of this share."""
    return 1 + share * (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / 2 ** 0.5


if __name__ == "__main__":
    main()
