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
from noise_cancelling.live_ears_raw import ear_from, quieter_db, silent_level
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

CYCLES = 2  # of on and off in a check
ON_SEC, SKIP_STEPS = 8.0, 5  # how long the anti-tones play in a cycle, and how many first corrections do not count
OFF_READINGS = 3
STEADY_SHARE = 0.7  # of the most a tone's anti-tone played in the check: below it, it was ramping or silenced
TRIALS, BETTER_DB = 2, 1.0  # the old aim against the new, on and off, and by how much the new must win
PLAUSIBLE = (0.5, 2.0)  # how much the noise can plausibly have changed against the speakers, for a re-aim


def keep_noise_level(session, rig, followers: list, fresh: bool) -> None:
    """Hold the followers to the noise's level as measured: a quiet room must not become the new normal.

    Call it with the speakers silent, right after `start_following`.
    """
    heard = np.abs(rig.mac_tones(SETTLE_SEC)[0])
    if fresh or session.noise_level is None:
        session.noise_level = heard
        return
    gone = [now <= follower.gone_share * then
            for follower, now, then in zip(followers, heard, session.noise_level, strict=True)]
    for follower, then, silent in zip(followers, session.noise_level, gone, strict=True):
        if silent:
            follower.level = float(then)  # so it stays silent until the noise is back
    if gone[0]:
        session.say("the noise has stopped, so nothing plays until it is back")
        session.note("noise gone")


def check(session, rig, followers: list, side: str) -> None:
    """How much quieter the ear the phone is held at gets, anti-tones on against off."""
    hush(rig, followers)
    session.ask(f"Hold the phone at your {side.upper()} ear again, keep it there for half a minute "
                "and press Enter.")
    on, off, played, cycles = [], [], [], []
    for _ in range(CYCLES):
        heard, sizes = _heard_on(session, rig, followers)
        stopped = any(f.noise_gone for f in followers)
        hush(rig, followers)
        rig.sleep(SETTLE_SEC)
        at_mac = np.abs(rig.mac_tones(SETTLE_SEC)[0])
        if stopped or any(level <= f.gone_share * f.level for level, f in zip(at_mac, followers, strict=True)):
            session.say(f"{side} ear: the noise stopped during the check, so no figure. Type c when it is back.")
            session.note("check cut short", side=side)
            return
        quiet = [np.abs(rig.phone_tones()[0]) for _ in range(OFF_READINGS)]
        on += heard
        played += sizes
        off += quiet
        cycles.append(_gain(quiet, heard))
    gain, apart = _gain(off, on), _steady(np.array(off), np.array(on), np.array(played))
    session.note("check", side=side, reduction_db=gain, cycles_db=cycles, readings=[len(on), len(off)], **apart)
    steady = "" if apart["steady_db"] is None else f" {apart['steady_db']:.1f} dB with the anti-tone steady."
    session.say(f"{side} ear: {gain:.1f} dB quieter with the anti-tones on ({' and '.join(f'{c:.1f}' for c in cycles)}"
                f" in the two rounds, {len(on)} readings on).{steady}")


def _steady(off: np.ndarray, on: np.ndarray, played: np.ndarray) -> dict:
    """The gain without the moments an anti-tone was ramping or silenced: in all, and tone by tone.

    Rows are readings, columns tones. "In all" goes by when the anti-tone of the loudest tone was steady. A tone
    that never played has no figure.
    """
    most = played.max(axis=0)
    full = (played >= STEADY_SHARE * most) & (most > 0.0)
    loudest = int(np.argmax(np.mean(off, axis=0)))
    return {"steady_db": _gain(off, on[full[:, loudest]]) if full[:, loudest].any() else None,
            "tones_db": [_gain(off[:, i], on[full[:, i], i]) if full[:, i].any() else None
                         for i in range(on.shape[1])],
            "steady_share": [round(float(share), 2) for share in full.mean(axis=0)]}


def _heard_on(session, rig, followers: list) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Each tone's level at the phone and the size of its anti-tone, reading after reading, while followed."""
    rig.phone_tones()  # sets the phone to listen for these tones
    heard: dict[float, tuple[np.ndarray, np.ndarray]] = {}
    steps = [0]

    def sizes() -> np.ndarray:
        return np.array([np.abs(f.commands(0.0)).max() for f in followers])

    def collect(_followers: list) -> None:
        session.listen_for_off()
        steps[0] += 1
        if steps[0] > SKIP_STEPS and (latest := rig.phone_latest()) is not None:
            heard[latest[1]] = (np.abs(latest[0]), sizes())

    follow(rig, followers, ON_SEC, collect)
    if followers[0].lost == ear_session.SLIPPED:
        raise Spoiled(STALLED)
    found = list(heard.values()) or [(np.abs(rig.phone_tones()[0]), sizes())]
    return [level for level, _ in found], [size for _, size in found]


def _gain(off, on) -> float:
    """dB quieter, from readings of one tone or rows of them, whose powers add."""
    power = [float(np.mean([np.sum(np.square(reading)) for reading in levels])) for levels in (off, on)]
    return 10.0 * math.log10(max(power[0], 1e-18) / max(power[1], 1e-18))


def realign(session, rig, followers: list) -> str:
    """Measure one ear again, and take what it says only if that is quieter there. Returns where to go next.

    On the real Macs aiming again made it worse three times out of three, so the two aims are tried one
    against the other with the phone still there.
    """
    hush(rig, followers)
    session.positions = session.mend_speakers(session.positions) or []
    if not session.positions:
        return "ears"  # too different: everything is measured anew
    side = 1 if session.aimed == "r" else 0
    name = ("LEFT", "RIGHT")[side]
    session.ask(f"Hold the phone at your {name} ear, keep still and press Enter.")
    new = _again(session, side)
    offset = session.head.offset() if session.head else None
    offset = np.zeros(3) if offset is None else offset
    old = _here(session.positions, offset, side)
    changes = [_change(one, ear) for one, ear in zip(old, new, strict=True)]
    if all(PLAUSIBLE[0] < abs(change) < PLAUSIBLE[1] for change in changes):
        candidate = [_changed(position, changes) for position in session.positions]
    else:
        candidate = [_replaced(position, side, new) for position in session.positions]
    tried = [(quieter_db(session, old), quieter_db(session, _here(candidate, offset, side))) for _ in range(TRIALS)]
    was, now = (float(db) for db in np.mean(tried, axis=0))
    better = now > was + BETTER_DB
    session.note("realigned", side=name.lower(), changes=changes, used=better, old_db=was, new_db=now)
    if better:
        session.positions = candidate
        session.say(f"aimed anew: {now:.0f} dB quieter there, against {was:.0f} with the old aim")
    else:
        session.say(f"the new aim was no better ({now:.0f} dB against {was:.0f}), so the old one stays")
    session.ask("Put the phone down, sit as before and press Enter.")
    return "ears"


def _again(session, side: int) -> list:
    """The ear the phone is at, the way it was first measured where that can be done."""
    if session.take_raw:
        level = float(silent_level(session)[0])
        found = ear_from(session.take_raw(len(session.references), True), session.rig.frequencies, level)
        if found:
            return found[0]
    session.rig.phone_clock = ""
    return learn_ear(session.args, session.rig, session.references)


def _here(positions: list[MeasuredPosition], offset: np.ndarray, side: int) -> list:
    tones = ears_at(positions, offset) if len(positions) > 1 else positions[0].tones
    return [tone[side] for tone in tones]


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
