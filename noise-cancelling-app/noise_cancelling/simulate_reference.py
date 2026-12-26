"""Simulate how much of a fan's rush can be cancelled with a reference microphone next to the fan.

The microphone hears the noise before the ears do, by the time sound takes to travel the rest of the way.
For each made-up room this solves for the best filter from that microphone to two speakers that uses only
the past (least squares), with the room, the noise and the head known exactly: an upper limit that no
adaptive filter beats. The same filter is then judged again after the head has moved.

    python -m noise_cancelling.simulate_reference

The delay is the whole electronic one, from sound at the microphone to sound leaving a speaker. The
microphone hearing the speakers is left out: with the room known it can be subtracted.
"""

from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from noise_cancelling import speaker_map
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.head import SPEED_OF_SOUND, Head
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, moved, random_room

RATE = 2500  # samples a second: enough for bands up to 1000 Hz
COARSE = 2560  # points of the room's impulse responses (1 s), enough for its echoes
NFFT = 16384
TAPS = 500  # 0.2 s of filter for each speaker
FLOOR_DB = -30.0  # other sound and hiss at the microphone, against the noise
EFFORT = 1e-4  # keeps the speakers from playing absurdly loud
MIC_FROM_NOISE_M = 0.1
DISTANCES_M = (1.0, 2.0, 3.5)  # noise to head
DELAYS_MS = (50.0, 30.0, 10.0, 3.0, 1.0)
MOVE_M = 0.02
BANDS_HZ = ((50, 125), (125, 250), (250, 500), (500, 1000), (50, 1000))
# (cutoff in Hz, order) of the roll-off towards low pitches.
SPEAKERS = {"Mac": (150.0, 4), "near": (60.0, 2)}  # the Mac's guess is used only without a measured map
NEAR_SPEAKERS_M = ((-0.3, 0.1, 0.0), (0.3, 0.1, 0.0))  # from the head's centre
FREQUENCIES = np.fft.rfftfreq(NFFT, 1.0 / RATE)
ROOM_FREQUENCIES = np.fft.rfftfreq(COARSE, 1.0 / RATE)
ROOM_HEARD = (ROOM_FREQUENCIES >= 30.0) & (ROOM_FREQUENCIES <= 1200.0)
HEARD = (FREQUENCIES >= 30.0) & (FREQUENCIES <= 1200.0)


def fan_rush() -> np.ndarray:
    """The noise's power at each frequency: falling 3 dB an octave from 50 Hz up."""
    power = np.where(HEARD, 1.0 / np.maximum(FREQUENCIES, 50.0), 0.0)
    power[FREQUENCIES < 50.0] *= 0.1
    return power / power.sum()


def rolloff(cutoff_hz: float, order: int) -> np.ndarray:
    """A speaker's response: a Butterworth high-pass, at each frequency."""
    s = 1j * np.maximum(FREQUENCIES, 1.0) / cutoff_hz
    poles = np.exp(1j * np.pi * (2 * np.arange(order) + order + 1) / (2 * order))
    return s**order / np.prod(s[:, None] - poles, axis=1)


def place_noise(scene: Scene, distance_m: float, rng: np.random.Generator) -> np.ndarray | None:
    """A place in the room this far from the head, 20 cm or more from the walls; None if there is none."""
    head = np.asarray(scene.head.center)
    for _ in range(2000):
        direction = rng.normal(size=3)
        position = head + distance_m * direction / np.linalg.norm(direction)
        if np.all(position >= 0.2) and np.all(position <= np.array(scene.room.size) - 0.2):
            return position
    return None


def room_with_noise(number: int, distance_m: float) -> tuple[Scene, np.ndarray, np.random.Generator]:
    rng = np.random.default_rng([3, number])
    while True:
        scene = random_room(Scene(), rng)
        noise = place_noise(scene, distance_m, rng)
        if noise is not None:
            return scene, noise, rng


def impulse_fine(paths: np.ndarray) -> np.ndarray:
    """The same impulse responses seen at closer frequencies (rows are frequencies)."""
    response = np.fft.irfft(paths, COARSE, axis=0)
    long = np.zeros((NFFT, *paths.shape[1:]))
    long[: COARSE * 3 // 4] = response[: COARSE * 3 // 4]
    long[-COARSE // 4 :] = response[-COARSE // 4 :]
    return np.fft.rfft(long, axis=0)


def paths_to(scene: Scene, sources: np.ndarray, places: np.ndarray, head: Head) -> np.ndarray:
    """(frequency, place, source)."""
    paths = np.zeros((len(ROOM_FREQUENCIES), len(places), len(sources)), dtype=complex)
    for i in np.flatnonzero(ROOM_HEARD):
        paths[i] = sound_at(sources, places, head, scene.room, ROOM_FREQUENCIES[i])
    return impulse_fine(paths)


def best_filters(mic: np.ndarray, ears: np.ndarray, speakers: np.ndarray, power: np.ndarray,
                 delay_sec: float) -> tuple[np.ndarray, np.ndarray]:
    """The filters from the microphone to both speakers that leave the two ears quietest, and the mic's hiss.

    `mic` is the noise at the microphone by frequency, `ears` (frequency, ear) the noise at the ears,
    `speakers` (frequency, ear, speaker) what each speaker adds there.
    """
    scale = np.sum(power * np.abs(mic) ** 2)
    floor = 10 ** (FLOOR_DB / 10.0) * scale * HEARD / HEARD.sum()
    heard = power * np.abs(mic) ** 2 + floor
    late = speakers * np.exp(-2j * np.pi * FREQUENCIES * delay_sec)[:, None, None]
    lags = (np.arange(TAPS)[:, None] - np.arange(TAPS)[None, :]) % NFFT
    gram = np.zeros((2 * TAPS, 2 * TAPS))
    wanted = np.zeros(2 * TAPS)
    for i in range(2):
        cross = np.sum(np.conj(late[:, :, i]) * ears, axis=1) * np.conj(mic) * power
        wanted[i * TAPS : (i + 1) * TAPS] = -np.fft.irfft(cross, NFFT)[:TAPS]
        for j in range(2):
            both = np.sum(np.conj(late[:, :, i]) * late[:, :, j], axis=1) * heard
            gram[i * TAPS : (i + 1) * TAPS, j * TAPS : (j + 1) * TAPS] = np.fft.irfft(both, NFFT)[lags]
    gram[np.diag_indices_from(gram)] += EFFORT * np.mean(np.diag(gram))
    taps = np.linalg.solve(gram, wanted)
    filters = np.stack([np.fft.rfft(taps[i * TAPS : (i + 1) * TAPS], NFFT) for i in range(2)], axis=1)
    return filters * np.exp(-2j * np.pi * FREQUENCIES * delay_sec)[:, None], floor


def band_db(mic: np.ndarray, ears: np.ndarray, speakers: np.ndarray, filters: np.ndarray,
            floor: np.ndarray, power: np.ndarray) -> list[float]:
    """Decibels gained at the two ears together in each of BANDS_HZ. `filters` includes the delay."""
    added = np.einsum("fes,fs->fe", speakers, filters)
    left = np.abs(ears + added * mic[:, None]) ** 2 * power[:, None] + np.abs(added) ** 2 * floor[:, None]
    before = np.abs(ears) ** 2 * power[:, None]
    bands = [(FREQUENCIES >= low) & (FREQUENCIES < high) for low, high in BANDS_HZ]
    return [float(10.0 * np.log10(before[b].sum() / left[b].sum())) for b in bands]


def run_room(job: tuple[int, float]) -> np.ndarray:
    """(microphone, speakers, delay, head still or moved, band) decibels for one room."""
    number, distance_m = job
    scene, noise, rng = room_with_noise(number, distance_m)
    near = np.asarray(scene.head.center) + np.array(NEAR_SPEAKERS_M)
    sources = np.vstack([noise, scene.speakers, near])
    towards_head = np.asarray(scene.head.center) - noise
    reference = noise + MIC_FROM_NOISE_M * towards_head / np.linalg.norm(towards_head)
    head_after = moved(scene.head, MOVE_M, rng)
    still = paths_to(scene, sources, np.vstack([reference, MAC_MICROPHONE, scene.head.ears()]), scene.head)
    after = paths_to(scene, sources, head_after.ears(), head_after)
    power = fan_rush()
    found = np.zeros((2, len(SPEAKERS), len(DELAYS_MS), 2, len(BANDS_HZ)))
    for s, (cutoff, order) in enumerate(SPEAKERS.values()):
        columns = slice(1 + 2 * s, 3 + 2 * s)
        measured = os.environ.get("SPEAKER_MAP", speaker_map.MEASURED) if s == 0 else None  # the Mac's own speakers
        response = (speaker_map.rolloff(measured, FREQUENCIES) if measured else rolloff(cutoff, order))[:, None, None]
        speakers = [still[:, 2:, columns] * response, after[:, :, columns] * response]
        noises = [still[:, 2:, 0], after[:, :, 0]]
        for m in range(2):  # the microphone next to the noise, then the Mac's own
            mic = still[:, m, 0]
            for d, delay_ms in enumerate(DELAYS_MS):
                filters, floor = best_filters(mic, noises[0], speakers[0], power, delay_ms / 1000.0)
                for h in range(2):
                    found[m, s, d, h] = band_db(mic, noises[h], speakers[h], filters, floor, power)
    return found


def table(found: np.ndarray) -> str:
    """`found` is the median over rooms: (distance, microphone, speakers, delay, moved, band)."""
    lines = []
    head = "".join(f"{f'{low}-{high}':>10}" for low, high in BANDS_HZ)
    for m, microphone in enumerate(("microphone 10 cm from the noise", "the Mac's microphone")):
        for h, state in enumerate(("head still", f"head moved {MOVE_M * 100:g} cm")):
            lines.append(f"\n{microphone}, {state}: median dB at both ears, by band in Hz")
            lines.append(f"{'noise':>6}{'lead':>8}{'speakers':>10}{'delay':>7}{head}")
            lines.extend(_rows(found[:, m, :, :, h], with_lead=m == 0))
    return "\n".join(lines)


def _rows(found: np.ndarray, with_lead: bool) -> list[str]:
    """`found` is (distance, speakers, delay, band)."""
    rows = []
    for x, distance in enumerate(DISTANCES_M):
        lead_ms = (distance - MIC_FROM_NOISE_M) / SPEED_OF_SOUND * 1000.0
        lead = f"{lead_ms:.1f} ms" if with_lead else "-"
        for s, speaker in enumerate(SPEAKERS):
            for d, delay in enumerate(DELAYS_MS):
                cells = "".join(f"{v + 0.0:>10.1f}" for v in np.round(found[x, s, d], 1))
                rows.append(f"{distance:>5g}m{lead:>8}{speaker:>10}{delay:>5g}ms{cells}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=12)
    args = parser.parse_args()
    jobs = [(number, distance) for distance in DISTANCES_M for number in range(args.rooms)]
    with ProcessPoolExecutor() as pool:
        rows = np.array(list(pool.map(run_room, jobs)))
    rows = rows.reshape(len(DISTANCES_M), args.rooms, *rows.shape[1:])
    print(table(np.median(rows, axis=1)))


if __name__ == "__main__":
    main()
