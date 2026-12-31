"""How much quieter could each recorded noise get at best with the MacBook's own speakers? Start at `limit_db`.

    python -m noise_cancelling.limit recordings/*.mp3 --json limits.json

The common yardstick for the app's scores, in the same dB(A) off the whole sound. Three things bound it, and
nothing else is counted:

- delay: the anti-noise has to be ready one trip through the sound system ahead, so only what can be foretold that
  far is taken away. Foretold here by the best linear prediction, refitted on the past every second
- the speakers: nothing below 90 Hz, where the MacBook's distort
- the head: a few centimetres of movement and two ears, which cost more the higher the pitch (`LEFT_BY_HEAD`);
  nothing above 1 kHz

It takes the recording for what reaches the ears and lets the Mac's microphone hear it without a room between, so
it is generous. A way of cancelling that is not linear prediction could in theory do a little better on a noise
that changes.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.linalg import solve_toeplitz

from noise_cancelling.listen.hum_check import a_weight
from noise_cancelling.loop_sound import continued
from noise_cancelling.simulate_live_ears import RATE, load

ORDER = 2400  # samples of the past used, 0.3 s
PAST_SEC, BLOCK_SEC = 10, 1  # fitted on this much, used for this long
SECONDS, FROM_SEC = 60, 4  # of each recording, scored; its first seconds often hold handling noise
SPEAKERS_HZ = (90.0, 1000.0)
# dB quieter that a head 2 to 4 cm from where it was measured still gets, by pitch
# (`2026-12-26_22-10` and `2026-12-27_10-00` in the experiments).
LEFT_BY_HEAD = ((90, 20.0), (150, 15.0), (300, 12.0), (450, 9.0), (600, 7.0), (900, 5.0), (1000, 4.0))
DELAYS_MS = {"today": 200.0, "native": 52.0, "none": 0.0}  # the app now, a native audio path, and no delay at all


def foretold_error(x: np.ndarray, delay_ms: float) -> np.ndarray:
    """`x` less its best prediction `delay_ms` ahead, fitted each second on the seconds before."""
    ahead = max(1, round(delay_ms * RATE / 1000))
    error = x.copy()
    for start in range(PAST_SEC * RATE, x.size, BLOCK_SEC * RATE):
        past = x[start - PAST_SEC * RATE : start]
        size = 2 * past.size
        spectrum = np.fft.rfft(past, size)
        around = np.fft.irfft(spectrum * np.conj(spectrum), size)[: ahead + ORDER]
        if around[0] <= 0.0:
            continue
        first = around[:ORDER].copy()
        first[0] *= 1.001  # so that a noise of bare tones can still be solved
        weights = solve_toeplitz(first, around[ahead : ahead + ORDER])
        end = min(start + BLOCK_SEC * RATE, x.size)
        history = x[start - ahead - ORDER + 1 : end - ahead]
        error[start:end] = x[start:end] - signal.fftconvolve(history, weights, mode="valid")
    return error


def limit_db(noise: np.ndarray, delay_ms: float) -> float:
    """dB(A) off the whole of `noise` (at `RATE`) at best, scored over `SECONDS` of it."""
    x = continued(noise, (PAST_SEC + SECONDS) * RATE, RATE)
    error = foretold_error(x, delay_ms) if delay_ms > 0 else np.zeros(x.size)
    x, error = x[PAST_SEC * RATE :], error[PAST_SEC * RATE :]
    hz = np.fft.rfftfreq(x.size, 1.0 / RATE)
    heard = a_weight(hz) * np.abs(np.fft.rfft(x)) ** 2
    head = 10.0 ** (-np.interp(hz, *zip(*LEFT_BY_HEAD, strict=True)) / 10.0)
    foretold = a_weight(hz) * np.abs(np.fft.rfft(error)) ** 2
    # Per third of an octave, so that no single bin is credited with more than its neighbourhood allows.
    left = heard.copy()
    edges = SPEAKERS_HZ[0] * 2.0 ** (np.arange(0, 12) / 3.0)
    for low, high in zip(edges, edges[1:], strict=False):
        band = (hz >= low) & (hz < min(high, SPEAKERS_HZ[1]))
        total = heard[band].sum()
        if total > 0.0:
            share = max(min(1.0, foretold[band].sum() / total), float(np.sum(head[band] * heard[band]) / total))
            left[band] = heard[band] * share
    return float(10.0 * np.log10(max(heard.sum(), 1e-30) / max(left.sum(), 1e-30)))


def limits(path: Path) -> tuple[str, dict[str, float]]:
    noise = load(path)
    noise = noise[FROM_SEC * RATE :] if noise.size > (FROM_SEC + 12) * RATE else noise
    if not np.any(noise):
        return path.stem, {name: 0.0 for name in DELAYS_MS}
    return path.stem, {name: round(limit_db(noise, ms), 2) for name, ms in DELAYS_MS.items()}


def held_out(name: str) -> bool:
    """A third of the recordings, never tuned on: those whose number divides by three."""
    digits = "".join(c for c in name if c.isdigit())
    return int(digits or 0) % 3 == 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", type=Path, nargs="+")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        found = dict(pool.map(limits, args.recordings))
    if args.json:
        args.json.write_text(json.dumps(found, indent=1), encoding="utf-8")
    print(f"{len(found)} recordings. At best, dB(A) quieter:")
    for name, ms in DELAYS_MS.items():
        values = np.array([one[name] for one in found.values()])
        print(f"  {name:7}({ms:3.0f} ms delay): 1 dB or more {np.sum(values >= 1):3}, "
              f"3 dB or more {np.sum(values >= 3):3}, median {np.median(values):.1f}")


if __name__ == "__main__":
    main()
