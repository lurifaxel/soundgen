"""The masking sounds, shaped to the noise that was heard. Start at `make_sounds`.

Each sound is a stereo loop that repeats without a seam, scaled so that its A-weighted level is 1.
"""

from __future__ import annotations

import numpy as np

RATE = 48_000
LOOP_SEC = 32
NAMES = ("soft noise", "rain", "waves")
# Third-octave band centres. The MacBook's speakers are weak below about 90 Hz.
BANDS_HZ = 1000 * 2.0 ** (np.arange(-10, 11) / 3)
DEPTH_DB = 30  # no band is shaped further than this under the strongest
SOFTEN_DB_PER_OCTAVE = 3  # taken off above 2 kHz, where a copy of the noise turns harsh
LOW_DB_PER_OCTAVE = 9  # taken off below 200 Hz, which the speakers play badly
# A rumble is not played further above the middle than this: it would use up the loudness unheard, and clip.
RUMBLE_DB = 6


def room_shape(recording: np.ndarray, rate: int = RATE) -> np.ndarray:
    """The level of each band in `recording`, as dB per Hz."""
    size = 1 << 14
    window = np.hanning(size)
    starts = range(0, len(recording) - size + 1, size // 2)
    # The median over time, so that a knock or a few words do not shape the sound.
    power = np.median([np.abs(np.fft.rfft(recording[s:s + size] * window)) ** 2 for s in starts], axis=0)
    power = power / (rate * np.sum(window**2))
    hz = np.fft.rfftfreq(size, 1 / rate)
    edge = 2 ** (1 / 6)
    bands = [power[(hz >= c / edge) & (hz < c * edge)].mean() for c in BANDS_HZ]
    return 10 * np.log10(np.asarray(bands) + 1e-20)


def pink_shape() -> np.ndarray:
    """Used when nothing was heard."""
    return -10 * np.log10(BANDS_HZ / BANDS_HZ[0])


def target(shape_db: np.ndarray) -> np.ndarray:
    """What to play, from what was heard: the same shape, no deep holes, softer at the top."""
    shape = np.maximum(shape_db, shape_db.max() - DEPTH_DB)
    middle = np.max(shape[(BANDS_HZ >= 400) & (BANDS_HZ <= 2500)])
    shape = np.minimum(shape, middle + RUMBLE_DB)
    shape = np.convolve(np.pad(shape, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    shape = shape - LOW_DB_PER_OCTAVE * np.maximum(np.log2(200 / BANDS_HZ), 0)
    return shape - SOFTEN_DB_PER_OCTAVE * np.maximum(np.log2(BANDS_HZ / 2000), 0)


def shaped_noise(shape_db: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Noise with that shape, two independent channels, repeating after `LOOP_SEC`."""
    size = LOOP_SEC * RATE
    hz = np.fft.rfftfreq(size, 1 / RATE)
    log_hz = np.log2(np.maximum(hz, 1.0))
    level = np.interp(log_hz, np.log2(BANDS_HZ), shape_db - shape_db.max())
    level -= 24 * np.maximum(np.log2(BANDS_HZ[0]) - log_hz, 0)  # fall away below the lowest band
    level -= 12 * np.maximum(log_hz - np.log2(BANDS_HZ[-1]), 0)  # and above the highest
    gain = 10 ** (level / 20)
    gain[0] = 0
    spectrum = gain[:, None] * (rng.standard_normal((hz.size, 2)) + 1j * rng.standard_normal((hz.size, 2)))
    return np.fft.irfft(spectrum, n=size, axis=0)


def make_sounds(shape_db: np.ndarray, seed: int = 1) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    played = target(shape_db)
    sounds = (shaped_noise(played, rng), rain(played, rng), waves(played, rng))
    return {name: (sound / a_rms(sound)).astype(np.float32) for name, sound in zip(NAMES, sounds, strict=True)}


def rain(shape_db: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A brighter bed of noise with drops on it."""
    bright = shape_db + np.interp(np.log2(BANDS_HZ), np.log2([100, 500, 3000, 10_000]), [-6, -2, 6, 2])
    bed = shaped_noise(bright, rng)
    bed /= a_rms(bed)
    drops = np.zeros_like(bed)
    size = len(drops)
    for start in rng.integers(0, size, LOOP_SEC * 45):  # 45 drops a second
        length = int(rng.uniform(0.004, 0.02) * RATE)
        t = np.arange(length) / RATE
        drop = np.sin(2 * np.pi * rng.uniform(1200, 5000) * t) * np.exp(-t / (length / RATE / 5))
        drop *= np.minimum(t / 0.001, 1)  # no click at the front
        where = (start + np.arange(length)) % size
        drops[where, rng.integers(2)] += drop * rng.lognormal(0, 0.6)
    return bed + 0.5 * drops / a_rms(drops)


def waves(shape_db: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Noise that swells and falls back, never to silence, or the noise would come through."""
    low, high = shaped_noise(shape_db, rng), shaped_noise(shape_db + 4 * np.log2(BANDS_HZ / 1000), rng)
    t = np.arange(len(low)) / RATE
    # Whole numbers of waves in the loop, 8 and 11 seconds or so, so that they do not come in step.
    swell = 0.5 - 0.3 * np.cos(2 * np.pi * 4 * t / LOOP_SEC) - 0.2 * np.cos(2 * np.pi * 3 * t / LOOP_SEC + 1)
    swell = np.clip(swell, 0, 1)[:, None]
    return (0.45 + 0.55 * swell) * low / a_rms(low) + 0.4 * swell**3 * high / a_rms(high)


def a_weight(hz: np.ndarray) -> np.ndarray:
    """How strongly the ear hears each frequency at quiet levels (the A curve), 1 at 1 kHz."""
    f2 = np.asarray(hz, float) ** 2
    response = 12194**2 * f2**2 / (
        (f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))
    return response / 0.7943


def a_rms(sound: np.ndarray) -> float:
    weight = a_weight(np.fft.rfftfreq(len(sound), 1 / RATE))
    power = np.abs(np.fft.rfft(sound, axis=0)) ** 2 * weight[:, None] ** 2
    power[1 : (len(sound) + 1) // 2] *= 2
    return float(np.sqrt(power.sum() / len(sound) ** 2 / sound.shape[1]))
