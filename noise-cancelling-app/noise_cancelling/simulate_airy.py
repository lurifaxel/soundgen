"""How much of each recorded hum's airy noise could be cancelled, and with what? Plays nothing. Start at `main`.

    python -m noise_cancelling.simulate_airy folder_of_recordings

Two ceilings for each recording, both as dB(A) off the whole sound:

- With no extra microphone: the best linear prediction of the sound, one delay ahead, fitted to the first
  half and scored on the second. It takes the microphone for the ear and leaves out speakers and room.
- With a microphone 10 cm from the noise: the best filter from it to two speakers in made-up rooms
  (`simulate_reference`), for a noise with the recording's spectrum, after the head has moved 2 cm.

`tones only` is what taking every steady tone away entirely would give: the rest is the airy part.

`learned` is what a filter gets that knows neither the room nor the noise: fitted to 20 s heard at the
microphone by the noise and at the two ears, speaker paths 10% off, then left alone and judged on the next
20 s with the head 2 cm moved.
"""

from __future__ import annotations

import argparse
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one solve per core

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

from noise_cancelling import simulate_reference as reference
from noise_cancelling import speaker_map
from noise_cancelling.listen.hum_check import a_weight, check
from noise_cancelling.predictability import as_heard, reducible_db
from noise_cancelling.simulate_prediction import beyond, load

PREDICT_MS = (1000.0, 200.0, 42.0, 10.0, 3.0, 1.0)  # 42 ms: a built-in round trip measured by others
CLEARLY_DB, PARTLY_DB = 3.0, 1.0  # the hum hunter's verdict
DISTANCES_M = (2.0, 3.5)  # noise to head
REFERENCE_MS = (42.0, 10.0, 3.0, 1.0)
SPEAKERS = ("Mac", "near")
LEARN_SEC = 20  # heard to fit the filter, then as long again to judge it
LEARNED_MS = (10.0, 3.0, 1.0)
LEARNED_M = 2.0
PATH_ERROR = 0.1


def whole(gain_db: float, outside: float) -> float:
    """A gain on the part that was worked on, as a gain on all of it; `outside` is the untouched power's share."""
    return float(10 * np.log10((1 + outside) / (10 ** (-gain_db / 10) + outside)))


def alone(path: Path) -> tuple[str, float, list[float]]:
    """The recording's name, what perfect removal of its steady tones gives, and the prediction ceilings."""
    samples, rate = load(path)
    x, outside = as_heard(samples, rate), beyond(samples, rate)
    share = min(check(samples, rate).share, 0.999) if len(samples) >= 4 * rate else 0.0
    ceilings = [whole(max(reducible_db(x, ms), 0.0), outside) for ms in PREDICT_MS]
    return path.stem, float(-10 * np.log10(1 - share)), ceilings


def spectrum(path: Path) -> tuple[np.ndarray, float]:
    """The recording's A-weighted power at the simulation's frequencies, and the share above them."""
    samples, rate = load(path)
    hz, power = signal.welch(samples, rate, nperseg=min(len(samples), 2 * rate))
    power = power * a_weight(hz)
    top = reference.FREQUENCIES[reference.HEARD][-1]
    inside = (hz >= 30.0) & (hz <= top)
    seen = np.where(reference.HEARD, np.interp(reference.FREQUENCIES, hz, power), 0.0)
    return seen / seen.sum(), float(power[hz > top].sum() / power[inside].sum())


def in_room(job: tuple[int, float, list]) -> np.ndarray:
    """(recording, speakers, delay) dB(A) in one made-up room, the head moved after the filter was made."""
    number, distance_m, spectra = job
    scene, noise, rng = reference.room_with_noise(number, distance_m)
    near = np.asarray(scene.head.center) + np.array(reference.NEAR_SPEAKERS_M)
    sources = np.vstack([noise, scene.speakers, near])
    towards = np.asarray(scene.head.center) - noise
    mic_at = noise + reference.MIC_FROM_NOISE_M * towards / np.linalg.norm(towards)
    head_after = reference.moved(scene.head, reference.MOVE_M, rng)
    still = reference.paths_to(scene, sources, np.vstack([mic_at, scene.head.ears()]), scene.head)
    after = reference.paths_to(scene, sources, head_after.ears(), head_after)
    mac = speaker_map.rolloff(speaker_map.MEASURED, reference.FREQUENCIES)
    responses = {"Mac": mac, "near": reference.rolloff(*reference.SPEAKERS["near"])}
    found = np.zeros((len(spectra), len(SPEAKERS), len(REFERENCE_MS)))
    mic = still[:, 0, 0]
    for s, name in enumerate(SPEAKERS):
        columns = slice(1 + 2 * s, 3 + 2 * s)
        response = responses[name][:, None, None]
        before, later = still[:, 1:, columns] * response, after[:, :, columns] * response
        for r, (power, outside) in enumerate(spectra):
            for d, ms in enumerate(REFERENCE_MS):
                filters, floor = reference.best_filters(mic, still[:, 1:, 0], before, power, ms / 1000.0)
                added = np.einsum("fes,fs->fe", later, filters)
                left = np.abs(after[:, :, 0] + added * mic[:, None]) ** 2 * power[:, None]
                left += np.abs(added) ** 2 * floor[:, None]
                gain = 10 * np.log10(np.sum(np.abs(after[:, :, 0]) ** 2 * power[:, None]) / left.sum())
                found[r, s, d] = whole(float(gain), outside)
    return found


def heard(noise: np.ndarray, path: np.ndarray) -> np.ndarray:
    """`noise` after a path given by frequency."""
    return signal.fftconvolve(noise, np.fft.irfft(path, reference.NFFT)[: reference.NFFT * 3 // 4])[: len(noise)]


def hiss(like: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return rng.normal(size=len(like)) * np.std(like) * 10 ** (reference.FLOOR_DB / 20)


def recorded(path: Path) -> tuple[np.ndarray, float]:
    """Twice `LEARN_SEC` of a recording at the simulation's rate (looped if short), and the share above it."""
    samples, rate = load(path)
    noise = signal.resample_poly(samples, reference.RATE, rate)
    return np.resize(noise, 2 * LEARN_SEC * reference.RATE), spectrum(path)[1]


def weighted_power(x: np.ndarray) -> float:
    hz = np.fft.rfftfreq(len(x), 1 / reference.RATE)
    return float(np.sum(np.where(hz >= 30.0, a_weight(hz), 0.0) * np.abs(np.fft.rfft(x)) ** 2))


def learned_in_room(job: tuple[int, list]) -> np.ndarray:
    """(recording, speakers, delay) dB(A) in one made-up room with a filter learned from the sound itself."""
    number, noises = job
    scene, place, rng = reference.room_with_noise(number, LEARNED_M)
    near = np.asarray(scene.head.center) + np.array(reference.NEAR_SPEAKERS_M)
    sources = np.vstack([place, scene.speakers, near])
    towards = np.asarray(scene.head.center) - place
    mic_at = place + reference.MIC_FROM_NOISE_M * towards / np.linalg.norm(towards)
    head_after = reference.moved(scene.head, reference.MOVE_M, rng)
    still = reference.paths_to(scene, sources, np.vstack([mic_at, scene.head.ears()]), scene.head)
    after = reference.paths_to(scene, sources, head_after.ears(), head_after)
    mac = speaker_map.rolloff(speaker_map.MEASURED, reference.FREQUENCIES)
    responses = {"Mac": mac, "near": reference.rolloff(*reference.SPEAKERS["near"])}
    wrong = {name: 1 + PATH_ERROR * np.exp(2j * np.pi * rng.random((1, 2, 2))) for name in SPEAKERS}
    found = np.zeros((len(noises), len(SPEAKERS), len(LEARNED_MS)))
    half, segment = LEARN_SEC * reference.RATE, reference.NFFT // 4
    for r, (noise, outside) in enumerate(noises):
        mic = heard(noise, still[:, 0, 0])
        mic = mic + hiss(mic, rng)
        ears = [heard(noise, still[:, 1 + e, 0]) for e in range(2)]
        ears = [ear + hiss(ear, rng) for ear in ears]
        ears_after = [heard(noise, after[:, e, 0])[half:] for e in range(2)]
        # What was heard while learning, as the spectra `best_filters` takes.
        window = dict(window="hann", nperseg=segment, nfft=reference.NFFT, detrend=False, return_onesided=True)
        own = signal.welch(mic[:half], reference.RATE, **window)[1]
        cross = np.stack([signal.csd(mic[:half], ear[:half], reference.RATE, **window)[1] for ear in ears], axis=1)
        size = np.sqrt(own / own.sum())
        towards_ears = cross / own.sum() / np.maximum(size, 1e-12)[:, None]
        for s, name in enumerate(SPEAKERS):
            first = 1 + 2 * list(responses).index(name)  # where this pair stands, also when asked for alone
            columns = slice(first, first + 2)
            response = responses[name][:, None, None]
            assumed = still[:, 1:, columns] * response * wrong[name]
            later = after[:, :, columns] * response
            for d, ms in enumerate(LEARNED_MS):
                filters = reference.best_filters(size, towards_ears, assumed, np.ones_like(own), ms / 1000.0)[0]
                added = np.einsum("fes,fs->fe", later, filters)
                before = sum(weighted_power(ear) for ear in ears_after)
                left = sum(weighted_power(ear + heard(mic, added[:, e])[half:]) for e, ear in enumerate(ears_after))
                found[r, s, d] = whole(float(10 * np.log10(before / left)), outside)
    return found


def verdicts(values: np.ndarray) -> str:
    values = np.asarray(values)
    clearly, partly = int((values >= CLEARLY_DB).sum()), int(((values >= PARTLY_DB) & (values < CLEARLY_DB)).sum())
    counts = f"{clearly:3d} clearly {partly:3d} partly {len(values) - clearly - partly:3d} no"
    return f"{counts}   median {np.median(values):5.1f}"


def print_learned(names: list[str], found: np.ndarray) -> None:
    print(f"filter learned from the sound, microphone by the noise {LEARNED_M:g} m away, dB(A)\n")
    print("recording     " + "".join(f"{s:>6} {ms:g}ms" for s in SPEAKERS for ms in LEARNED_MS))
    for r, name in enumerate(names):
        print(f"{name:14}" + "".join(f"{v:10.1f}" for v in found[r].ravel()))
    print()
    for s, speaker in enumerate(SPEAKERS):
        for d, ms in enumerate(LEARNED_MS):
            print(f"  {speaker:4} speakers, {ms:>2g} ms  {verdicts(found[:, s, d])}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rooms", type=int, default=6)
    parser.add_argument("--learned", action="store_true", help="only the filter learned from the sound")
    args = parser.parse_args(argv)
    paths = sorted(args.folder.glob("*.mp3")) + sorted(args.folder.glob("*.wav"))
    with ProcessPoolExecutor() as pool:
        if args.learned:
            noises = list(pool.map(recorded, paths))
            learned = np.median(list(pool.map(learned_in_room, [(n, noises) for n in range(args.rooms)])), axis=0)
            print_learned([path.stem for path in paths], learned)
            return
        rows = list(pool.map(alone, paths))
        spectra = list(pool.map(spectrum, paths))
        jobs = [(n, distance, spectra) for distance in DISTANCES_M for n in range(args.rooms)]
        found = np.array(list(pool.map(in_room, jobs)))
    found = np.median(found.reshape(len(DISTANCES_M), args.rooms, *found.shape[1:]), axis=1)

    print("dB(A) off the whole sound\n\nrecording      tones only" + "".join(f"{ms:>8g}ms" for ms in PREDICT_MS)
          + "   | microphone by the noise 2 m away, near speakers: " + " ".join(f"{ms:g}ms" for ms in REFERENCE_MS))
    near = SPEAKERS.index("near")
    for r, (name, tones, ceilings) in enumerate(rows):
        print(f"{name:14}{tones:11.1f}" + "".join(f"{v:10.1f}" for v in ceilings) + "   |"
              + "".join(f"{v:7.1f}" for v in found[0, r, near]))

    print(f"\nover {len(rows)} recordings")
    print(f"  every steady tone gone   {verdicts([t for _, t, _ in rows])}")
    for i, ms in enumerate(PREDICT_MS):
        print(f"  predicted {ms:>6g} ms      {verdicts([c[i] for _, _, c in rows])}")
    for x, distance in enumerate(DISTANCES_M):
        for s, name in enumerate(SPEAKERS):
            for d, ms in enumerate(REFERENCE_MS):
                print(f"  mic by noise {distance:g} m, {name:4} speakers, {ms:>2g} ms  {verdicts(found[x][:, s, d])}")


if __name__ == "__main__":
    main()
