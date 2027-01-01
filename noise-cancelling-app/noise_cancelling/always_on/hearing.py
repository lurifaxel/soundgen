"""What is the app hearing, and why is it not cancelling it? Start at `hearing`.

For the screen and the log, so that nobody sits waiting without knowing what for: the microphone's level, the
loudest low pitches, and for each the reason no anti-tone is on it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.always_on.decide import SAME_HZ, AlwaysOn, Tone
from noise_cancelling.always_on.profile import HIGHEST_HZ, LOWEST_HZ, TRY_HIGHEST_HZ, TRY_LOWEST_HZ
from noise_cancelling.always_on.take import TAKE_SEC

SHOWN = 3
LOOK_HZ = (40.0, 400.0)
APART_HZ = 4.0
FAINTEST_DB = 30.0  # below the loudest: not worth a line
SILENT_DBFS = -90.0  # below any room: the microphone is not delivering sound


@dataclass
class Peak:
    hz: float
    dbfs: float
    why: str


def hearing(app: AlwaysOn, listened_sec: float, why_followed) -> tuple[str, dict]:
    """One line for the screen and the same for the log. `why_followed(tone)` says why a followed hum is silent."""
    sound = app.listened
    level = 20.0 * np.log10(max(float(np.std(sound)) if sound.size else 0.0, 1e-9))
    peaks = [Peak(hz, db, _why(app, hz, listened_sec, why_followed)) for hz, db in _loudest(sound, app.rate)]
    if app.silent_because:
        line = f"waiting: {app.silent_because}" + (" (press o)" if app.silent_because == "switched off" else "")
    elif sound.size and level < SILENT_DBFS:
        line = "the microphone hears nothing: check the Mac's sound input and that Terminal may use the microphone"
    else:
        line = f"listening, microphone at {level:.0f} dB. " + "; ".join(
            f"{p.hz:.0f} Hz {p.dbfs:.0f} dB: {p.why}" for p in peaks)
        line = line.rstrip(". ") + ("" if peaks else ", no tone yet")
    log = {"listened_sec": listened_sec, "level_dbfs": level, "peaks": [vars(p) for p in peaks], "line": line}
    return line, log


def _why(app: AlwaysOn, hz: float, listened_sec: float, why_followed) -> str:
    tone = next((t for t in app.tones if abs(t.hum.hz - hz) <= SAME_HZ), None)
    if tone is not None:
        return why_followed(tone)
    if not TRY_LOWEST_HZ <= hz <= TRY_HIGHEST_HZ:
        return f"outside {TRY_LOWEST_HZ:.0f} to {TRY_HIGHEST_HZ:.0f} Hz, which is all it cancels"
    if not LOWEST_HZ <= hz <= HIGHEST_HZ:
        return f"outside {LOWEST_HZ:.0f} to {HIGHEST_HZ:.0f} Hz: played only where set before, or asked for"
    if listened_sec < TAKE_SEC:
        return f"heard for {listened_sec:.0f} of the {TAKE_SEC} s it needs"
    return "not one level and pitch for long enough, or too faint"


def _loudest(sound: np.ndarray, rate: int) -> list[tuple[float, float]]:
    """(pitch, dB of full scale) of the loudest peaks in the latest few seconds."""
    sound = sound[-4 * rate :]
    if sound.size < rate:
        return []
    window = np.hanning(sound.size)
    size = 4 * sound.size
    level = 2.0 * np.abs(np.fft.rfft(sound * window, size)) / window.sum()
    low, high = (int(hz * size / rate) for hz in LOOK_HZ)
    found: list[tuple[float, float]] = []
    for k in low + np.argsort(level[low:high])[::-1]:
        hz = float(k * rate / size)
        if found and 20.0 * np.log10(max(level[k], 1e-9)) < found[0][1] - FAINTEST_DB:
            break
        if level[k] >= max(level[k - 1], level[k + 1]) and all(abs(hz - other) > APART_HZ for other, _ in found):
            found.append((hz, float(20.0 * np.log10(max(level[k], 1e-9)))))
            if len(found) == SHOWN:
                break
    return found


def why_silent(app: AlwaysOn, tone: Tone, tested, wait: float) -> str:
    """What a hum it has taken on is waiting for. `tested` is what is known of its speakers, `wait` seconds until
    another test."""
    if tone.command:
        return "cancelling it"
    if app.tuning and tone.hum.hz != app.trying:
        return "waiting its turn"
    if tone.hum.lost:
        return "taken, but its timing is lost: listening"
    if any(abs(tone.hum.hz - hz) <= SAME_HZ for hz in app.refused):
        return "left alone, as it got worse"
    if tested is not None:
        return f"left alone, {tested.bad}" if tested.bad else "about to fade in"
    return f"speakers unsure, trying again in {wait:.0f} s" if wait > 0 else "about to try the speakers"
