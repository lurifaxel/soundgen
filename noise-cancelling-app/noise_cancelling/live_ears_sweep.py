"""Measure both ears with one slow sweep of the phone beside each, instead of holds at five head positions.

The head stays still and nothing is pressed. At each ear the phone is first held at it, then moved slowly about
while the speakers keep playing their test tones; the camera says where each reading was taken, by the marker on
the phone page.
`solve/sweep_fit.py` makes of it what `live_ears.py` follows the head with.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.ear_session import _probe
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.live_ears_hands import AT_EAR_SEC, seen_at_ear, wait_for
from noise_cancelling.solve.ear_aim import TURNS
from noise_cancelling.solve.ear_positions import MeasuredPosition
from noise_cancelling.solve.sweep_fit import Swept, fit_sweep, head_offsets

AT_EAR_CYCLES, MOVING_CYCLES = 1, 2  # of the test tones' seven windows: about 8 and 16 s an ear
# Shorter than a hold's: the fit has many readings, and a recording of 2026-12-26 solved well from 0.3 s of settling.
SWEEP_SETTLE_SEC, SWEEP_APART_SEC = 0.3, 0.6  # after the switch, and `Rig.settle_sec`
LEAST_SEEN = 14  # readings with the phone and the face in view, of which some at the ear
FAR_M = 0.1  # the camera is a few centimetres off; further than this the phone was not at the ear


def sweep_ears(session) -> list[MeasuredPosition]:
    rig = getattr(session.rig, "rig", session.rig)  # the one that reads, also under the recording one
    before = getattr(rig, "settle_sec", None)
    rig.settle_sec = SWEEP_APART_SEC
    try:
        return _sweep_ears(session)
    finally:
        rig.settle_sec = before


def _sweep_ears(session) -> list[MeasuredPosition]:
    sweeps = []
    for name in ("LEFT", "RIGHT"):
        while True:
            try:
                sweeps.append(_sweep(session, name))
                session.stalls = []  # it is getting somewhere
                break
            except Spoiled as problem:  # this ear is swept again
                if session.mend(str(problem), []) is None:
                    raise SystemExit("the speakers now sound too different. Type e to measure again.") from problem
    positions = []
    for offset in head_offsets(sweeps):
        ears = [fit_sweep(sweep, offset) for sweep in sweeps]
        positions.append(MeasuredPosition(offset, [list(pair) for pair in zip(*ears, strict=True)]))
    session.note("swept", readings=[len(s.times) for s in sweeps], at_ear_m=[s.ear() for s in sweeps],
                 offsets_m=[p.offset for p in positions], misfit=[[e.misfit for e in t] for t in positions[0].tones])
    return positions


def _sweep(session, name: str) -> Swept:
    side = 0 if name == "LEFT" else 1
    wait_for(session, f"Hold the phone at your {name} ear, screen towards the camera, and keep your head still.",
             f"Phone at your {name.lower()} ear.", seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    rows, at_ear = [], 0
    for cycle in range(AT_EAR_CYCLES + MOVING_CYCLES):
        if cycle == AT_EAR_CYCLES:
            at_ear = len(rows)
            session.say(f"now move the phone slowly about your {name.lower()} ear, as far as your head may get: "
                        "15 cm out, forward and back, and some up and down")
            session.voice("Now move it about.")
        for turn in TURNS:
            if (row := _reading(session, side, turn)) is not None:
                rows.append(row)
    session.rig.play(_probe(session.args, (0, 0), len(session.references)))
    if len(rows) < LEAST_SEEN or at_ear < 3:
        raise SystemExit(f"the camera saw the phone and your face in too few readings ({len(rows)}). Keep the "
                         "phone's screen towards the camera and your face in view, or run without --sweep.")
    times, heard, noise, commands, places = (np.array(column) for column in zip(*rows, strict=True))
    swept = Swept(times, heard, noise, commands, places, at_ear)
    away = float(np.linalg.norm(swept.ear()))
    doubt = ". That is far: was the phone at the ear?" if away > FAR_M else ""
    session.say(f"with the phone at your {name.lower()} ear the camera put it {away * 100:.0f} cm from the ear{doubt}")
    return swept


def _reading(session, side: int, turn: tuple) -> tuple | None:
    """One window of the test tones: when, what both microphones heard, and where the phone was."""
    command = _probe(session.args, turn, len(session.references))
    session.rig.play(command)
    session.rig.sleep(SWEEP_SETTLE_SEC)
    heard, at, seconds = session.rig.phone_tones()
    place = session.head.phone_from_ear(side)
    mac = session.rig.mac_tones(seconds)[0]
    if place is None:
        return None
    noise = np.array([ref.noise(one, row) for ref, one, row in zip(session.references, mac, command, strict=True)])
    return at, heard, noise, command, place
