"""Make a short recording last longer without breaking its hum at the seam. Start at `continued`.

Repeating a recording makes each tone jump in phase where the copies meet, which a follower takes for a new noise: a
99.94 Hz tone jumps by 150 degrees every 10 s. So the tones that hold still all through the recording are taken out,
run on unbroken as fixed tones, and only the rest is repeated.

What this assumes: a tone steady for the whole recording stays so. A drift or swell slower than the recording cannot
be seen in it, so a result on a continued tone is an optimistic one for that hum. Tones that wander, swell or are
faint are left in the repeated part, seam and all, and so is everything else.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.listen.tones import find_tones

PART_SEC = 2.0  # the tone is read in pieces of this length
FEWEST_PARTS = 4  # fewer cannot show that a tone holds
ASIDE_HZ = (-3.5, -2.5, -1.5, 1.5, 2.5, 3.5)  # where the noise around a tone is read
OVER_NOISE = 20.0  # in power, over the whole recording: the highest peak of bare noise reaches about 10
UNEVEN = 0.05  # of the tone's power, that its parts may differ by beyond the noise: about 13 degrees


def continued(noise: np.ndarray, size: int, rate: int) -> np.ndarray:
    """`noise` for `size` samples: as recorded to its end, then repeated with its steady tones unbroken."""
    if size <= noise.size:
        return noise[:size]
    pitches = steady_tones(noise, rate)
    if not pitches:
        return np.resize(noise, size)
    waves = _waves(pitches, size, rate)
    share = np.linalg.lstsq(waves[: noise.size], noise, rcond=None)[0]
    tones = waves @ share
    return tones + np.resize(noise - tones[: noise.size], size)


def steady_tones(noise: np.ndarray, rate: int) -> list[float]:
    """The pitches that keep their level and timing all through `noise`."""
    part = int(PART_SEC * rate)
    if noise.size < FEWEST_PARTS * part:
        return []
    found = find_tones(noise, rate, max_tones=30, min_spacing_hz=2.0, max_below_strongest_db=40.0,
                       min_prominence_db=12.0)
    pitches = [_refined(noise, tone["frequency_hz"], rate) for tone in found]
    return [hz for hz in pitches if _holds(noise, hz, rate)]


def _waves(pitches: list[float], size: int, rate: int) -> np.ndarray:
    times = np.arange(size) / rate
    return np.column_stack([f(2 * np.pi * hz * times) for hz in pitches for f in (np.cos, np.sin)])


def _refined(noise: np.ndarray, hz: float, rate: int) -> float:
    """The pitch near `hz` that fits best: a hundredth of a hertz matters over a minute."""
    around = np.arange(hz - 0.05, hz + 0.0501, 0.002)
    return float(max(around, key=lambda f: abs(demodulate(noise, rate, f))))


def _holds(noise: np.ndarray, hz: float, rate: int) -> bool:
    """Whether the tone at `hz` is well above the noise and alike in every part, as far as that noise lets one tell."""
    part = int(PART_SEC * rate)
    starts = range(0, noise.size - part + 1, part)
    read = np.array([demodulate(noise[i : i + part], rate, hz, i) for i in starts])
    aside = [abs(demodulate(noise[i : i + part], rate, hz + off, i)) ** 2 for i in starts for off in ASIDE_HZ]
    floor = float(np.median(aside)) / np.log(2)  # the mean power of noise, not led by a neighbouring tone
    tone = read.mean()
    above = abs(tone) ** 2 > OVER_NOISE * floor / len(read)
    return bool(above and np.mean(np.abs(read - tone) ** 2) <= 2.0 * floor + UNEVEN * abs(tone) ** 2)
