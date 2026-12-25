"""How much quieter would a home hum sound if the app took its tones down? Start at `judge`.

Three measures, before and after: the A-weighted level, the loudness in sones (ISO 532-1, only if
`mosqito` is installed) and how far the loudest tone stands out of the noise around it. The hums are
made-up examples with stated levels, or recordings given with `--wav` (scaled to 35 dB(A), since the
microphone's own scale is not known). The dB taken off each tone are the worse ear's medians of
`simulate_drift` with the head up close; 300 Hz is taken as 200 Hz.

    python -m noise_cancelling.simulate_home_hums [--wav recording.wav ...]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from noise_cancelling.listen.hum_check import check, read

RATE = 48_000
SECONDS = 4
P0 = 20e-6  # 0 dB SPL, in pascal
SCALE_DBA = 35.0  # what a recording is taken to be
BAND_HZ = 100.0  # the ear's critical band at low pitches
# Up to this pitch, dB the app takes off a tone: (Hz, Mac speakers, two speakers beside the head)
REMOVED = ((160.0, 10.0, 13.0), (320.0, 7.0, 11.0))
LOWEST_HZ = 90.0
# name: (tones as (Hz, dB SPL), the rest of the noise in dB(A), its band in Hz)
EXAMPLES = {
    "buzz from mains gear": (((100, 50), (200, 42), (300, 36)), 22.0, (100, 4000)),
    "vibrating air pump": (((100, 52), (200, 38)), 30.0, (100, 4000)),
    "fridge compressor": (((100, 45), (200, 38)), 35.0, (100, 750)),
    "fan or ventilation": (((100, 40),), 38.0, (100, 4000)),
}


def a_factor(hz: np.ndarray) -> np.ndarray:
    """The A curve, as a factor on amplitude."""
    f2 = np.square(np.asarray(hz, dtype=float))
    gain = 12194.0**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194.0**2))
    return gain * 10.0 ** (2.0 / 20.0)


def dba(pascal: np.ndarray) -> float:
    spectrum = np.fft.rfft(pascal) * a_factor(np.fft.rfftfreq(pascal.size, 1 / RATE))
    return float(10 * np.log10(np.mean(np.fft.irfft(spectrum, pascal.size) ** 2) / P0**2))


def example(tones: tuple, rest_dba: float, band: tuple[float, float], seed: int = 1) -> np.ndarray:
    """A made-up hum, in pascal."""
    size = RATE * SECONDS
    hz = np.fft.rfftfreq(size, 1 / RATE)
    noise = np.fft.rfft(np.random.default_rng(seed).standard_normal(size))
    noise *= ((hz >= band[0]) & (hz <= band[1])) / np.sqrt(np.maximum(hz, 1.0))  # pink within the band
    rest = np.fft.irfft(noise, size)
    rest *= 10 ** ((rest_dba - dba(rest)) / 20)
    t = np.arange(size) / RATE
    return rest + sum(P0 * 10 ** (db / 20) * np.sqrt(2) * np.sin(2 * np.pi * f * t) for f, db in tones)


def cancel(pascal: np.ndarray, pitches: list[float], column: int) -> np.ndarray:
    """The sound with each tone taken down as far as the speakers of `column` (1 Mac, 2 pair) manage."""
    spectrum = np.fft.rfft(pascal)
    hz = np.fft.rfftfreq(pascal.size, 1 / RATE)
    for pitch in pitches:
        removed = next(row[column] for row in REMOVED if pitch <= row[0])
        spectrum[np.abs(hz - pitch) <= 1.0] *= 10 ** (-removed / 20)
    return np.fft.irfft(spectrum, pascal.size)


def stands_out_db(pascal: np.ndarray, pitch: float) -> float:
    """A tone's level over what the noise in its critical band would mask; below 0 it is hardly heard.

    After ISO/TS 20065, simplified: the noise is the median of the spectrum near the tone.
    """
    window = np.hanning(pascal.size)
    power = np.abs(np.fft.rfft(pascal * window)) ** 2 * 2 / np.sum(window**2) / pascal.size
    hz = np.fft.rfftfreq(pascal.size, 1 / RATE)
    off = np.abs(hz - pitch)
    tone = power[off <= 1.0].sum()
    noise = np.median(power[(off > 2.0) & (off <= BAND_HZ / 2)]) / np.log(2) * BAND_HZ * pascal.size / RATE
    return float(10 * np.log10(tone / max(noise, 1e-30)) + 2.0)


def sones(pascal: np.ndarray) -> float | None:
    try:
        from mosqito import loudness_zwst  # not in requirements: only this script needs it
    except ImportError:
        return None
    return float(loudness_zwst(pascal, RATE, field_type="free")[0])


def judge(pascal: np.ndarray, pitches: list[float]) -> list[str]:
    """One line per speaker setup, for the loudest tone alone (what the app does by default) and all."""
    loudness = sones(pascal)
    lines = []
    for column, speakers in ((1, "Mac"), (2, "pair")):
        for which, chosen in (("one tone", pitches[:1]), ("all tones", pitches)):
            after = cancel(pascal, chosen, column)
            line = f"  {speakers:<5}{which:<10} {dba(pascal) - dba(after):4.1f} dB(A) quieter"
            if loudness:
                line += f", {1 - sones(after) / loudness:4.0%} less loud"
            line += f", loudest tone stands out {stands_out_db(pascal, pitches[0]):3.0f} dB"
            lines.append(line + f" -> {stands_out_db(after, pitches[0]):3.0f} dB")
    return lines


def recording(path: Path) -> tuple[np.ndarray, list[float]]:
    """A recording in pascal at SCALE_DBA, and its steady tones from 90 to 320 Hz, the loudest first."""
    samples, rate = read(path)
    if rate != RATE:
        raise SystemExit(f"{path} is not at {RATE} Hz")
    pitches = [t.frequency_hz for t in check(samples, rate).tones
               if t.steady and LOWEST_HZ <= t.frequency_hz <= REMOVED[-1][0]]
    pascal = samples - samples.mean()
    return pascal * 10 ** ((SCALE_DBA - dba(pascal)) / 20), pitches


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wav", type=Path, nargs="+", default=[])
    args = parser.parse_args(argv)
    for name, spec in EXAMPLES.items():
        pascal = example(*spec)
        print(f"{name}, {dba(pascal):.0f} dB(A)", *judge(pascal, [float(f) for f, _ in spec[0]]), sep="\n")
    for path in args.wav:
        pascal, pitches = recording(path)
        print(f"{path.parent.name} {path.name}", *(judge(pascal, pitches) if pitches else ["  no tone"]), sep="\n")


if __name__ == "__main__":
    main()
