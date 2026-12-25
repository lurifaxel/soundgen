"""Simulate which buys more for steady tones at the ears: more speakers, or a microphone by each ear.

In each made-up room with one steady noise, the paths are measured once with a phone near each ear, with
errors. Then the head stays or moves, and the ears are judged:

- "mac mic": as today. The speakers keep playing what the measurement said.
- "fixed ear mics": a microphone 5 cm out from each ear stays where it is (as on a headrest) and the
  speakers are corrected until it is as quiet as they can make it, still believing the old paths.
- "worn ear mics": the same 2 cm from each ear, moving with the head (as on glasses).

The noise and the speakers are steady and linear, and following takes as long as it likes.

    python -m noise_cancelling.simulate_setups
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_ears import Scene, moved, noise_position, random_room

FREQUENCIES_HZ = (100.0, 150.0, 200.0, 300.0, 500.0)
MOVES_M = (0.0, 0.02, 0.05)
MICS = ("mac mic", "fixed ear mics", "worn ear mics")
OFF_EAR_M = 0.02  # how far from the ear the phone was held
READING_ERROR = 0.04  # of each measured path and noise, as a share
MAC_ERROR = 0.02  # of the noise as the Mac's microphone follows it
FIXED_MIC_M, WORN_MIC_M = 0.055, 0.02  # out from the ear
# Places from the head's centre: x to the right, y to the screen.
FRONT = ((-0.3, 0.1, 0.0), (0.3, 0.1, 0.0))
BEHIND = ((0.0, -0.3, 0.0),)
REAR = ((-0.3, -0.15, 0.0), (0.3, -0.15, 0.0))
# name: (speakers from the head's centre, or None for the Mac's; also measure 3 cm before and behind)
SETUPS = {
    "Mac's two": (None, False),
    "two beside head": (FRONT, False),
    "three": (FRONT + BEHIND, False),
    "four": (FRONT + REAR, False),
    "four, 4 spots": (FRONT + REAR, True),
}


def outwards(head: Head, distance_m: float) -> np.ndarray:
    """A point that far straight out from each ear."""
    ears = head.ears()
    out = ears - np.asarray(head.center)
    return ears + distance_m * out / np.linalg.norm(out, axis=1, keepdims=True)


def hear(scene: Scene, noise: np.ndarray, speakers: np.ndarray, places: np.ndarray, head: Head,
         frequency_hz: float) -> tuple[np.ndarray, np.ndarray]:
    """The noise at each place, and each speaker's path to it; 1 is as loud as the noise at the head."""
    sources = np.vstack([noise, speakers])
    sound = sound_at(sources, places, head, scene.room, frequency_hz)
    sound = sound * np.linalg.norm(sources - np.asarray(scene.head.center), axis=1)
    return sound[:, 0], sound[:, 1:]


def rough(values: np.ndarray, share: float, rng: np.random.Generator) -> np.ndarray:
    error = rng.normal(size=values.shape) + 1j * rng.normal(size=values.shape)
    return values * (1.0 + share * error / np.sqrt(2.0))


def aim(paths: np.ndarray, noise: np.ndarray, limit: float) -> np.ndarray:
    """The quietest commands for the measured places, not leaning on differences the errors could make."""
    damping = READING_ERROR * np.median(np.abs(paths)) * np.eye(paths.shape[1])
    return best_commands(np.vstack([paths, damping]), np.concatenate([noise, np.zeros(paths.shape[1])]), limit)


def follow(true_paths: np.ndarray, true_noise: np.ndarray, believed: np.ndarray, limit: float) -> np.ndarray:
    """Where corrections from two ear microphones end up, when the paths are believed to be `believed`.

    Each step changes the commands by the believed paths' answer to what the microphones still hear. That
    settles only if the truth and the belief agree well enough; otherwise the app would stop, and stay silent.
    """
    damping = (READING_ERROR * np.median(np.abs(believed))) ** 2 * np.eye(len(believed))
    undo = believed.conj().T @ np.linalg.inv(believed @ believed.conj().T + damping)
    loop = true_paths @ undo
    if np.any(np.linalg.eigvals(loop).real <= 0.0):
        return np.zeros(believed.shape[1], dtype=complex)
    commands = -undo @ np.linalg.solve(loop, true_noise)
    return commands * min(1.0, limit / np.abs(commands).max())


def ears_db(noise: np.ndarray, paths: np.ndarray, commands: np.ndarray) -> tuple[float, float]:
    """Decibels gained at both ears together, and at the worse ear."""
    left = np.maximum(np.abs(noise + paths @ commands) ** 2, 1e-6 * np.abs(noise) ** 2)
    before = np.abs(noise) ** 2
    return float(10 * np.log10(before.sum() / left.sum())), float(np.min(10 * np.log10(before / left)))


def run_room(job: tuple[int, int]) -> np.ndarray:
    """(setup, microphones, move, together or worse ear) decibels for one room and frequency."""
    number, f = job
    rng = np.random.default_rng([4, number, f])
    scene = random_room(Scene(), rng)
    noise = noise_position(scene, rng)
    frequency = FREQUENCIES_HZ[f] * 2.0 ** rng.uniform(-1 / 6, 1 / 6)
    head = scene.head
    centre = np.asarray(head.center)
    held = head.ears() + OFF_EAR_M * _directions(rng, head)
    after = [head if d == 0.0 else moved(head, d, rng) for d in MOVES_M]
    limit = loudest_command(frequency, scene.headroom_db)
    open_limit = loudest_command(1000.0, scene.headroom_db)  # external speakers: no weak bass
    found = np.zeros((len(SETUPS), len(MICS), len(MOVES_M), 2))
    for s, (offsets, spots) in enumerate(SETUPS.values()):
        speakers = np.array(scene.speakers) if offsets is None else centre + np.array(offsets)
        ceiling = limit if offsets is None else open_limit
        places = held
        if spots:
            places = np.vstack([held + (0.0, 0.03, 0.0), held - (0.0, 0.03, 0.0)])
        d, paths = hear(scene, noise, speakers, places, head, frequency)
        believed_noise, believed = rough(d, READING_ERROR, rng), rough(paths, READING_ERROR, rng)
        room = (scene, noise, speakers, frequency, ceiling)
        found[s] = _judge(room, aim(believed, believed_noise, ceiling), after, rng)
    return found


def _judge(room: tuple, planned: np.ndarray, after: list[Head], rng: np.random.Generator) -> np.ndarray:
    """(microphones, move, together or worse ear) decibels, for speakers first told to play `planned`."""
    scene, noise, speakers, frequency, ceiling = room
    head = scene.head
    found = np.zeros((len(MICS), len(MOVES_M), 2))
    for h, now in enumerate(after):
        ear_noise, ear_paths = hear(scene, noise, speakers, now.ears(), now, frequency)
        commands = [planned * rough(np.ones(1), MAC_ERROR, rng)]
        for distance, mics_move in ((FIXED_MIC_M, False), (WORN_MIC_M, True)):
            _, old = hear(scene, noise, speakers, outwards(head, distance), head, frequency)
            there = outwards(now if mics_move else head, distance)
            mic_noise, mic_paths = hear(scene, noise, speakers, there, now, frequency)
            commands.append(follow(mic_paths, mic_noise, rough(old, READING_ERROR, rng), ceiling))
        for m, command in enumerate(commands):
            found[m, h] = ears_db(ear_noise, ear_paths, command)
    return found


def _directions(rng: np.random.Generator, head: Head) -> np.ndarray:
    """A random unit step from each ear that does not go into the head."""
    out = (head.ears() - np.asarray(head.center)) / np.linalg.norm(head.ears()[0] - np.asarray(head.center))
    steps = rng.normal(size=(2, 3))
    steps /= np.linalg.norm(steps, axis=1, keepdims=True)
    inward = np.minimum(np.sum(steps * out, axis=1, keepdims=True), 0.0)
    return steps - 2.0 * inward * out


def table(found: np.ndarray) -> str:
    """`found` is (frequency, room, setup, microphones, move, together or worse ear)."""
    lines = ["median dB at both ears together / share of runs with 6 dB or more at each ear", ""]
    moves = "".join(f"{f'moved {m * 100:g} cm':>16}" for m in MOVES_M)
    lines.append(f"{'speakers':<18}{'microphones':<16}{moves}")
    for s, setup in enumerate(SETUPS):
        for m, mic in enumerate(MICS):
            cells = []
            for h in range(len(MOVES_M)):
                here = found[:, :, s, m, h]
                cells.append(f"{np.median(here[..., 0]):>8.1f} / {np.mean(here[..., 1] >= 6.0):>4.0%}")
            lines.append(f"{setup:<18}{mic:<16}" + "".join(f"{c:>16}" for c in cells))
    lines += ["", "median dB at both ears by frequency, head moved 0 / 2 / 5 cm"]
    lines.append(f"{'speakers':<18}{'microphones':<16}" + "".join(f"{f'{f:g} Hz':>18}" for f in FREQUENCIES_HZ))
    for s, setup in enumerate(SETUPS):
        for m, mic in enumerate(MICS):
            middle = np.median(found[:, :, s, m, :, 0], axis=1)
            cells = "".join(f"{'/'.join(f'{v:.0f}' for v in row):>18}" for row in np.round(middle) + 0.0)
            lines.append(f"{setup:<18}{mic:<16}{cells}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=100, help="rooms for each frequency")
    args = parser.parse_args()
    jobs = [(number, f) for f in range(len(FREQUENCIES_HZ)) for number in range(args.rooms)]
    with ProcessPoolExecutor() as pool:
        rows = np.array(list(pool.map(run_room, jobs)))
    print(table(rows.reshape(len(FREQUENCIES_HZ), args.rooms, *rows.shape[1:])))


if __name__ == "__main__":
    main()
