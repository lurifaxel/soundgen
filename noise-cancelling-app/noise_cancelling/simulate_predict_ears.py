"""`predict_ears.py` on a made-up desk: the same calibration and canceller as on the Mac. Start at `run`.

    python -m noise_cancelling.simulate_predict_ears fridge.wav

One source of noise, two speakers, the microphone and two ears, each path a delay with a few echoes, the speakers
weak below 150 Hz, and the sound system's round trip. The calibration is made with the noise on and the phone on
its own fast clock. After it the head may move and echoes change (`Changed`), which the measured paths do not know.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal

from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.solve import predict, predict_calibrate

RATE = predict.RATE
BLOCK = 20  # samples: 5 ms, as on the Mac
TRIP_SEC = 0.08  # from a sample given to the speakers to the same moment at the microphone
PHONE_FAST = 15e-6  # the phone's clock against the Mac's
FULL = 600  # of a made-up path
# Levels as in the real runs of 2026-12-27 (Mac volume 70): a hum of 0.0035 rms at the MacBook microphone, which
# hears its speakers at about a tenth of what they are given, and the room under the hum at each microphone.
HUM_RMS = 0.0035
SPEAKER_SIZE = 0.125  # of `simulate_live_ears`'s speakers
MAC_FLOOR, PHONE_FLOOR = 0.08, 0.25  # of the hum, at that microphone
PLACES = ("mac", "left", "right")


@dataclass(frozen=True)
class Changed:
    """What differs from the calibration when cancelling."""

    moved_m: float = 0.0  # each path to an ear changes by up to this
    late_sec: float = 0.0  # all paths to the ears
    echo: float = 0.0  # a new reflection of the speakers at the microphone, this strong


def _path(gain: float, delay: float, seed: int, speaker: bool, echo: float) -> np.ndarray:
    rng = np.random.default_rng(seed)
    hz = np.fft.rfftfreq(2048, 1 / RATE)
    spectrum = gain * np.exp(-2j * np.pi * hz * delay)
    for _ in range(4):
        spectrum += gain * echo * rng.uniform(-1, 1) * np.exp(-2j * np.pi * hz * (delay + rng.uniform(0.002, 0.02)))
    h = np.fft.irfft(spectrum, 2048)[:FULL]
    return signal.sosfilt(signal.butter(2, 150, "highpass", fs=RATE, output="sos"), h) if speaker else h


def world(changed: Changed = Changed()) -> tuple[dict, dict]:
    """The true paths: from the noise to each place, and from each speaker to each place."""
    rng = np.random.default_rng(5)
    noise, speakers = {}, {}
    for j, place in enumerate(PLACES):
        gain, delay = desk.NOISE[place]
        ear = place != "mac"
        later = changed.moved_m / desk.SOUND_M_S * rng.uniform(-1, 1) if ear else 0.0
        noise[place] = _path(gain, delay + 0.004 + later, 10 + j, False, 0.25 if ear else 0.0)
        for s, (size, way) in enumerate(desk.SPEAKERS[place]):
            later = changed.moved_m / desk.SOUND_M_S * rng.uniform(-1, 1) + changed.late_sec if ear else 0.0
            speakers[place, s] = _path(SPEAKER_SIZE * size, way + TRIP_SEC + later, 20 + 3 * j + s, True, 0.25)
    if changed.echo:
        for s in (0, 1):
            h, k = speakers["mac", s], int(rng.uniform(0.002, 0.006) * RATE)
            speakers["mac", s] = h + changed.echo * np.concatenate([np.zeros(k), h[:-k]])
    return noise, speakers


def calibrate(x: np.ndarray) -> tuple[predict.Paths, np.ndarray]:
    """What the calibration finds with the noise `x` (at the source) on."""
    how = predict_calibrate.plan()
    noise, speakers = world()
    rng = np.random.default_rng(3)
    takes = []
    for i, ear in enumerate(desk.EARS):
        source = np.resize(np.roll(x, -i * 7 * RATE), how.sound.shape[0])
        heard = {p: signal.fftconvolve(source, noise[p])[: source.size]
                 + sum(signal.fftconvolve(how.sound[:, s], speakers[p, s])[: source.size] for s in (0, 1))
                 + (MAC_FLOOR if p == "mac" else PHONE_FLOOR) * np.std(x) * rng.standard_normal(source.size)
                 for p in ("mac", ear)}
        at = np.arange(source.size + 2 * RATE) * (1 - PHONE_FAST) - 1.2 * RATE  # the phone began 1.2 s earlier
        phone = np.interp(at, np.arange(source.size), heard[ear])
        takes.append((heard["mac"], 0.5 * phone))
    return predict_calibrate.paths_from(how, takes)


def run(x: np.ndarray, changed: Changed = Changed(), seconds: float = 45.0, caution: float = predict.CAUTION,
        found: tuple | None = None) -> dict:
    """Calibrate, cancel `x` for `seconds`, and say how much quieter each ear got as heard, from 15 s on."""
    paths, heard = found or calibrate(x)
    noise, speakers = world(changed)
    size = int(seconds * RATE) // BLOCK * BLOCK
    source = np.resize(np.roll(x, -20 * RATE), size)
    alone = {p: signal.fftconvolve(source, noise[p])[:size] for p in PLACES}
    anti = {p: np.zeros(size + FULL) for p in PLACES}
    canceller = predict.Canceller(paths.mac)
    canceller.use(*predict.design(heard, paths, caution))
    canceller.switch(True)
    hat = np.zeros(size)
    floor = MAC_FLOOR * np.std(x) * np.random.default_rng(4).standard_normal(size)
    tripped = None
    for t in range(0, size, BLOCK):
        if t and t % (2 * RATE) == 0:
            canceller.use(*predict.design(hat[max(t - 12 * RATE, 0) : t], paths, caution))
        out, hat[t : t + BLOCK] = canceller.step((alone["mac"] + floor)[t : t + BLOCK] + anti["mac"][t : t + BLOCK])
        for p in PLACES:
            for s in (0, 1):
                anti[p][t : t + BLOCK + FULL - 1] += np.convolve(out[:, s], speakers[p, s])
        if canceller.tripped and tripped is None:
            tripped = t / RATE
    scored = slice(15 * RATE, size)
    result: dict = {"tripped": tripped}
    for ear in desk.EARS:
        off = signal.sosfilt(predict.AS_HEARD, alone[ear])[scored]
        on = signal.sosfilt(predict.AS_HEARD, alone[ear] + anti[ear][:size])[scored]
        result[ear] = float(10 * np.log10(np.sum(off**2) / np.sum(on**2)))
    return result


def load(path: Path) -> np.ndarray:
    """A recording at `predict.RATE`, its first 45 s, as loud as a hum is at the MacBook."""
    x = signal.resample_poly(desk.load(path), RATE, desk.RATE)
    x = np.resize(x, max(x.size, 45 * RATE))[: 45 * RATE]
    return HUM_RMS * x / np.std(x)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sound", nargs="+", type=Path)
    parser.add_argument("--caution", type=float, default=predict.CAUTION)
    args = parser.parse_args(argv)
    for path in args.sound:
        x = load(path)
        found = calibrate(x)
        for name, changed in (("as measured", Changed()), ("head 4 cm, echo 5%", Changed(0.04, 0.00015, 0.05))):
            r = run(x, changed, caution=args.caution, found=found)
            stopped = "" if r["tripped"] is None else f"  STOPPED at {r['tripped']:.0f} s"
            print(f"{path.stem:28s} {name:20s} left {r['left']:4.1f} right {r['right']:4.1f} dB{stopped}", flush=True)


if __name__ == "__main__":
    main()
