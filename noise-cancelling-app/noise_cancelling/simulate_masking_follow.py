"""Should a covering sound rise with the talk or music it covers? Start at `main`.

    python -m noise_cancelling.simulate_masking_follow      # needs ffmpeg with flite; plays nothing

Talk, made-up music and sharp sounds over a faint rush, at the listener. A covering noise is added either at one
level, or following how loud the Mac's microphone hears the room, `LAG_SEC` late. The app's own noise is assumed
to be taken off the microphone perfectly. "Sticks out" is the share of the time with a sound in it that the
sound's A-weighted level is above that of the rush and the covering noise together. It is a stand-in for what a
person notices, not a measure of it.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import bilinear_zpk, sosfilt, zpk2sos

from noise_cancelling.masking.sounds import RATE as MASK_RATE
from noise_cancelling.masking.sounds import room_shape, shaped_noise, target
from noise_cancelling.simulate_always_on_through import RATE as SCENE_RATE
from noise_cancelling.simulate_always_on_through import music, speech

SECONDS = 60
FRAME_SEC = 0.02
LAG_SEC = 0.06  # microphone to speakers, a little above the 52 ms measured on Core Audio
ATTACK_SEC, RELEASE_SEC = 0.05, 1.5
EVENT_DB = 12.0  # the sounds' level over the rush while they are on
CAP_DB = 15.0  # the covering noise never goes further above the rush than this
FIXED_DB = (0, 3, 6, 9, 12, 15)  # covering noise over the rush
FOLLOW_DB = (-6, -3, 0, 3)  # covering noise against the sound heard; never under `FLOOR_DB` over the rush
FLOOR_DB = 0


def a_filter() -> np.ndarray:
    poles = -2 * np.pi * np.array([20.6, 20.6, 107.7, 737.9, 12194, 12194])
    sos = zpk2sos(*bilinear_zpk([0, 0, 0, 0], poles, (2 * np.pi * 12194) ** 2, MASK_RATE))
    at_1k = np.abs(np.prod([np.polyval(s[:3], z) / np.polyval(s[3:], z)
                            for s in sos for z in [np.exp(2j * np.pi * 1000 / MASK_RATE)]]))
    sos[0, :3] /= at_1k
    return sos


def frames(sound: np.ndarray) -> np.ndarray:
    """A-weighted power of each frame."""
    size = int(FRAME_SEC * MASK_RATE)
    heard = sosfilt(a_filter(), sound)
    return np.mean(heard[: len(heard) // size * size].reshape(-1, size) ** 2, axis=1)


def at_level(sound: np.ndarray, db: float, on: np.ndarray | None = None) -> np.ndarray:
    power = frames(sound)
    return sound * 10 ** (db / 20) / np.sqrt(np.mean(power if on is None else power[on]))


def upsample(sound: np.ndarray) -> np.ndarray:
    times = np.arange(len(sound) * MASK_RATE // SCENE_RATE) * SCENE_RATE / MASK_RATE
    return np.interp(times, np.arange(len(sound)), sound)


def scenes(rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Each sound alone, with the gaps a room has."""
    size = SECONDS * MASK_RATE
    t = np.arange(size) / MASK_RATE
    spoken = upsample(speech(SECONDS, 1)) * (t % 12 < 8)  # sentences, then a pause
    played = upsample(music(SECONDS, 1)) * (t % 20 < 15)
    sharp = np.zeros(size)
    for start in rng.integers(0, size - MASK_RATE, SECONDS // 3):
        length = int(rng.uniform(0.03, 0.3) * MASK_RATE)
        sharp[start : start + length] += rng.standard_normal(length) * np.exp(-5 * np.arange(length) / length)
    return {"talk": spoken, "music": played, "sharp sounds": sharp}


def follow(heard_db: np.ndarray, offset_db: float) -> np.ndarray:
    """The covering noise's level for each frame, from what had been heard `LAG_SEC` before."""
    lag = round(LAG_SEC / FRAME_SEC)
    wanted = np.clip(np.concatenate([np.full(lag, -np.inf), heard_db[:-lag]]) + offset_db, FLOOR_DB, CAP_DB)
    level, out = FLOOR_DB, np.empty_like(wanted)
    for i, want in enumerate(wanted):
        level += (want - level) * (1 - np.exp(-FRAME_SEC / (ATTACK_SEC if want > level else RELEASE_SEC)))
        out[i] = level
    return out


def try_scene(sound: np.ndarray, rush: np.ndarray, noise: np.ndarray) -> list[dict]:
    size = int(FRAME_SEC * MASK_RATE)
    on = frames(sound) > 1e-4 * np.max(frames(sound))
    sound = at_level(sound, EVENT_DB, on)
    events, bed = frames(sound), frames(rush)
    heard_db = 10 * np.log10(frames(sound + rush) + 1e-20)
    unit = frames(noise)
    levels = [("none", None)]
    levels += [(f"one level, {db:+d} dB", np.full(len(events), float(db))) for db in FIXED_DB]
    levels += [(f"follows, {db:+d} dB", follow(heard_db, db)) for db in FOLLOW_DB]
    rows = []
    for name, level in levels:
        cover = np.zeros_like(events) if level is None else unit * 10 ** (level / 10)
        total = frames(rush + (0 if level is None else noise * np.repeat(10 ** (level / 20), size)))
        rows.append({
            "name": name,
            "out": float(np.mean(events[on] > (bed + cover)[on])),
            "louder": float(10 * np.log10(np.mean(total) / np.mean(bed))),
            "quiet": float(10 * np.log10(np.median(total[~on]) / np.median(bed))),
            "swing": 0.0 if level is None else float(np.percentile(level, 95) - np.percentile(level, 5)),
        })
    return rows


def main() -> None:
    rng = np.random.default_rng(3)
    size = SECONDS * MASK_RATE
    pink = np.fft.irfft(np.fft.rfft(rng.standard_normal(size)) / np.sqrt(np.arange(size // 2 + 1) + 30), n=size)
    rush = at_level(pink, 0.0)
    for name, sound in scenes(rng).items():
        heard = sound + rush * np.std(sound) / np.std(rush) / 4
        noise = np.resize(shaped_noise(target(room_shape(heard)), rng)[:, 0], size)
        print(f"\n{name}\n{'covering noise':22} sticks out   louder overall   louder in the gaps   swing")
        for row in try_scene(sound, rush, at_level(noise, 0.0)):
            print(f"{row['name']:22} {row['out']:9.0%} {row['louder']:12.1f} dB {row['quiet']:15.1f} dB "
                  f"{row['swing']:7.0f} dB")


if __name__ == "__main__":
    main()
