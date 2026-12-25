"""What to expect at each ear, and afterwards what limited it, said in plain sentences.

`expected_db` is what the calibration itself allows: the aim it chose, heard through the paths it
measured. It is a ceiling: errors in the readings and a head that moves only take away from it.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.solve.ear_aim import aim

# Above this the calibration is not what limits an ear: following the noise by the MacBook microphone alone got
# 15 dB on recorded quiet stretches, even with faultless speaker paths.
MUCH = 15.0
GOAL_DB = 6.0
# How many times louder than the noise the MacBook may hear its own anti-tones. The noise is what is left after
# taking them away, so a speaker path that is a few percent off swamps it. 3 ran, 20 fell silent.
MUCH_SELF = 8.0
RATIO_TOLD_UNDER = 15.0  # dB: a ratio change that allows more than this is not what limits a run


def expected_db(ears: list[list], noise: np.ndarray, limit: float) -> list[float]:
    """For each ear, how much quieter it gets if every reading was right, at most `MUCH`."""
    left = np.zeros(len(ears))
    before = np.zeros(len(ears))
    for tone, level in enumerate(noise):
        here = [ear[tone] for ear in ears]
        commands = aim(here, level, limit) * level
        for i, ear in enumerate(here):
            left[i] += abs(ear.noise * level + ear.paths @ commands) ** 2
            before[i] += abs(ear.noise * level) ** 2
    return [float(min(10.0 * np.log10(b / max(a, b * 1e-9)), MUCH)) for a, b in zip(left, before, strict=True)]


def self_over_noise(ears: list[list], references: list, noise: np.ndarray, limit: float) -> float:
    """How many times louder than the noise the MacBook will hear the anti-tones, for the worst tone."""
    worst = 0.0
    for tone, level in enumerate(noise):
        commands = aim([ear[tone] for ear in ears], level, limit) * level
        worst = max(worst, float(abs(commands @ references[tone].paths) / max(abs(level), 1e-12)))
    return worst


def self_warning(ratio: float) -> str:
    """What to say before cancelling starts, or nothing."""
    if ratio <= MUCH_SELF:
        return ""
    return (f"warning: the MacBook will hear its own anti-tones {ratio:.0f} times louder than the noise, so it may "
            "lose the noise and fall silent. If it does, move the MacBook closer to your head, or the noise source "
            "closer to the MacBook. A quieter noise does not help.")


def outlook(expected: list[float]) -> str:
    said = ", ".join(f"{side} ear {_about(db)}" for side, db in zip(("left", "right"), expected, strict=True))
    text = f"If the readings are right, expect at most: {said}."
    if min(expected) < GOAL_DB:
        text += " The speakers are too weak against the noise at an ear to do better there."
    return text


def call(total: float, readings: list[float]) -> str:
    """Whether an ear reached the goal. One moment at or over it proves little, so every reading has to.

    Over 100 practice runs: of the runs called passed, 61 of 67 really were; of those below, none of 11.
    """
    if min(readings) >= GOAL_DB:
        return f"passes {GOAL_DB:.0f} dB"
    if total < GOAL_DB - 1.0:
        return f"below {GOAL_DB:.0f} dB"
    return f"too close to call: not a pass at {GOAL_DB:.0f} dB"


def verdict(side: str, expected: float, measured: float) -> str:
    """Why the ear got what it got, as far as the run can tell."""
    if expected < GOAL_DB and measured > expected - GOAL_DB:
        return f"{side} ear: what limited it is the speakers, too weak against the noise at this ear."
    if measured > min(expected, MUCH) - GOAL_DB or measured >= 12.0:
        return f"{side} ear: about what the calibration allows."
    return (f"{side} ear: the speakers had room for {_about(expected)}, so something else limited it: rough "
            "readings at the ear, a head or phone that moved, or a noise that changed.")


def ratio_note(side: str, ears: list, off_levels, mac_levels) -> str:
    """How far the noise at an ear, compared with the MacBook's, moved since its hold, or nothing.

    The anti-tones are aimed from that ratio: one that has grown by `q` leaves about `|1 - 1/q|` of the noise.
    Only levels are compared, for the tone loudest at the ear.
    """
    tone = int(np.argmax(np.asarray(off_levels)))
    if mac_levels[tone] <= 0.0 or off_levels[tone] <= 0.0:
        return ""
    change = float(off_levels[tone] / mac_levels[tone] / max(abs(ears[tone].noise), 1e-12))
    limit = -20.0 * np.log10(max(abs(1.0 - 1.0 / change), 1e-3))
    if limit >= RATIO_TOLD_UNDER:
        return ""
    return (f"{side} ear: since its hold, the noise there moved {20.0 * np.log10(change):+.1f} dB compared with the "
            f"MacBook's, which allows at most about {limit:.0f} dB. Keep the noise source, the phone and things "
            "near the MacBook where they are.")


def _about(db: float) -> str:
    return f"{MUCH:.0f} dB or more" if db >= MUCH else f"{db:.0f} dB"
