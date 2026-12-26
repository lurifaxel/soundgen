"""Measure the ears once and use it again in later runs. Start at `reuse`; `save` keeps a measurement.

A later run finds the tone and plays the speaker test, which hears the sound system's new delay and volume.
The saved speaker paths are turned by that, as after a stall. The saved places are shifted by how far the
camera says the head now sits from where it was.

Whether it still fits is checked without the phone, by `changed`: another pitch, or speakers that sound
different at the MacBook microphone (the Mac, its lid or something beside it has moved). Nothing moved, the two
speakers' paths agreed within 0.05 from run to run on the Macs; a lid or a desk change gave 0.3 to 0.7. A noise
source moved across the desk need not change either, so a noise much louder or quieter at the Mac is said too,
and `m` measures again. A measurement older than half a day is not used.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.recover import _common_factor, _turned
from noise_cancelling.first_run.session_log import decode, encode
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition

SAME_PITCH_HZ = 1.0
MAX_AGE_SEC = 12 * 3600.0
SAVED_APART = 0.08  # how far the speakers' paths now may be from the saved ones times one common factor
OTHER_LEVEL = 1.5  # the noise at the Mac this many times louder or quieter than saved: worth saying
LEVEL_SEC = 0.4
SEEN_SEC = 3.0  # to wait for the camera to see where the head is


def save(path: Path, session) -> None:
    """Keep what `session` just measured, with where the head was."""
    content = {"saved_at": time.time(), "head": _head(session), "frequencies": list(session.rig.frequencies),
               "noise_at_mac": _noise_at_mac(session),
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
    if time.time() - saved["saved_at"] > MAX_AGE_SEC:
        return _no(session, "your ears were last measured long ago")
    positions = _fitted_to_now(session, saved)
    if positions is None:
        return None
    age = (time.time() - saved["saved_at"]) / 60.0
    session.say(f"using the ears as measured {age:.0f} minutes ago. No quieter, or louder? Press m to measure again.")
    session.note("reused", age_min=age)
    return positions


def changed(saved_paths: list, paths: list) -> tuple[list[complex], float] | None:
    """What the speakers' paths at the Mac were each multiplied by since, and how far they are from that.

    None if the Mac or what is around it has changed, so that what was measured no longer holds.
    """
    factors, worst = [], 0.0
    for old, new in zip(saved_paths, paths, strict=True):
        old, new = np.asarray(old), np.asarray(new)
        factor = _common_factor(old, new)
        apart = 0.0 if factor is None else float(np.linalg.norm(new - factor * old) / np.linalg.norm(new))
        if factor is None or apart > SAVED_APART:
            return None
        factors.append(factor)
        worst = max(worst, apart)
    return factors, worst


def _noise_at_mac(session) -> np.ndarray:
    """The noise's size at the MacBook microphone, with the speakers silent."""
    session.rig.play(np.zeros((len(session.rig.frequencies), 2), dtype=complex))
    session.sleep(2 * LEVEL_SEC)
    return np.abs(session.rig.mac_tones(LEVEL_SEC)[0])


def _fitted_to_now(session, saved: dict) -> list[MeasuredPosition] | None:
    now = list(session.rig.frequencies)
    nearest = [int(np.argmin([abs(f - old) for old in saved["frequencies"]])) for f in now]
    if any(abs(f - saved["frequencies"][i]) > SAME_PITCH_HZ for f, i in zip(now, nearest, strict=True)):
        return _no(session, "the noise has another pitch than when your ears were measured")
    found = changed([saved["paths"][i] for i in nearest], [reference.paths for reference in session.references])
    if found is None:
        return _no(session, "the speakers sound different at the MacBook than when your ears were measured "
                            "(the Mac, its lid or something beside it has moved)")
    factors, apart = found
    louder = None
    if "noise_at_mac" in saved:  # not in what was saved before it was kept
        louder = float(_noise_at_mac(session)[0] / max(float(np.asarray(saved["noise_at_mac"])[nearest[0]]), 1e-12))
        if not 1 / OTHER_LEVEL <= louder <= OTHER_LEVEL:
            session.say(f"the noise is {louder:.1f} times as loud at the MacBook as when your ears were measured. "
                        "If it has moved, press m.")
    session.note("saved fits", apart=apart, noise_times=louder)
    head, shift = _head(session), np.zeros(3)
    if head is not None and saved["head"] is not None:
        shift = head - np.asarray(saved["head"])
    positions = []
    for place in saved["positions"]:
        tones = [[EarResponse(complex(e["noise"]), np.asarray(e["paths"])) for e in place["tones"][i]] for i in nearest]
        positions.append(_turned(MeasuredPosition(np.asarray(place["offset"]) - shift, tones), factors))
    return positions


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
