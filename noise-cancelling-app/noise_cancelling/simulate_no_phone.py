"""How much quieter the ears could get with no phone at all: nothing is ever measured there.

    python -m noise_cancelling.simulate_no_phone

The MacBook microphone hears the noise and, in its speaker test, each speaker. The camera says where the ears are.
Everything about the ears has then to be assumed:

- `noise`: the noise at each ear is as at the MacBook microphone, in level and phase.
- `speakers`: each speaker reaches an ear as around a hard-ball head with no room, scaled by how the speaker
  test says the same model is off at the MacBook microphone.

The other columns give one of the two the truth, to show which assumption costs what.
"""

from __future__ import annotations

import argparse

import numpy as np

from noise_cancelling.room.echoes import Room, sound_at
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room, reduction_db

WAYS = ("both assumed", "true speakers", "true noise", "measured")


def reductions(frequency_hz: float, case: int) -> list[float]:
    rng = np.random.default_rng((1, case))
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    tone_hz = frequency_hz * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])
    seat = np.array(scene.head.center)
    speakers = np.array(scene.speakers)
    true = sound_at(np.vstack([noise, speakers]), places, scene.head, scene.room, tone_hz)
    true[:, 0] *= np.linalg.norm(noise - seat)
    true[:, 1:] *= np.linalg.norm(speakers.mean(axis=0) - seat) / 2.0
    model = sound_at(speakers, places, scene.head, Room(echo_time_sec=0.0), tone_hz)
    assumed_paths = model[1:] * (true[0, 1:] / model[0])
    assumed_noise = np.array([true[0, 0], true[0, 0]])
    believed = [(assumed_paths, assumed_noise), (true[1:, 1:], assumed_noise), (assumed_paths, true[1:, 0]),
                (true[1:, 1:], true[1:, 0])]
    limit = loudest_command(tone_hz, scene.headroom_db)
    return [reduction_db(true[1:, 0], true[1:, 1:] @ best_commands(paths, at_ears, limit))
            for paths, at_ears in believed]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[50, 100, 150, 200])
    parser.add_argument("--cases", type=int, default=100)
    args = parser.parse_args()
    print("Median reduction over both ears in dB (share of rooms where the ears got louder)")
    print(f"{'Hz':>5}" + "".join(f"{way:>20}" for way in WAYS))
    for frequency in args.frequencies:
        rows = np.array([reductions(frequency, case) for case in range(args.cases)])
        cells = (f"{np.median(column):.1f} ({np.mean(column < 0):.0%})" for column in rows.T)
        print(f"{frequency:>5g}" + "".join(f"{cell:>20}" for cell in cells), flush=True)


if __name__ == "__main__":
    main()
