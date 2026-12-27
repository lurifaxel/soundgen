"""What a Mac can measure of itself for a profile, with its own speakers and microphone: `signal` and `analyse`.

`signal` is under a minute of soft sound; `scripts/mac_profile.py` plays it and records meanwhile. Per speaker,
`analyse` gives the delay to the microphone, the path's level and phase from 80 to 260 Hz (the delay taken out, so
that two runs compare), how much two sweeps differ, and at the loudest an anti-tone may play, how far the level is
from the sweeps' and how much distortion comes with it.

It says nothing of the path from the speakers to the ears, which a start guess is about: that needs the phone.
"""

from __future__ import annotations

import cmath
import math

import numpy as np

from noise_cancelling.listen.readings import demodulate

RATE = 48000
SPEAKERS = ("left", "right")
PITCHES_HZ = (80.0, 100.0, 120.0, 150.0, 200.0, 260.0)
SWEEP_LEVEL, CLICK_LEVEL = 0.03, 0.02  # of full scale
TONE_LEVEL = 0.06  # the loudest an anti-tone may play
SWEEP_HZ, CLICK_HZ = (60.0, 320.0), (500.0, 4000.0)  # the second is for timing, which low tones tell badly
SWEEP_SEC, CLICK_SEC, TONE_SEC, GAP_SEC, QUIET_SEC, FADE_SEC = 6.0, 0.3, 0.8, 0.5, 2.0, 0.05
SWEEPS = 2


def _sweep(low: float, high: float, seconds: float, level: float) -> np.ndarray:
    at = np.arange(int(seconds * RATE)) / RATE
    rate = math.log(high / low) / seconds
    return level * _eased(np.sin(2.0 * np.pi * low * (np.exp(rate * at) - 1.0) / rate))


def _eased(sound: np.ndarray) -> np.ndarray:
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, int(FADE_SEC * RATE)))
    sound = sound.copy()
    sound[: ramp.size] *= ramp
    sound[-ramp.size :] *= ramp[::-1]
    return sound


def _tone(hz: float) -> np.ndarray:
    return TONE_LEVEL * _eased(np.sin(2.0 * np.pi * hz * np.arange(int(TONE_SEC * RATE)) / RATE))


def signal() -> tuple[np.ndarray, list[tuple[str, int, float, int]]]:
    """What to play (samples by left and right), and each part of it: kind, speaker, pitch and first sample."""
    parts = [("click", side, 0.0, _sweep(*CLICK_HZ, CLICK_SEC, CLICK_LEVEL)) for side in (0, 1)]
    parts += [("sweep", side, 0.0, _sweep(*SWEEP_HZ, SWEEP_SEC, SWEEP_LEVEL))
              for _ in range(SWEEPS) for side in (0, 1)]
    parts += [("tone", side, hz, _tone(hz)) for hz in PITCHES_HZ for side in (0, 1)]
    at, marks = int(QUIET_SEC * RATE), []
    length = at + sum(part.size + int(GAP_SEC * RATE) for *_, part in parts)
    out = np.zeros((length, 2), dtype="float32")
    for kind, side, hz, part in parts:
        out[at : at + part.size, side] = part
        marks.append((kind, side, hz, at))
        at += part.size + int(GAP_SEC * RATE)
    return out, marks


def _heard(recorded: np.ndarray, start: int, size: int) -> np.ndarray:
    """What was recorded of a part that began at `start`, and for a gap after it."""
    return recorded[start : start + size + int(GAP_SEC * RATE)]


def _delay(recorded: np.ndarray, start: int, click: np.ndarray) -> int:
    part = _heard(recorded, start, click.size)
    size = part.size + click.size
    match = np.abs(np.fft.irfft(np.fft.rfft(part, size) * np.conj(np.fft.rfft(click, size)), size))
    peak = int(np.argmax(match[: part.size - click.size]))
    if match[peak] <= 8.0 * np.median(match):
        raise RuntimeError("the test sound was not heard: is the volume up and the Mac's own microphone in use?")
    return peak


def _path(recorded: np.ndarray, start: int, sweep: np.ndarray, delay: int) -> list[complex]:
    """The path's complex gain at each pitch, read off one sweep."""
    part = _heard(recorded, start + delay, sweep.size)
    size = 2 * (sweep.size + int(GAP_SEC * RATE))
    sent, got = np.fft.rfft(sweep, size), np.fft.rfft(part, size)
    bins = [round(hz * size / RATE) for hz in PITCHES_HZ]
    return [complex(got[i] / sent[i]) for i in bins]


def analyse(recorded: np.ndarray) -> dict:
    """The profile's measurements from the recording of `signal()`."""
    out, marks = signal()
    found: dict = {side: {"sweeps": [], "tones": {}} for side in SPEAKERS}
    delays: dict[int, int] = {}
    for kind, side, hz, start in marks:
        name = SPEAKERS[side]
        if kind == "click":
            delays[side] = _delay(recorded, start, out[start : start + int(CLICK_SEC * RATE), side].astype(float))
            found[name]["delay_ms"] = 1000.0 * delays[side] / RATE
        elif kind == "sweep":
            sweep = out[start : start + int(SWEEP_SEC * RATE), side].astype(float)
            found[name]["sweeps"].append(_path(recorded, start, sweep, delays[side]))
        else:
            found[name]["tones"][hz] = recorded[start + delays[side] : start + delays[side] + int(TONE_SEC * RATE)]
    quiet = recorded[: int(QUIET_SEC * RATE)]
    result: dict = {"noise_dbfs": [_db(demodulate(quiet, RATE, hz)) for hz in PITCHES_HZ],
                    "pitches_hz": list(PITCHES_HZ)}
    for name, one in found.items():
        paths = np.mean(one["sweeps"], axis=0)
        tones = [_tone_check(one["tones"][hz], hz, abs(path)) for hz, path in zip(PITCHES_HZ, paths, strict=True)]
        result[name] = {
            "delay_ms": one["delay_ms"],
            "level_db": [_db(path) for path in paths],
            "phase_deg": [math.degrees(cmath.phase(path)) for path in paths],
            "sweeps_apart": [float(abs(a - b) / abs(mean)) for a, b, mean in zip(*one["sweeps"], paths, strict=True)],
            "at_limit_off_db": [off for off, _ in tones],
            "distortion": [distortion for _, distortion in tones],
        }
    return result


def _tone_check(heard: np.ndarray, hz: float, gain: float) -> tuple[float, float]:
    """How far the loudest tone came out from what the sweeps say, in dB, and its harmonics as a share of it."""
    middle = heard[heard.size // 8 : -heard.size // 8]
    first = abs(demodulate(middle, RATE, hz))
    harmonics = math.sqrt(sum(abs(demodulate(middle, RATE, hz * n)) ** 2 for n in range(2, 6)))
    return _db(first / max(gain * TONE_LEVEL, 1e-12)), harmonics / max(first, 1e-12)


def _db(value: complex) -> float:
    return 20.0 * math.log10(max(abs(value), 1e-12))


def compare(a: dict, b: dict) -> list[str]:
    """Two results side by side: what differs from `a` to `b`, per speaker and pitch."""
    lines = []
    for name in SPEAKERS:
        lines.append(f"{name} speaker: delay {a[name]['delay_ms']:.1f} and {b[name]['delay_ms']:.1f} ms")
        lines.append("    Hz   level dB    phase deg")
        for i, hz in enumerate(a["pitches_hz"]):
            level = b[name]["level_db"][i] - a[name]["level_db"][i]
            phase = (b[name]["phase_deg"][i] - a[name]["phase_deg"][i] + 180.0) % 360.0 - 180.0
            lines.append(f"  {hz:4.0f}   {level:+8.1f}   {phase:+9.0f}")
    return lines
