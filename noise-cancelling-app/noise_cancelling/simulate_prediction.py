"""How much of a noise can be foretold, on audio that never repeats? Plays nothing. Start at `main`.

    python -m noise_cancelling.simulate_prediction --tune other.mp3 [...] --report hum.wav [...]

Each predictor may use only what came before. It is judged on the second half of a recording; the first half
is what it may learn from. Settings (how long a memory) are chosen on the `--tune` recordings and the
`--report` ones are scored with those settings, so a setting cannot be fitted to them. The score is
A-weighted, on the whole sound: what the speakers cannot reach stays in it.
"""

from __future__ import annotations

import argparse
import subprocess
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.linalg import solve_toeplitz

from noise_cancelling.listen.hum_check import a_weight
from noise_cancelling.predictability import RATE, as_heard
from noise_cancelling.simulate_live import run as live_replay

DELAYS_S = (1.2, 0.26, 0.05)  # today's live mode, its sound round trip alone, and barely any
STEP_S = 0.25  # how often the adapting predictors look again
ROUGH = 1.001  # so that a noise of bare tones can still be solved


def linear(x: np.ndarray, ahead: int, memory: float, start: int, refit: float | None) -> np.ndarray:
    """x[start:] guessed `ahead` samples early from `memory` s of it, fitted before `start` or as it goes."""
    order = int(memory * RATE)
    out = np.zeros(len(x) - start)
    step = len(out) if refit is None else int(refit * RATE)
    for at in range(start, len(x), step):
        past = x[:start] if refit is None else x[max(0, at - ahead - 20 * RATE) : at - ahead]
        if len(past) <= ahead + order:
            continue
        size = 1 << int(np.ceil(np.log2(2 * len(past))))
        around = np.fft.irfft(np.abs(np.fft.rfft(past, size)) ** 2, size)[: ahead + order] / len(past)
        first = around[:order].copy()
        first[0] *= ROUGH
        ahead_of = around[ahead:] * len(past) / (len(past) - np.arange(ahead, ahead + order))  # long lags count fully
        weights = solve_toeplitz(first, ahead_of)
        end = min(at + step, len(x))
        seen = x[max(0, at - ahead - order + 1) : end - ahead]
        out[at - start : end - start] = signal.fftconvolve(seen, weights, mode="valid")[-(end - at) :]
    return out


def tones(x: np.ndarray, ahead: int, memory: float, start: int, count: int) -> np.ndarray:
    """x[start:] guessed as the `count` strongest tones of the last `memory` s carrying on unchanged."""
    window, step = int(memory * RATE), int(STEP_S * RATE)
    out = np.zeros(len(x) - start)
    for at in range(start, len(x), step):
        past = x[max(0, at - ahead - window) : at - ahead]
        if len(past) < RATE // 2:
            continue
        shape = np.hanning(len(past))
        size = 1 << int(np.ceil(np.log2(8 * len(past))))
        height = np.abs(np.fft.rfft(past * shape, size))
        peaks = np.flatnonzero((height[1:-1] > height[:-2]) & (height[1:-1] >= height[2:])) + 1
        hz = []
        for k in peaks[np.argsort(height[peaks])[::-1]]:
            left, mid, right = np.log(height[k - 1 : k + 2] + 1e-30)
            found = (k + 0.5 * (left - right) / (left - 2 * mid + right - 1e-30)) * RATE / size
            if all(abs(found - other) > 2.0 * RATE / len(past) for other in hz):  # not the same tone's skirt
                hz.append(found)
            if len(hz) == count:
                break
        end = min(at + step, len(x))
        then = np.arange(len(past)) / RATE
        later = (np.arange(at, end) - (at - ahead - len(past))) / RATE
        basis = np.exp(2j * np.pi * np.outer(then, hz))
        basis = np.hstack([basis.real, basis.imag])
        # Recent samples count for more, but no window so sharp that a long memory is wasted.
        trust = np.sqrt(np.linspace(0.3, 1.0, len(past)))
        parts = np.linalg.lstsq(basis * trust[:, None], past * trust, rcond=1e-6)[0]
        forward = np.exp(2j * np.pi * np.outer(later, hz))
        out[at - start : end - start] = np.hstack([forward.real, forward.imag]) @ parts
    return out


PREDICTORS = {  # name: the settings to choose between, and how to guess with one
    "fitted once": ((0.3, 1.0, 3.0), lambda x, a, s, m: linear(x, a, m, s, None)),
    "adapting": ((0.1, 0.3, 1.0), lambda x, a, s, m: linear(x, a, m, s, STEP_S)),
    "long tones": (tuple((m, n) for m in (1.0, 3.0, 8.0) for n in (5, 20, 60)),
                   lambda x, a, s, m: tones(x, a, m[0], s, m[1])),
}


def load(path: Path, seconds: float = 90.0) -> tuple[np.ndarray, int]:
    if path.suffix == ".wav":
        rate, data = wavfile.read(path)
        data = data if data.ndim == 1 else data[:, 0]
        scale = np.iinfo(data.dtype).max if data.dtype.kind == "i" else 1.0
        return data[: int(seconds * rate)] / scale, rate
    command = ["ffmpeg", "-loglevel", "error", "-i", str(path), "-t", str(seconds), "-ac", "1", "-ar", "16000",
               "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(command, check=True, capture_output=True).stdout, "<f4").astype(float), 16000


def beyond(samples: np.ndarray, rate: int) -> float:
    """A-weighted power above what `as_heard` keeps, as a share of the power it keeps."""
    half = samples[len(samples) // 2 :]
    hz = np.fft.rfftfreq(len(half), 1.0 / rate)
    power = a_weight(hz) * np.abs(np.fft.rfft(half)) ** 2
    return float(power[hz >= RATE / 2].sum() / power[(hz >= 90.0) & (hz < RATE / 2)].sum())


def quieter(x: np.ndarray, guess: np.ndarray, outside: float) -> float:
    heard = x[len(x) - len(guess) :]
    total = np.mean(heard**2)
    return float(10 * np.log10(total * (1 + outside) / (np.mean((heard - guess) ** 2) + total * outside)))


def score(path: Path, name: str, setting, delay: float) -> float:
    samples, rate = load(path)
    x = as_heard(samples, rate)
    guess = PREDICTORS[name][1](x, round(delay * RATE), len(x) // 2, setting)
    return quieter(x, guess, beyond(samples, rate))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tune", type=Path, nargs="+", required=True)
    parser.add_argument("--report", type=Path, nargs="+", required=True)
    args = parser.parse_args(argv)
    chosen, pool = {}, ProcessPoolExecutor()
    for name, (settings, _) in PREDICTORS.items():
        for delay in DELAYS_S:
            means = [np.mean(np.maximum(list(pool.map(score, args.tune, repeat(name), repeat(s), repeat(delay))), -3.0))
                     for s in settings]
            best = int(np.argmax(means))
            chosen[name, delay] = settings[best]
            print(f"tuned: {name}, {delay} s ahead: {settings[best]} gives {means[best]:.1f} dB on average",
                  flush=True)
    for path in args.report:
        samples, rate = load(path, 60.0)
        replay = live_replay(signal.resample_poly(samples, 8000, rate), 8000, max_tones=5,
                             seconds=min(60.0, len(samples) / rate - 2.0), settle=min(15.0, len(samples) / rate / 2))
        print(f"\n{path.name}: today's live mode replayed {replay['quieter_dba']:.1f} dB(A)")
        print("  " + " ".join(f"{d:>8} s" for d in DELAYS_S))
        for name in PREDICTORS:
            print("  " + " ".join(f"{score(path, name, chosen[name, d], d):10.1f}" for d in DELAYS_S),
                  name, flush=True)


if __name__ == "__main__":
    main()
