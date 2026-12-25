"""Simulate saving the speaker-to-ear paths at every pitch from 80 to 500 Hz, and what that is worth.

1. A sweep from each speaker while the phone is at an ear: how long it must be, at the noise the phone
   was seen to have, for the paths to be right at any pitch.
2. Test tones a few hertz apart instead: how far off the paths read between them are.
3. A new hum at a pitch never calibrated: how quiet the ears get with such saved paths, against measuring
   again. The saved paths are only half of what aiming needs; the other half is the hum at the ears.

    python -m noise_cancelling.simulate_sweep
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import chirp

from noise_cancelling.simulate_bands import NFFT, RATE, room_paths
from noise_cancelling.simulate_quick_mode import run as quick_run

AMPLITUDE = 0.06  # the most one tone may play
TYPICAL_PATH = 0.01  # phone, of full scale, per unit of command: between the ears measured at volume 40
# What a 0.4 s reading left unexplained at the phone was 17 to 78 millionths; 40 is typical.
NOISE_PER_HZ = (40e-6) ** 2 * 0.4 / 2.0
SECONDS = (2.0, 5.0, 10.0, 20.0, 60.0)  # each ear, both speakers together
SPACINGS_HZ = (1.0, 2.0, 5.0, 10.0)
GATE_SEC = (-0.05, 0.6)  # of the impulse response that is kept
BAND_HZ = (80.0, 500.0)


def responses(number: int) -> np.ndarray:
    """One room's impulse responses, two ears by two speakers, scaled to what the phone would record."""
    paths = room_paths(number)[:, 1:, 1:]
    frequencies = np.fft.rfftfreq(NFFT, 1.0 / RATE)
    band = (frequencies >= BAND_HZ[0]) & (frequencies <= BAND_HZ[1])
    scale = TYPICAL_PATH / np.median(np.abs(paths[band]))
    return np.fft.irfft(paths * scale, NFFT, axis=0)


def gated(response: np.ndarray, length: int) -> np.ndarray:
    """The part of an impulse response within `GATE_SEC`, on a circle of `length` samples."""
    before, after = (round(abs(edge) * RATE) for edge in GATE_SEC)
    kept = np.zeros(length)
    kept[:after], kept[-before:] = response[:after], response[-before:]
    return kept


def swept(response: np.ndarray, seconds: float, noise_factor: float, rng: np.random.Generator) -> np.ndarray:
    """Relative error of one path at each pitch in the band, measured with a sweep of `seconds`."""
    count = round(seconds * RATE)
    sweep = AMPLITUDE * chirp(np.arange(count) / RATE, 60.0, seconds, 540.0)
    length = count + 2 * RATE
    sent = np.fft.rfft(sweep, length)
    truth = np.fft.rfft(gated(response, length))
    noise = rng.standard_normal(length) * np.sqrt(noise_factor**2 * NOISE_PER_HZ * RATE / 2.0)
    heard = np.fft.rfft(np.fft.irfft(truth * sent, length) + noise)
    frequencies = np.fft.rfftfreq(length, 1.0 / RATE)
    covered = np.clip((frequencies - 60.0) / 20.0, 0.0, 1.0) * np.clip((540.0 - frequencies) / 40.0, 0.0, 1.0)
    power = np.abs(sent) ** 2
    found = covered * heard * np.conj(sent) / (power + 1e-3 * np.median(power[covered == 1.0]))
    found = np.fft.rfft(gated(np.fft.irfft(found, length), length))
    band = (frequencies >= BAND_HZ[0]) & (frequencies <= BAND_HZ[1])
    return np.abs(found - truth)[band] / np.abs(truth[band])


def read_between(response: np.ndarray, spacing_hz: float) -> np.ndarray:
    """Relative error of a path read off tones `spacing_hz` apart, with the delay of its start taken out."""
    path = np.fft.rfft(response)
    frequencies = np.fft.rfftfreq(len(response), 1.0 / RATE)
    first = np.argmax(np.abs(response[:RATE]) > 0.3 * np.abs(response[:RATE]).max()) / RATE
    flat = path * np.exp(2j * np.pi * frequencies * first)
    measured = np.arange(BAND_HZ[0], BAND_HZ[1] + spacing_hz, spacing_hz)
    wanted = (frequencies >= BAND_HZ[0]) & (frequencies <= BAND_HZ[1])
    at = np.interp(measured, frequencies, flat.real) + 1j * np.interp(measured, frequencies, flat.imag)
    read = np.interp(frequencies[wanted], measured, at.real) + 1j * np.interp(frequencies[wanted], measured, at.imag)
    return np.abs(read - flat[wanted]) / np.abs(flat[wanted])


def run_room(number: int) -> tuple[list, list]:
    rng = np.random.default_rng([3, number])
    found = responses(number)
    pairs = [found[:, ear, speaker] for ear in (0, 1) for speaker in (0, 1)]
    # Half the time for each speaker.
    sweeps = [[np.concatenate([swept(p, seconds / 2.0, noise, rng) for p in pairs]) for seconds in SECONDS]
              for noise in (1.0, 10.0)]
    between = [np.concatenate([read_between(p, spacing) for p in pairs]) for spacing in SPACINGS_HZ]
    return sweeps, between


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rooms", type=int, default=8)
    args = parser.parse_args()
    with ProcessPoolExecutor() as pool:
        rooms = list(pool.map(run_room, range(args.rooms)))
    print("sweep: error of a path at any pitch, median and worst tenth")
    for n, noise in enumerate(("phone noise as seen", "ten times that")):
        for s, seconds in enumerate(SECONDS):
            error = np.concatenate([sweeps[n][s] for sweeps, _ in rooms])
            print(f"  {noise:20} {seconds:4.0f} s an ear: {np.median(error):6.1%} {np.percentile(error, 90):6.1%}")
    print("tones apart, no noise: error between them, median and worst tenth")
    for s, spacing in enumerate(SPACINGS_HZ):
        error = np.concatenate([between[s] for _, between in rooms])
        print(f"  every {spacing:2.0f} Hz ({(BAND_HZ[1] - BAND_HZ[0]) / spacing:3.0f} tones): "
              f"{np.median(error):6.1%} {np.percentile(error, 90):6.1%}")
    print("a new hum, head moved 2 cm: median dB near/far ear")
    for freq in (100, 150, 200, 300):
        saved = quick_run(freq, 2, 1, 0.05)
        worse = quick_run(freq, 2, 1, 0.2)
        rows = (("holds at both ears, fresh", saved["full calibration"]),
                ("one spot, fresh", saved["silence the phone"]),
                ("one spot, saved 5% off", saved["aim at the ears"]),
                ("one spot, saved 20% off", worse["aim at the ears"]))
        for name, (median, _, louder) in rows:
            print(f"  {freq} Hz {name:26} {median[0]:5.1f} {median[1]:5.1f}  louder {louder[0]:.0%} {louder[1]:.0%}")


if __name__ == "__main__":
    main()
