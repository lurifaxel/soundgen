"""Measure the ears once and use it again in later runs. Start at `reuse`; `save` keeps a measurement.

A later run finds the tone and plays the speaker test, which hears the sound system's new delay and volume.
The saved speaker paths are turned by that, as after a stall. The saved places are shifted by how far the
camera says the head now sits from where it was.

That the measurement still fits can only partly be told without the phone: another pitch, or speakers that
sound different at the MacBook microphone (lid, something moved next to it). A Mac or a noise source moved
across the desk changes neither. So one ear is offered to be measured again, about ten seconds, and compared.
"""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.ear_session import learn_ear
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.recover import _common_factor, _turned
from noise_cancelling.first_run.session_log import decode, encode
from noise_cancelling.live_ears_measure import PLAUSIBLE, _change, _changed
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at

SAME_PITCH_HZ = 1.0
TURNED_RAD = 1.0  # the noise at the ear against what was saved, by more than this: it no longer fits
SEEN_SEC = 3.0  # to wait for the camera to see where the head is


def save(path: Path, session) -> None:
    """Keep what `session` just measured, with where the head was."""
    content = {"saved_at": time.time(), "head": _head(session), "frequencies": list(session.rig.frequencies),
               "paths": [reference.paths for reference in session.references],
               "positions": [{"offset": p.offset, "tones": [[{"noise": e.noise, "paths": e.paths} for e in tone]
                                                            for tone in p.tones]} for p in session.positions]}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(encode(content)), encoding="utf-8")


def reuse(session) -> list[MeasuredPosition] | None:
    """The saved measurement as it applies now, or None where the ears have to be measured.

    Call with the tones found and the speaker test done.
    """
    if not (session.use_saved and session.store and session.store.is_file()):
        return None
    saved = decode(json.loads(session.store.read_text(encoding="utf-8")))
    positions = _fitted_to_now(session, saved)
    if positions is None:
        return None
    age = (time.time() - saved["saved_at"]) / 60.0
    session.say(f"using the ears as measured {age:.0f} minutes ago (m measures them anew)")
    session.note("reused", age_min=age)
    return _checked(session, positions)


def _fitted_to_now(session, saved: dict) -> list[MeasuredPosition] | None:
    now = list(session.rig.frequencies)
    nearest = [int(np.argmin([abs(f - old) for old in saved["frequencies"]])) for f in now]
    if any(abs(f - saved["frequencies"][i]) > SAME_PITCH_HZ for f, i in zip(now, nearest, strict=True)):
        return _no(session, "the noise has another pitch than when your ears were measured")
    factors = [_common_factor(np.asarray(saved["paths"][i]), reference.paths)
               for i, reference in zip(nearest, session.references, strict=True)]
    if any(factor is None for factor in factors):
        return _no(session, "the speakers sound different at the MacBook than when your ears were measured "
                            "(the Mac, its lid or something beside it has moved)")
    head, shift = _head(session), np.zeros(3)
    if head is not None and saved["head"] is not None:
        shift = head - np.asarray(saved["head"])
    positions = []
    for place in saved["positions"]:
        tones = [[EarResponse(complex(e["noise"]), np.asarray(e["paths"])) for e in place["tones"][i]] for i in nearest]
        positions.append(_turned(MeasuredPosition(np.asarray(place["offset"]) - shift, tones), factors))
    return positions


def _checked(session, positions: list[MeasuredPosition]) -> list[MeasuredPosition] | None:
    """Compare one ear, measured now, with what was saved. The person may skip it."""
    if session.ask("Hold the phone at your LEFT ear and press Enter to check that it still fits, "
                   "or type s and Enter to go on without the phone.") == "s":
        session.say("not checked: if it sounds louder rather than quieter, type m")
        return positions
    try:
        session.rig.phone_clock = ""
        new = learn_ear(session.args, session.rig, session.references)
    except (Spoiled, RuntimeError, OSError) as problem:
        session.say(f"could not check ({problem}), so it is used unchecked: if it sounds louder, type m")
        return positions
    offset = session.head.offset() if session.head else None
    old = ears_at(positions, np.zeros(3) if offset is None else offset) if len(positions) > 1 else positions[0].tones
    changes = [_change(tone[0], ear) for tone, ear in zip(old, new, strict=True)]
    alike = all(_common_factor(tone[0].paths, ear.paths) is not None for tone, ear in zip(old, new, strict=True))
    fits = (alike and max(ear.misfit for ear in new) <= ear_session.MAX_MISFIT
            and all(PLAUSIBLE[0] < abs(c) < PLAUSIBLE[1] and abs(np.angle(c)) < TURNED_RAD for c in changes))
    session.note("reuse checked", changes=changes, fits=fits)
    if not fits:
        return _no(session, "the saved measurement no longer fits at your ear (the Mac, the noise source or "
                            "something in the room has moved)")
    session.say("it still fits")
    return [replace(p, tones=_changed(p, changes).tones) for p in positions]


def _no(session, why: str) -> None:
    session.use_saved = False
    session.say(f"{why}, so they are measured again.")
    session.note("not reused", why=why)


def _head(session) -> np.ndarray | None:
    """Where the middle of the head is in the camera's view, or None without a camera."""
    middle = getattr(session.head, "middle", None)
    if middle is None:
        return None
    deadline = session.clock() + SEEN_SEC
    while (seen := middle()) is None and session.clock() < deadline:
        session.sleep(0.1)
    return None if seen is None else np.asarray(seen)
