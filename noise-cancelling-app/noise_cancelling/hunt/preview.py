"""What a saved spot might sound like with the app on: simulated, never measured. Start at `preview`.

Ear mode runs against the spot's recording on the made-up desk of `simulate_live_ears`, with tones too deep for the
Mac's speakers left alone. The two clips are the sound at one ear without and with the anti-tones, the one that gains
less, and both are turned up by the same amount: what differs between them is what the simulation did.
"""

from __future__ import annotations

import base64

import numpy as np
from scipy.signal import resample_poly

from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.hunt.hums import PITCH_LOW_HZ

CLIP_SEC = 10.0
SECONDS, SETTLE = 30.0, 12.0  # of cancelling, and how much of it is left out
AUDIBLE_DB = 3.0  # a hum that loses less than this is not worth listening for
LOUDNESS, PEAK = 0.1, 0.7  # of full scale: what the clips are turned up to, and the most a sample may reach


class Speakers(desk.Rig):
    """The desk, with speakers that are given no tone too deep for them."""

    def find_tones(self, listen_sec: float, max_tones: int, floor_db: float = 20.0) -> list[float]:
        self.frequencies = [f for f in super().find_tones(listen_sec, max_tones, floor_db) if f >= PITCH_LOW_HZ]
        return self.frequencies


def preview(samples: np.ndarray, rate: int) -> dict:
    """`before` and `after` as 16-bit sound at `rate` in base64, and what to say about them."""
    samples = np.asarray(samples, dtype=float) - np.mean(samples)
    low = resample_poly(samples, desk.RATE, rate)
    rig, scored, stopped = desk.play(low, desk.Settings(seconds=SECONDS, settle=SETTLE), Speakers)
    before, anti, words = low, np.zeros(low.size), "No hum the app would take here: before and after are the same."
    if scored is not None and scored.stop - scored.start >= CLIP_SEC * desk.RATE:
        ears = {ear: desk.scores(rig.noise[ear][scored], rig.noise[ear][scored] + rig.anti[ear][scored],
                                 rig.frequencies[0]) for ear in desk.EARS}
        ear = min(ears, key=lambda one: ears[one]["main_tone"])
        clip = slice(scored.stop - int(CLIP_SEC * desk.RATE), scored.stop)
        scale = np.dot(rig.source[: low.size], low) / np.dot(low, low)  # the desk's loudness over the recording's
        gain = desk.NOISE[ear][0] * scale
        before, anti = rig.noise[ear][clip] / gain, rig.anti[ear][clip] / gain
        words = _words(rig.frequencies[0], ears[ear])
    if stopped and scored is not None:
        words += " The app would have stopped itself partway."
    high = np.resize(samples - resample_poly(low, rate, desk.RATE)[: samples.size], samples.size)
    clips = [resample_poly(x, rate, desk.RATE) for x in (before, before + anti)]
    clips = [x + np.resize(high, x.size) for x in clips]  # what the desk's low rate leaves out, the same in both
    most = max(max(np.abs(x).max() for x in clips), 1e-12)
    turned = min(LOUDNESS / max(np.sqrt(np.mean(clips[0] ** 2)), 1e-12), PEAK / most)
    packed = [base64.b64encode((x * turned * 32767).astype("<i2").tobytes()).decode() for x in clips]
    return {"rate": rate, "before": packed[0], "after": packed[1], "words": words}


def _words(hz: float, score: dict) -> str:
    hardly = " You are unlikely to hear a difference." if score["main_tone"] < AUDIBLE_DB else ""
    return (f"Simulated: the {hz:.0f} Hz hum gets {_change(score['main_tone'], 'dB', 'fainter', 'louder')}, "
            f"the whole sound {_change(score['whole_a'], 'dB(A)', 'quieter', 'louder')}.{hardly}")


def _change(db: float, unit: str, down: str, up: str) -> str:
    return f"{abs(db):.1f} {unit} {down if db >= 0 else up}"
