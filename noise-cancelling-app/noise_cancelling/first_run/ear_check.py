"""How much quieter one ear is with the anti-tones on than with them off. Start at `check_ear`.

One reading is one moment, and the moments differ a lot: over 100 practice runs a single reading
showed 2 dB more than the run's average at the middle. So the ear is read `ON_READINGS` times,
each after following anew, and the levels are averaged.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from noise_cancelling.ear_session import SETTLE_SEC, follow, hush
from noise_cancelling.first_run.outlook import call
from noise_cancelling.listen.hum_check import a_weight

ON_READINGS = 3
SETTLED_SEC, AGAIN_SEC = 3.0, 1.2  # of following before the first reading, and before each one after it


def check_ear(session, followers: list, side: str, again: Callable, also: Callable | None = None) -> dict:
    """The level of each tone at one ear with the anti-tones on and off.

    `again` keeps the aim up to date. `also`, if given, aims another way to compare with.
    """
    rig = session.rig

    def measure():
        try:
            return _on_and_off()
        finally:
            hush(rig, followers)

    def _on_and_off():
        ons, share = [], 0.0
        for seconds in (SETTLED_SEC, *[AGAIN_SEC] * (ON_READINGS - 1)):
            follow(rig, followers, seconds, again)
            ons.append(np.abs(rig.phone_tones()[0]))
            share = max(share, *(float(np.abs(f.commands(0.0)).max()) / f.limit for f in followers))
        other = None
        if also:
            follow(rig, followers, 3.0, also)
            other = np.abs(rig.phone_tones()[0])
        rig.play(np.zeros((len(followers), 2), dtype=complex))
        rig.sleep(SETTLE_SEC)
        off = [np.abs(rig.phone_tones()[0]) for _ in range(2)]
        return ons, other, off, share

    hush(rig, followers)  # nothing corrects the anti-tones while the person moves the phone
    ons, other, off, share = session.attempt(f"the {side.upper()} ear check", measure,
                                             before=f"Hold the phone at your {side.upper()} ear again and press Enter.")
    mean_off = (off[0] + off[1]) / 2.0
    on = np.sqrt(np.mean(np.square(ons), axis=0))
    total = _decibels(np.linalg.norm(mean_off), np.linalg.norm(on))
    readings = [_decibels(np.linalg.norm(mean_off), np.linalg.norm(one)) for one in ons]
    result = {"side": side, "reduction_db": total, "readings_db": readings, "goal": call(total, readings),
              "command_share": share,
              "tones_db": [_decibels(a, b) for a, b in zip(mean_off, on, strict=True)],
              "off_levels": mean_off,
              "mac_levels": [f.heard_level for f in followers],  # the noise the MacBook last heard by itself
              "phone_scatter": float(np.median(np.abs(off[0] - off[1]) / np.maximum(mean_off, 1e-12))
                                     / math.sqrt(2.0))}
    told = (f"{side} ear: {total:.1f} dB quieter with the anti-tones on "
            f"(readings from {min(readings):.0f} to {max(readings):.0f}), {result['goal']}")
    if other is not None:
        result["not_reaimed_db"] = _decibels(np.linalg.norm(mean_off), np.linalg.norm(other))
        told += f" ({result['not_reaimed_db']:.1f} dB without re-aiming)"
    if len(mean_off) > 1:
        result.update(tones_hz=list(rig.frequencies), weighted_db=_as_ears_weigh(rig.frequencies, mean_off, on))
        told += f". {tones_in_words(result)}"
    session.tell(told)
    return result


def tones_in_words(result: dict) -> str:
    """With several tones: what became of each, and of all of them as loud as they sound."""
    each = ", ".join(f"{hz:.0f} Hz {db:.0f}" for hz, db in zip(result["tones_hz"], result["tones_db"], strict=True))
    return (f"All {len(result['tones_hz'])} tones as ears weigh them: {result['weighted_db']:.0f} dB quieter "
            f"(each: {each} dB). Other sound is not counted.")


def _as_ears_weigh(frequencies: list[float], off: np.ndarray, on: np.ndarray) -> float:
    weights = np.sqrt(a_weight(np.array(frequencies)))
    return _decibels(np.linalg.norm(weights * off), np.linalg.norm(weights * on))


def _decibels(off: float, on: float) -> float:
    return 20.0 * math.log10(max(float(off), 1e-9) / max(float(on), 1e-9))
