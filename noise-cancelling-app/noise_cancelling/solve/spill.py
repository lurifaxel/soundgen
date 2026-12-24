"""Distortion from the speakers: one tone's anti-tone coming out on another tone's frequency.

A speaker that distorts turns a 100 Hz command partly into 200 Hz. That only happens at the levels
used to cancel, not at the quiet test tones, so it is measured at those levels: every tone's
anti-tone but one plays, and whatever that one tone gains at the MacBook microphone is spill.
"""

from __future__ import annotations

import cmath

import numpy as np

# A tone this much fainter than the loudest is judged against this share of the loudest instead:
# what little spills onto it is not heard beside the loud one, and its own readings mostly wander.
FAINT_SHARE = 0.25


def spill_shares(before: np.ndarray, during: np.ndarray, after: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """How much each tone gained beyond what it wanders by itself, as a share of its noise.

    `before` and `after` are each tone's phasor with the speakers silent, `during` with the other
    tones playing, all equally far apart in time. `turn` is how far each tone turns in that time.
    """
    forward = np.array([cmath.exp(1j * angle) for angle in turn])
    earlier, later = before * forward, after / forward
    noise = (earlier + later) / 2.0
    gained = np.maximum(np.abs(during - noise) - np.abs(earlier - later), 0.0)
    level = np.abs(noise)
    return gained / np.maximum(np.maximum(level, FAINT_SHARE * level.max()), 1e-12)
