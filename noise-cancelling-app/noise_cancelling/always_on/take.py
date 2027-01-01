"""Which hums has the room had for long enough to take on? Start at `new_hums`.

A tone is taken if it held one level and timing through the last `TAKE_SEC`: longer than a note or a syllable.
Looked for two ways. In the whole stretch, which finds a hum in a quiet room. And in what the room sounds like
between words and notes (a low percentile of short spectra), which finds a hum that starts during talk or music:
there each part of the stretch is read where little else sounded, and must still agree.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from noise_cancelling.always_on.follow import WINDOW_SEC, Hum, reading, readings
from noise_cancelling.always_on.profile import HIGHEST_HZ, LOWEST_HZ, TRY_HIGHEST_HZ, TRY_LOWEST_HZ
from noise_cancelling.listen.hum_check import stands_out_db
from noise_cancelling.listen.tones import find_tones

TAKE_SEC = 16
QUICK_SEC = 4  # enough for one clean tone far above everything else
SAVED_SEC = 2  # and for one at a pitch with a saved setting
QUICK_ABOVE_DB = 15.0  # that far above the next peak
QUICK_AGREE = 0.1  # and this steady
SAME_HZ = 1.0
PARTS = 8  # of that time, each read by itself
PARTS_NEEDED = 6  # that agree, the first and last among them
AGREE = 0.35  # how far a part may be from the typical one, as a share of it
STANDS_OUT_DB = 6.0
SPECTRUM_SEC = 4  # each short spectrum
BETWEEN_PCT = 30  # the level a pitch is at or below this share of the time: between words and notes
PEAK_DB = 10.0  # a peak there stands this far above the pitches around it
AROUND_HZ = 20.0
APART_HZ = 4.0
CLEAN_FROM_HZ, CLEAN_UP_TO_HZ = 40.0, 1000.0  # where nothing else may be for the quick way
FAINTEST_DB = 30.0  # below the strongest: a leak of it, or not worth playing against
MOST_PEAKS = 5
FORETOLD = 0.7  # see `_foretold`: under this a "tone" is mostly noise, and playing on it adds sound


def new_hums(noise: np.ndarray, first_sample: int, rate: int, known: list[float] = (),
             band: tuple[float, float] = (LOWEST_HZ, HIGHEST_HZ)) -> list[Hum]:
    """The hums in `noise`, `TAKE_SEC` of the room with the Mac's own sound taken off, but for those `known`, at the
    pitches of `band`."""
    low, high = band
    hums: list[Hum] = []

    def new(hz: float) -> bool:
        return all(abs(hz - other) > SAME_HZ for other in [*known, *(hum.hz for hum in hums)])

    for found in find_tones(noise, rate, low_hz=low, high_hz=high):
        hz = found["frequency_hz"]
        if new(hz) and (hum := _held(noise, first_sample, rate, hz, _whole)):
            if stands_out_db(noise, hz, rate) >= STANDS_OUT_DB:
                hums.append(hum)
    for hz in peaks_between(noise, rate, band):
        if new(hz) and (hum := _held(noise, first_sample, rate, hz, _where_quiet)):
            if low <= hum.hz <= high and new(hum.hz):
                hums.append(hum)
    return [hum for hum in hums if _foretold(noise, first_sample, rate, hum.hz) >= FORETOLD]


def _foretold(noise: np.ndarray, first_sample: int, rate: int, hz: float) -> float:
    """How much of what is heard at `hz` in one second was already there two seconds before: what an anti-tone, which
    is made from the past, has to go on. A hum gives near 1, a peak in rushing noise much less. Medians, so that words
    and notes in some of the seconds do not count."""
    size = rate
    heard = np.array([reading(noise[at : at + size], first_sample + at, rate, hz)[0]
                      for at in range(0, noise.size - size + 1, size)])
    return float(np.median(np.real(heard[2:] * np.conj(heard[:-2]))) / max(np.median(np.abs(heard) ** 2), 1e-24))


def clean_hum(noise: np.ndarray, first_sample: int, rate: int,
              saved: Callable[[float], object] = lambda hz: None) -> Hum | None:
    """The one tone in `noise`, `QUICK_SEC` of a quiet room, if it and its harmonics are clearly all there is,
    and it is dead steady.

    Outside `LOWEST_HZ` to `HIGHEST_HZ` only a `saved` pitch counts.

    At a pitch with a `saved` setting it need only hold, as after long listening: other sounds do not matter, since
    the listener has had this one quietened before.
    """
    window = np.hanning(noise.size)
    level = np.abs(np.fft.rfft(noise * window, 4 * noise.size))
    bin_hz = rate / (4 * noise.size)
    low, high, top = (int(hz / bin_hz) for hz in (LOWEST_HZ, HIGHEST_HZ, CLEAN_UP_TO_HZ))
    for start, end in ((int(TRY_LOWEST_HZ / bin_hz), int(TRY_HIGHEST_HZ / bin_hz)), (low, high)):
        peak = start + int(np.argmax(level[start:end]))  # a louder hum out of reach does not hide a saved one within it
        if saved(peak * bin_hz):
            return _in_range(_held(noise, first_sample, rate, float(peak * bin_hz), _whole), TRY_LOWEST_HZ,
                             TRY_HIGHEST_HZ)
    others = level[int(CLEAN_FROM_HZ / bin_hz):top].copy()
    apart = int(APART_HZ / bin_hz)
    for times in range(1, int(CLEAN_UP_TO_HZ / (peak * bin_hz)) + 1):  # its own harmonics are part of the hum
        at = times * peak - int(CLEAN_FROM_HZ / bin_hz)
        others[max(at - apart, 0) : at + apart] = 0.0
    if level[peak] < others.max() * 10.0 ** (QUICK_ABOVE_DB / 20.0):
        return None
    return _in_range(_held(noise, first_sample, rate, float(peak * bin_hz), _whole, QUICK_AGREE))


def _in_range(hum: Hum | None, lowest: float = LOWEST_HZ, highest: float = HIGHEST_HZ) -> Hum | None:
    return hum if hum and lowest <= hum.hz <= highest else None


def peaks_between(noise: np.ndarray, rate: int,
                  band_hz: tuple[float, float] = (LOWEST_HZ, HIGHEST_HZ)) -> list[float]:
    """The pitches that stand out even in the quieter moments, strongest first."""
    size = int(SPECTRUM_SEC * rate)
    window = np.hanning(size)
    spectra = [np.abs(np.fft.rfft(noise[start : start + size] * window, 4 * size)) ** 2
               for start in range(0, noise.size - size + 1, rate)]
    level = 10.0 * np.log10(np.percentile(spectra, BETWEEN_PCT, axis=0) + 1e-30)
    bin_hz = rate / (4 * size)
    lowest, around = int(band_hz[0] / bin_hz), int(AROUND_HZ / bin_hz)
    band = level[lowest : int(band_hz[1] / bin_hz) + 1]
    strongest = float(band.max())
    peaks: list[float] = []
    for k in lowest + np.argsort(band)[::-1]:
        if level[k] < max(level[k - 1], level[k + 1]):
            continue
        faint = level[k] < strongest - FAINTEST_DB
        if faint or level[k] - np.median(level[k - around : k + around]) < PEAK_DB or len(peaks) == MOST_PEAKS:
            break
        if all(abs(k * bin_hz - hz) > APART_HZ for hz in peaks):
            peaks.append(float(k * bin_hz))
    return peaks


def _whole(part: np.ndarray, first_sample: int, rate: int, hz: float) -> complex:
    return reading(part, first_sample, rate, hz)[0]


def _where_quiet(part: np.ndarray, first_sample: int, rate: int, hz: float) -> complex:
    """The mean of half-second readings, each weighed by how little else sounded."""
    size = int(WINDOW_SEC * rate)
    heard, others = readings(part, first_sample, rate, hz, size, size // 2)
    weights = 1.0 / (others + 1e-12)
    return complex(np.sum(weights * heard) / weights.sum())


def _held(noise: np.ndarray, first_sample: int, rate: int, hz: float, read_part,
          agree: float = AGREE) -> Hum | None:
    """The tone at `hz` if it was there, at one level and timing, through all of `noise`."""
    size = noise.size // PARTS

    def read_all() -> np.ndarray:
        return np.array([read_part(noise[i * size : (i + 1) * size], first_sample + i * size, rate, hz)
                         for i in range(PARTS)])

    for _ in range(2):  # the second time at the pitch the first found
        read = read_all()
        hz += float(np.angle(np.sum(read[1:] * np.conj(read[:-1])))) * rate / (2 * np.pi * size)
    read = read_all()
    typical = complex(np.median(read.real), np.median(read.imag))
    agrees = np.abs(read - typical) < agree * abs(typical)
    if not (agrees[0] and agrees[-1] and agrees.sum() >= PARTS_NEEDED):
        return None
    return Hum(float(hz), typical, float(np.var(read[agrees])))
