"""What `live_ears.py` does with the phone held at an ear again: measure the gain, or aim anew.

A check switches the anti-tones on and off twice and compares many readings, as single ones swing by
many decibels. A re-aim is for the slow fade: following only the MacBook microphone, the quiet at the
ears weakens over minutes. One ear is measured again, and what changed is applied to both.
"""

from __future__ import annotations

import math

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.ear_rig import STALLED
from noise_cancelling.ear_session import SETTLE_SEC, follow, hush, learn_ear
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

CYCLES = 2  # of on and off in a check
ON_SEC, SKIP_STEPS = 8.0, 5  # how long the anti-tones play in a cycle, and how many first corrections do not count
OFF_READINGS = 3
AGREE = 0.25  # two readings of the noise against the speakers this close say the same
PLAUSIBLE = (0.5, 2.0)  # how much the noise can plausibly have changed against the speakers, for a re-aim


def check(session, rig, followers: list, side: str) -> None:
    """How much quieter the ear the phone is held at gets, anti-tones on against off."""
    hush(rig, followers)
    session.ask(f"Hold the phone at your {side.upper()} ear again, keep it there for half a minute "
                "and press Enter.")
    on, off, cycles = [], [], []
    for _ in range(CYCLES):
        heard = _heard_on(session, rig, followers)
        stopped = any(f.noise_gone for f in followers)
        hush(rig, followers)
        rig.sleep(SETTLE_SEC)
        at_mac = np.abs(rig.mac_tones(SETTLE_SEC)[0])
        if stopped or any(level <= f.gone_share * f.level for level, f in zip(at_mac, followers, strict=True)):
            session.say(f"{side} ear: the noise stopped during the check, so no figure. Type c when it is back.")
            session.note("check cut short", side=side)
            return
        quiet = [float(np.linalg.norm(rig.phone_tones()[0])) for _ in range(OFF_READINGS)]
        on += heard
        off += quiet
        cycles.append(_gain(quiet, heard))
    gain = _gain(off, on)
    session.note("check", side=side, reduction_db=gain, cycles_db=cycles, readings=[len(on), len(off)])
    session.say(f"{side} ear: {gain:.1f} dB quieter with the anti-tones on ({' and '.join(f'{c:.1f}' for c in cycles)}"
                f" in the two rounds, {len(on)} readings on)")


def _heard_on(session, rig, followers: list) -> list[float]:
    """The level at the phone, reading after reading, while the anti-tones are followed."""
    rig.phone_tones()  # sets the phone to listen for these tones
    heard: dict[float, float] = {}
    steps = [0]

    def collect(_followers: list) -> None:
        session.listen_for_off()
        steps[0] += 1
        if steps[0] > SKIP_STEPS and (latest := rig.phone_latest()) is not None:
            heard[latest[1]] = float(np.linalg.norm(latest[0]))

    follow(rig, followers, ON_SEC, collect)
    if followers[0].lost == ear_session.SLIPPED:
        raise Spoiled(STALLED)
    return list(heard.values()) or [float(np.linalg.norm(rig.phone_tones()[0]))]


def _gain(off: list[float], on: list[float]) -> float:
    power = [float(np.mean(np.square(levels))) for levels in (off, on)]
    return 10.0 * math.log10(max(power[0], 1e-18) / max(power[1], 1e-18))


def realign(session, rig, followers: list) -> str:
    """Measure one ear again and turn every measured place by what changed. Returns where to go next."""
    hush(rig, followers)
    session.positions = session.mend_speakers(session.positions) or []
    if not session.positions:
        return "ears"  # too different: everything is measured anew
    side = 1 if session.aimed == "r" else 0
    name = ("LEFT", "RIGHT")[side]
    session.ask(f"Hold the phone at your {name} ear, keep still and press Enter.")
    session.rig.phone_clock = ""
    new = learn_ear(session.args, session.rig, session.references)
    offset = session.head.offset() if session.head else None
    old = ears_at(session.positions, np.zeros(3) if offset is None else offset) \
        if len(session.positions) > 1 else session.positions[0].tones
    changes = [_change(tone[side], ear) for tone, ear in zip(old, new, strict=True)]
    unsteady = max(ear.misfit for ear in new) > ear_session.MAX_MISFIT
    fits = not unsteady and all(PLAUSIBLE[0] < abs(change) < PLAUSIBLE[1] for change in changes)
    replaced = False
    if not fits:  # the new reading against the old one: a third one says which to believe
        session.say("that differs a lot from before, so once more. Keep the phone there.")
        third = learn_ear(session.args, session.rig, session.references)
        if all(abs(_change(one, two) - 1.0) < AGREE for one, two in zip(new, third, strict=True)):
            replaced = True
            session.positions = [_replaced(position, side, third) for position in session.positions]
    session.note("realigned", side=name.lower(), changes=changes, used=fits or replaced)
    if fits:
        session.positions = [_changed(position, changes) for position in session.positions]
        session.say("aimed anew")
    elif replaced:
        session.say(f"the two new readings agree, so they replace the old one of your {name.lower()} ear")
    else:
        session.say("that reading differs too much to be used, so the aim stays. Hold the phone where you "
                    "measured, or type m to measure everything again.")
    session.ask("Put the phone down, sit as before and press Enter.")
    return "ears"


def _replaced(position: MeasuredPosition, side: int, new: list) -> MeasuredPosition:
    tones = [[ear if i == side else ears[i] for i in range(len(ears))] for ears, ear in zip(position.tones, new,
                                                                                           strict=True)]
    return MeasuredPosition(position.offset, tones)


def _change(old, new) -> complex:
    """How much the noise at an ear has changed against how the speakers sound there.

    Readings taken at different times differ by a phase of the phone's clock, the same for the noise and
    the speakers, which the common factor of the speaker paths takes out.
    """
    common = np.vdot(old.paths, new.paths) / max(float(np.vdot(old.paths, old.paths).real), 1e-24)
    return complex(new.noise / old.noise / common) if old.noise and common else 0j


def _changed(position: MeasuredPosition, changes: list[complex]) -> MeasuredPosition:
    tones = [[type(ear)(ear.noise * change, ear.paths, ear.misfit, ear.at_mac, ear.levelling) for ear in ears]
             for ears, change in zip(position.tones, changes, strict=True)]
    return MeasuredPosition(position.offset, tones)
