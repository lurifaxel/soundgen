"""Measure both ears by holding the phone at each, at one head position after another. Start at `hold_ears`.

The way without `--sweep`'s sweep (`live_ears_sweep.py`): ten holds with the camera, two without.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.ear_session import hold_at
from noise_cancelling.first_run.guide import PLACES
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.solve.ear_positions import MeasuredPosition

SIDES = ("LEFT", "RIGHT")


class Remeasure(Exception):
    """The speakers sound too different for the short test to make up for."""


def hold_ears(session) -> list[MeasuredPosition]:
    positions: list[MeasuredPosition] = []
    for words, asked in [("", (0.0, 0.0, 0.0)), *PLACES[: session.places - 1]]:
        if words:
            session.ask(f"Move your head {words}, keep it there and press Enter.")
        ears, positions = _hold_both(session, positions)
        seen = session.head.offset() if session.head else None
        if session.head and seen is None and words:
            session.say("the camera did not see your face, so the position is taken to be as asked")
        positions.append(MeasuredPosition(np.array(asked) if seen is None else seen, list(zip(*ears, strict=True))))
    return positions


def _hold_both(session, positions: list) -> tuple[list, list]:
    """Both ears where the head now is, and the earlier places, turned if a stall changed the speakers."""
    ears: list = []
    while len(ears) < len(SIDES):
        try:
            ears.append(hold_at(session.args, session.rig, session.references, SIDES[len(ears)], session.ask))
            session.stalls = []  # it is getting somewhere, so the earlier stalls do not count against it
        except Spoiled as problem:  # only this ear is measured again
            here = [MeasuredPosition(np.zeros(3), list(zip(*ears, strict=True)))] if ears else []
            mended = session.mend(str(problem), positions + here)
            if mended is None:
                raise Remeasure from problem
            positions = mended[:len(positions)]
            ears = [[tone[side] for tone in mended[-1].tones] for side in range(len(ears))]
    return ears, positions
