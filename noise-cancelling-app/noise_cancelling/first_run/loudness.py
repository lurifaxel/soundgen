"""Turn the Mac up only as far as the noise at the phone needs. Start at `turn_up_if_weak`.

A run starts at the usual volume limit. A hold shows how loud the speakers can get against the noise where
the phone is. If that is too little, the volume goes up and the speaker test and holds are measured again.
"""

from __future__ import annotations

import math

ENOUGH_REACH = 1.5  # the speakers at full level, against the noise; with more than this, leave it
WANTED_REACH = 2.0  # what a raise aims for: room to spare for a change in either
SMALLEST_STEP = 8  # a smaller raise is not worth measuring everything again
CEILING = 75  # never turned up past this by itself
DB_PER_STEP = 0.3  # about what a step of the Mac's volume does at 100 Hz: 11 dB from 40 to 75


class TooQuiet(Exception):
    """The volume was just raised, so what was measured at the old one no longer holds."""


def louder(volume: int, reach: float) -> int | None:
    """The volume that should give the wanted reach, or None to leave it."""
    if not 0.0 < reach < ENOUGH_REACH or volume >= CEILING:
        return None
    steps = math.ceil(20.0 * math.log10(WANTED_REACH / reach) / DB_PER_STEP)
    return min(CEILING, volume + max(SMALLEST_STEP, steps))


def turn_up_if_weak(rig, reach: float) -> None:
    """After a hold that passed. A rig without a volume of its own, such as a made-up room's, is left alone."""
    turn_up = getattr(rig, "turn_up", None)
    turned = turn_up(reach) if turn_up else None
    if turned:
        raise TooQuiet(f"the speakers were too weak for the noise here, so the Mac is turned up from {turned[0]} "
                       f"to {turned[1]}. Measuring again")
