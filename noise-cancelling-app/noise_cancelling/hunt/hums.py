"""What hums are in the sound the phone hears, and could the app make it quieter? Start at `look`.

The tones and the share of the sound are `listen/hum_check.py`'s. The verdict is for the spot the phone is at, and
says what a listener there might notice: the whole sound quieter, or only the drone fainter.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.listen.hum_check import SILENT, Result, a_weight, check, stands_out_db
from noise_cancelling.listen.tones import find_tones

PITCH_LOW_HZ, PITCH_HIGH_HZ = 88.0, 455.0  # 90 to 450 Hz, with room for what a measurement is off by
TAKEN_DOWN_DB = 10.0  # what a cancelled tone loses (2026-12-25_15-10_which_home_hums_would_sound_quieter.md)
CLEARLY_DB, PARTLY_DB = 3.0, 1.0  # dB(A) off the whole sound; 3 needs the tones to be 55% of it
MOST_TONES = 5  # as many as a live run takes
NOW_SEC, VERDICT_SEC = 2.0, 8.0
DRONE_DB = 6.0  # a tone this far above the noise around it is heard by itself
HIGHEST_HZ = 900.0  # tones up to here may work (2026-12-27_10-00_how_high_can_a_tone_go.md)
PARTS, MOSTLY = 4, 3  # a wandering drone is one heard in this many of the parts
# Talk: the level from 300 to 3400 Hz, 20 times a second, spread this far between its quiet and loud moments.
TALK_LOW_HZ, TALK_HIGH_HZ, TALK_DB = 300.0, 3400.0, 9.0
TALKING = "Someone's talking, or another sound comes and goes. Try again when it's quiet."
WAITING = {"level": "waiting", "words": "Listening… hold still for a few seconds."}


def look(samples: np.ndarray, sample_rate: int) -> dict:
    """The hums heard just now, strongest first, and the verdict on the last few seconds."""
    recent = samples[-int(VERDICT_SEC * sample_rate):]
    verdict = judge(recent, sample_rate)
    return {"tones": heard_now(samples, sample_rate), "verdict": verdict}


def heard_now(samples: np.ndarray, sample_rate: int) -> list[dict]:
    """The tones of the last two seconds, for walking towards one: pitch and level in dB of full scale."""
    now = samples[-int(NOW_SEC * sample_rate):]
    if now.size < sample_rate or np.abs(now).max() < SILENT:
        return []
    return [{"hz": round(t["frequency_hz"], 1), "db": round(t["magnitude_dbfs"], 1),
             "reachable": PITCH_LOW_HZ <= t["frequency_hz"] <= PITCH_HIGH_HZ}
            for t in find_tones(now, sample_rate, max_tones=6)]


def judge(samples: np.ndarray, sample_rate: int) -> dict:
    """Is there something here a listener would notice the app taking away? Levels, best first:
    "clearly" and "partly" (the whole sound gets quieter), "try" (only a steady hum gets fainter),
    "maybe" (a hum that wanders or is high, which may not work) and "no"; "talk" when it could not be judged."""
    try:
        result = check(samples, sample_rate)
    except ValueError:
        return dict(WAITING)
    share = reachable_share(result)
    quieter = float(-10.0 * np.log10(1.0 - share * (1.0 - 10.0 ** (-TAKEN_DOWN_DB / 10.0))))
    steady = [t.frequency_hz for t in result.tones if t.steady]
    level, words = _verdict(samples, sample_rate, quieter, steady)
    if unevenness_db(samples, sample_rate) > TALK_DB:  # the numbers below are then spoiled too
        level, words = "talk", TALKING
    return {"level": level, "words": words, "share": round(share, 2), "quieter_db": round(quieter, 1),
            "steady_hz": [round(hz, 1) for hz in steady]}


def unevenness_db(samples: np.ndarray, sample_rate: int) -> float:
    """How much the sound where speech is comes and goes. A hum or a rush stays put; talk does not."""
    size = sample_rate // 20
    frames = samples[: samples.size // size * size].reshape(-1, size) * np.hanning(size)
    hz = np.fft.rfftfreq(size, 1.0 / sample_rate)
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    level = 10.0 * np.log10(power[:, (hz >= TALK_LOW_HZ) & (hz <= TALK_HIGH_HZ)].sum(axis=1) + 1e-20)
    return float(np.percentile(level, 95) - np.percentile(level, 20))


def _verdict(samples: np.ndarray, sample_rate: int, quieter: float, steady: list[float]) -> tuple[str, str]:
    if quieter >= CLEARLY_DB:
        return "clearly", "Worth trying: this could get clearly quieter."
    if quieter >= PARTLY_DB:
        return "partly", "Worth trying: the steady hum could get fainter, and it all a bit quieter."
    if any(_within(hz) and stands_out_db(samples, hz, sample_rate) >= DRONE_DB for hz in steady):
        return "try", "Worth trying: the steady hum could get fainter; the rushing sound stays."
    if _wandering_drone(samples, sample_rate):
        return "maybe", "Maybe worth a try: there is a hum, but it wanders or is high, so it may not work."
    return "no", _why_not(samples, sample_rate, steady)


def _within(hz: float) -> bool:
    return PITCH_LOW_HZ <= hz <= PITCH_HIGH_HZ


def _drones(samples: np.ndarray, sample_rate: int) -> list[float]:
    """The pitches of the tones heard by themselves."""
    return [t["frequency_hz"] for t in find_tones(samples, sample_rate, max_tones=8)
            if stands_out_db(samples, t["frequency_hz"], sample_rate) >= DRONE_DB]


def _wandering_drone(samples: np.ndarray, sample_rate: int) -> bool:
    """A hum in reach most of the time, even if its pitch or level does not hold."""
    parts = np.array_split(samples, PARTS)
    return sum(any(PITCH_LOW_HZ <= hz <= HIGHEST_HZ for hz in _drones(part, sample_rate)) for part in parts) >= MOSTLY


def _why_not(samples: np.ndarray, sample_rate: int, steady: list[float]) -> str:
    drones = _drones(samples, sample_rate)
    if any(hz < PITCH_LOW_HZ for hz in drones):
        return "Not this one: its hum is too deep for the Mac's speakers."
    if any(hz > HIGHEST_HZ for hz in drones):
        return "Not this one: its tone is too high to cancel."
    if not steady and drones:
        return "Not yet: the tone comes and goes. If you just moved, hold still and look again."
    return "Nothing to gain here: no hum that stands out. Try where a hum bothers you."


def reachable_share(result: Result) -> float:
    """How much of the sound, as ears weigh it, is in steady tones at pitches the app can reach."""
    steady = [t for t in result.tones if t.steady]
    power = [float(a_weight(t.frequency_hz)) * t.amplitude**2 for t in steady]
    within = [p for t, p in zip(steady, power, strict=True) if PITCH_LOW_HZ <= t.frequency_hz <= PITCH_HIGH_HZ]
    within = sorted(within, reverse=True)[:MOST_TONES]
    return result.share * sum(within) / sum(power) if power else 0.0
