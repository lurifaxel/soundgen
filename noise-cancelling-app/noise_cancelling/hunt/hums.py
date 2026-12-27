"""What hums are in the sound the phone hears, and could the app make it quieter? Start at `look`.

The tones and the share of the sound are `listen/hum_check.py`'s; the verdict is about the whole sound.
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
    """Can the whole sound here be made clearly quieter, partly, or not?"""
    try:
        result = check(samples, sample_rate)
    except ValueError:
        return dict(WAITING)
    share = reachable_share(result)
    quieter = float(-10.0 * np.log10(1.0 - share * (1.0 - 10.0 ** (-TAKEN_DOWN_DB / 10.0))))
    level, words = _words(result, share, quieter)
    drone = _drone(samples, sample_rate, result) if level == "no" else ""
    if drone:  # "you would hardly notice" is then not true
        words = words.replace(", so you would hardly notice", "")
    return {"level": level, "words": words, "drone": drone, "share": round(share, 2), "quieter_db": round(quieter, 1),
            "steady_hz": [round(t.frequency_hz, 1) for t in result.tones if t.steady]}


def reachable_share(result: Result) -> float:
    """How much of the sound, as ears weigh it, is in steady tones at pitches the app can reach."""
    steady = [t for t in result.tones if t.steady]
    power = [float(a_weight(t.frequency_hz)) * t.amplitude**2 for t in steady]
    within = [p for t, p in zip(steady, power, strict=True) if PITCH_LOW_HZ <= t.frequency_hz <= PITCH_HIGH_HZ]
    within = sorted(within, reverse=True)[:MOST_TONES]
    return result.share * sum(within) / sum(power) if power else 0.0


def _drone(samples: np.ndarray, sample_rate: int, result: Result) -> str:
    """The second line: the whole sound stays as loud, but a tone heard by itself can still be taken down."""
    heard = any(t.steady and PITCH_LOW_HZ <= t.frequency_hz <= PITCH_HIGH_HZ
                and stands_out_db(samples, t.frequency_hz, sample_rate) >= DRONE_DB for t in result.tones)
    return "But the drone should get fainter; the rest stays." if heard else ""


def _words(result: Result, share: float, quieter: float) -> tuple[str, str]:
    if quieter >= CLEARLY_DB:
        return "clearly", f"Yes: it should get clearly quieter. The hum is {share:.0%} of the sound here."
    if quieter >= PARTLY_DB:
        return "partly", f"Partly: the hum can go, but it is only {share:.0%} of the sound and the rest stays."
    if share > 0.01:
        return "no", f"No: the hum is only {share:.0%} of the sound here, so you would hardly notice."
    if any(t.steady for t in result.tones):
        return "no", "No: the steady tones here are outside 90 to 450 Hz."
    if result.tones:
        return "no", "No: the tones here come and go. If you just moved, hold still and look again."
    return "no", "No: no steady hum here."
