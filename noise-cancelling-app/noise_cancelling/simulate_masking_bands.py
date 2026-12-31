"""Can a covering noise that follows the room pump less and be quieter? Start at `main`.

    python -m noise_cancelling.simulate_masking_bands      # needs ffmpeg with flite; plays nothing

The same stand-in sounds as `simulate_masking_follow`, worked out in third-octave bands. The covering noise is
steady, follows the room as a whole, or follows it band by band, so that it only rises at the pitches where
something is heard. Each rule's strength is then set so that the same share of the sound gets through, and the
rules are compared on how loud and how restless they are. "Gets through" counts, in each band and step of time
where the sound is above the rush, how far it is above the background on a scale from -15 to +15 dB, as speech
intelligibility measures do, and divides the sum with the covering noise by the sum without it.
"""

from __future__ import annotations

from functools import partial

import numpy as np

from noise_cancelling.masking.sounds import BANDS_HZ, a_weight, room_shape, shaped_noise, target
from noise_cancelling.masking.sounds import RATE as MASK_RATE
from noise_cancelling.simulate_masking_follow import EVENT_DB, LAG_SEC, SECONDS, at_level, frames, scenes

SIZE = 1024
STEP_SEC = SIZE / MASK_RATE
THROUGH = (0.6, 0.45)  # the shares of the sound let through at which the rules are compared


def bands(sound: np.ndarray) -> np.ndarray:
    """A-weighted power of each third-octave band (columns) in each step of time."""
    steps = sound[: len(sound) // SIZE * SIZE].reshape(-1, SIZE) * np.hanning(SIZE)
    hz = np.fft.rfftfreq(SIZE, 1 / MASK_RATE)
    power = np.abs(np.fft.rfft(steps, axis=1)) ** 2 * a_weight(hz) ** 2
    edge = 2 ** (1 / 6)
    # The lowest bands are narrower than one bin, so each takes at least the nearest.
    picks = [np.flatnonzero((hz >= c / edge) & (hz < c * edge)) for c in BANDS_HZ]
    picks = [p if p.size else np.array([np.argmin(np.abs(hz - c))]) for p, c in zip(picks, BANDS_HZ, strict=True)]
    return np.stack([power[:, p].sum(axis=1) for p in picks], axis=1) / SIZE**2


def smooth(wanted: np.ndarray, attack: float, release: float) -> np.ndarray:
    level, out = wanted[0] * 0, np.empty_like(wanted)
    up, down = 1 - np.exp(-STEP_SEC / attack), 1 - np.exp(-STEP_SEC / release)
    for i, want in enumerate(wanted):
        level = level + (want - level) * np.where(want > level, up, down)
        out[i] = level
    return out


def rule(heard: np.ndarray, unit: np.ndarray, strength: float, per_band: bool, attack: float, release: float,
         cap: float) -> np.ndarray:
    """The covering noise's gain in dB for each step and band, never under 0 (as loud as the rush)."""
    if not per_band:
        heard, unit = heard.sum(axis=1, keepdims=True), np.broadcast_to(unit.sum(), (1, 1))
    over = 10 * np.log10(heard / unit + 1e-12) + strength
    lag = max(1, round(LAG_SEC / STEP_SEC))
    wanted = np.clip(np.concatenate([np.zeros((lag, over.shape[1])), over[:-lag]]), 0, cap)
    return smooth(wanted, attack, release)


def steady(heard: np.ndarray, unit: np.ndarray, strength: float) -> np.ndarray:
    return np.full((len(heard), 1), strength)


RULES = {
    "steady": (steady, 0.0, 30.0),
    "follows, fast (as before)": (partial(rule, per_band=False, attack=0.05, release=1.5, cap=15), -15.0, 15.0),
    "follows, slow": (partial(rule, per_band=False, attack=0.5, release=4.0, cap=15), -15.0, 15.0),
    "by band, fast": (partial(rule, per_band=True, attack=0.05, release=1.5, cap=18), -15.0, 18.0),
    "by band, slow": (partial(rule, per_band=True, attack=0.5, release=4.0, cap=18), -15.0, 18.0),
}


def measure(gain: np.ndarray, sound: np.ndarray, bed: np.ndarray, unit: np.ndarray, on: np.ndarray) -> dict:
    cover = unit * 10 ** (gain / 10)
    present = (sound > bed) & on[:, None]

    def clear(over: np.ndarray) -> float:
        snr = 10 * np.log10(sound[present] / over[present])
        return float(np.clip((snr + 15) / 30, 0, 1).sum())

    total = (bed + cover).sum(axis=1)
    level = 10 * np.log10(cover.sum(axis=1))
    half = round(0.5 / STEP_SEC)
    return {
        "through": clear(bed + cover) / clear(bed),
        "louder": float(10 * np.log10(total.mean() / bed.sum(axis=1).mean())),
        "gaps": float(10 * np.log10(np.median(total[~on]) / np.median(bed.sum(axis=1)))),
        "swing": float(np.percentile(level, 95) - np.percentile(level, 5)),
        "change": float(np.percentile(np.abs(level[half:] - level[:-half]), 95)),
    }


def matched(run, low: float, high: float, share: float) -> tuple[float, dict] | None:
    """The weakest strength of a rule that lets no more than `share` through, if any does."""
    if run(high)["through"] > share:
        return None
    for _ in range(12):
        middle = (low + high) / 2
        low, high = (middle, high) if run(middle)["through"] > share else (low, middle)
    return high, run(high)


def scene(name: str, sound: np.ndarray, rush: np.ndarray, rng: np.random.Generator) -> None:
    size = SECONDS * MASK_RATE
    frame_on = frames(sound) > 1e-4 * np.max(frames(sound))
    sound = at_level(sound, EVENT_DB, frame_on)
    noise = at_level(np.resize(shaped_noise(target(room_shape(sound + rush / 4)), rng)[:, 0], size), 0.0)
    events, bed, unit_steps = bands(sound), bands(rush), bands(noise)
    unit = unit_steps.mean(axis=0)
    total = events.sum(axis=1)
    on = total > 1e-4 * total.max()
    heard = bands(sound + rush)
    for share in THROUGH:
        print(f"\n{name}: {share:.0%} of the sound gets through\n"
              f"{'covering noise':28} louder   in the gaps   swing   change in half a second")
        for title, (make, low, high) in RULES.items():
            found = matched(lambda s, make=make: measure(make(heard, unit, s), events, bed, unit_steps, on),
                            low, high, share)
            if found is None:
                print(f"{title:28} cannot get there")
                continue
            row = found[1]
            print(f"{title:28} {row['louder']:5.1f} dB {row['gaps']:8.1f} dB {row['swing']:7.0f} dB "
                  f"{row['change']:10.0f} dB")


def main() -> None:
    rng = np.random.default_rng(3)
    size = SECONDS * MASK_RATE
    pink = np.fft.irfft(np.fft.rfft(rng.standard_normal(size)) / np.sqrt(np.arange(size // 2 + 1) + 30), n=size)
    rush = at_level(pink, 0.0)
    for name, sound in scenes(rng).items():
        scene(name, sound, rush, rng)


if __name__ == "__main__":
    main()
