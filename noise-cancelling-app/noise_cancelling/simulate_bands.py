"""Simulate how much narrow bands of noise, not steady tones, can be reduced at the ears, by delay.

The anti-noise at any moment can only come from what the Mac's microphone heard a delay ago. A wider band
of noise stays predictable for a shorter time. For each made-up room this solves for the best filter from
the microphone to the two speakers that uses only the past (least squares), with everything about the room
known exactly: an upper limit that no adaptive filter beats.

    python -m noise_cancelling.simulate_bands

Two shapes of band, with the same -3 dB width: a `resonance` (one mode, such as a panel or a room mode,
with long skirts) and `steep` (flat on top, steep sides: kinder to prediction than most real noise).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from noise_cancelling.room.echoes import sound_at
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene, noise_position, random_room

RATE = 2000  # samples a second: enough for bands up to 500 Hz
COARSE = 4096  # points of the room's impulse responses (2 s), enough for its echoes
NFFT = 32768  # finer, so that the narrowest band still spans several frequencies
TAPS = 400  # 0.2 s of filter for each speaker
FLOOR_DB = -30.0  # other sound and hiss at the Mac's microphone, against the band
EFFORT = 1e-4  # keeps the speakers from playing absurdly loud
SHAPES = ("resonance", "steep")
CENTRES_HZ = (100.0, 200.0, 300.0, 500.0)
DELAYS_MS = (192.0, 50.0, 20.0, 10.0)
WIDTHS_HZ = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0)
FREQUENCIES = np.fft.rfftfreq(NFFT, 1.0 / RATE)
HEARD = (FREQUENCIES >= 30.0) & (FREQUENCIES <= 900.0)
ROOM_FREQUENCIES = np.fft.rfftfreq(COARSE, 1.0 / RATE)


def band(shape: str, centre_hz: float, width_hz: float) -> np.ndarray:
    """The noise's power at each frequency, adding up to one."""
    off = (FREQUENCIES - centre_hz) / (width_hz / 2.0)
    power = 1.0 / (1.0 + off**2) if shape == "resonance" else 1.0 / (1.0 + off**8)
    power = np.where(HEARD, power, 0.0)
    return power / power.sum()


def room_paths(number: int) -> np.ndarray:
    """(frequency, place, source): places are the Mac's microphone and both ears; sources noise, left, right."""
    rng = np.random.default_rng([2, number])
    scene = random_room(Scene(), rng)
    sources = np.vstack([noise_position(scene, rng), scene.speakers])
    places = np.vstack([MAC_MICROPHONE, scene.head.ears()])
    paths = np.zeros((len(ROOM_FREQUENCIES), 3, 3), dtype=complex)
    for i in np.flatnonzero((ROOM_FREQUENCIES >= 30.0) & (ROOM_FREQUENCIES <= 900.0)):
        paths[i] = sound_at(sources, places, scene.head, scene.room, ROOM_FREQUENCIES[i])
    return finer(paths)


def finer(paths: np.ndarray) -> np.ndarray:
    """The same impulse responses seen at closer frequencies: zeros are put in where they have died away."""
    response = np.fft.irfft(paths, COARSE, axis=0)
    long = np.zeros((NFFT, 3, 3))
    long[: COARSE // 2], long[-COARSE // 2 :] = response[: COARSE // 2], response[COARSE // 2 :]
    return np.fft.rfft(long, axis=0)


def reduction_db(paths: np.ndarray, power: np.ndarray, delay_sec: float) -> float:
    """How much quieter the two ears are, together, with the best filter that uses only the past."""
    noise_at = paths[:, :, 0]  # at the microphone and the ears, per unit at the source
    scale = np.sum(power * np.abs(noise_at[:, 0]) ** 2)
    floor = 10 ** (FLOOR_DB / 10.0) * scale * HEARD / HEARD.sum()
    mic = power * np.abs(noise_at[:, 0]) ** 2 + floor  # what the microphone hears
    speakers = paths[:, 1:, 1:] * np.exp(-2j * np.pi * FREQUENCIES * delay_sec)[:, None, None]
    ears = noise_at[:, 1:]
    lags = (np.arange(TAPS)[:, None] - np.arange(TAPS)[None, :]) % NFFT
    gram = np.zeros((2 * TAPS, 2 * TAPS))
    wanted = np.zeros(2 * TAPS)
    for i in range(2):
        cross = np.sum(np.conj(speakers[:, :, i]) * ears, axis=1) * np.conj(noise_at[:, 0]) * power
        wanted[i * TAPS : (i + 1) * TAPS] = -np.fft.irfft(cross, NFFT)[:TAPS]
        for j in range(2):
            both = np.sum(np.conj(speakers[:, :, i]) * speakers[:, :, j], axis=1) * mic
            gram[i * TAPS : (i + 1) * TAPS, j * TAPS : (j + 1) * TAPS] = np.fft.irfft(both, NFFT)[lags]
    gram[np.diag_indices_from(gram)] += EFFORT * np.mean(np.diag(gram))
    taps = np.linalg.solve(gram, wanted)
    # What is left at the ears, worked out again from the filter itself.
    filters = np.stack([np.fft.rfft(taps[i * TAPS : (i + 1) * TAPS], NFFT) for i in range(2)], axis=1)
    added = np.einsum("fes,fs->fe", speakers, filters)
    left = np.abs(ears + added * noise_at[:, :1]) ** 2 * power[:, None] + np.abs(added) ** 2 * floor[:, None]
    return float(10.0 * np.log10(np.sum(np.abs(ears) ** 2 * power[:, None]) / np.sum(left)))


def run_room(number: int) -> np.ndarray:
    """(shape, centre, delay, width) decibels for one room."""
    paths = room_paths(number)
    return np.array([[[[reduction_db(paths, band(shape, centre, width), delay / 1000.0) for width in WIDTHS_HZ]
                       for delay in DELAYS_MS] for centre in CENTRES_HZ] for shape in SHAPES])


def widest(medians: np.ndarray, wanted_db: float = 6.0) -> str:
    """The widest band up to which every narrower one also gives `wanted_db`."""
    good = np.cumprod(medians >= wanted_db).sum()
    return "none" if good == 0 else f"{WIDTHS_HZ[good - 1]:g}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=20)
    args = parser.parse_args()
    with ProcessPoolExecutor() as pool:
        found = np.median(np.array(list(pool.map(run_room, range(args.rooms)))), axis=0)
    for s, shape in enumerate(SHAPES):
        print(f"\n{shape}: median dB over {args.rooms} rooms, by the band's width in Hz")
        print(f"{'Hz':>5}{'ms':>5}" + "".join(f"{w:>7g}" for w in WIDTHS_HZ) + "   widest at 6 dB")
        for c, centre in enumerate(CENTRES_HZ):
            for d, delay in enumerate(DELAYS_MS):
                row = found[s, c, d]
                print(f"{centre:>5.0f}{delay:>5.0f}" + "".join(f"{v:>7.1f}" for v in row) + f"   {widest(row)}")


if __name__ == "__main__":
    main()
