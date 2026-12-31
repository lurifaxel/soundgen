"""Measure the ears once and use it again in later runs. Start at `reuse`; `save` keeps a measurement.

A later run finds the tone and plays the speaker test, which hears the sound system's new delay and volume.
The saved speaker paths are turned by that, as after a stall. The saved places are shifted by how far the
camera says the head now sits from where it was.

Whether it still fits is checked without the phone, by `changed`: another pitch, or speakers that sound
different at the MacBook microphone (the Mac, its lid or something beside it has moved). Nothing moved, the two
speakers' paths agreed within 0.05 from run to run on the Macs, mostly within 0.03; a slide of the Mac by 20 cm gave
0.084, and a lid or a desk change 0.3 to 0.7. The limit is 0.07: a smaller change costs less than asking for the
phone again, and the screen offers to measure again. A noise
source moved across the desk need not change either, so a noise much louder or quieter at the Mac is said too,
and `m` measures again. How long one really lasts is not known yet, so it is kept for a month and its age is noted.

One is kept for each pitch: what the noise does on its way to the ears can only be measured with that noise on,
so a hum heard before needs no phone and a new one does.
"""

from __future__ import annotations

import json
import time
from argparse import Namespace
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.listen import Faded
from noise_cancelling.first_run.recover import _turned
from noise_cancelling.first_run.session_log import decode, encode
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS, EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition

SAME_PITCH_HZ = 1.0
MAX_AGE_SEC = 30 * 24 * 3600.0
KEPT = 8  # pitches
TESTS = 2  # speaker tests that must all disagree with what is saved before it is refused
VOLUME_TIMES = 4.0  # how much louder or quieter the speakers may be than when it was saved: the volume
SAVED_APART = 0.07  # how far the speakers' paths now may be from the saved ones times one common factor
LEVEL_TIMES, LEVEL_TURN = 1.3, np.radians(5.0)  # as far as `by_level` corrects one speaker against the other
OTHER_LEVEL = 1.5  # the noise at the Mac this many times louder or quieter than saved: worth saying
LEVEL_SEC = 0.4
# Two rounds of the ordinary three, at two thirds of its level. On readings from the Macs it came out further than
# `SAVED_APART` from the full test 0 times in 30; at half the level 2 times, with five turns 1 time in 4.
QUIET_TURNS = REFERENCE_TURNS[:8] + REFERENCE_TURNS[-1:]
QUIET_PART = 2 / 3
SEEN_SEC = 3.0  # to wait for the camera to see where the head is


def save(path: Path, session) -> None:
    """Keep what `session` just measured, with where the head was."""
    content = {"saved_at": time.time(), "head": _head(session), "frequencies": list(session.rig.frequencies),
               "noise_at_mac": _noise_at_mac(session),
               "left_out_hz": [session.rig.frequencies[i] for i in sorted(getattr(session, "left_out", ()))],
               "paths": [reference.paths for reference in session.references],
               "positions": [{"offset": p.offset, "tones": [[{"noise": e.noise, "paths": e.paths} for e in tone]
                                                            for tone in p.tones]} for p in session.positions]}
    others = [one for one in _kept(path) if not _same_pitch(one, content["frequencies"][0])]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"measurements": [encode(content), *map(encode, others)][:KEPT]}), encoding="utf-8")


def turn_saved(path: Path, frequency: float, factor: complex) -> None:
    """Have the measurement kept for this pitch aim `factor` times what it did: the speakers' ways to the ears
    are taken to be that much smaller."""
    kept = _kept(path)
    for one in kept:
        if _same_pitch(one, frequency):
            for place in one["positions"]:
                for ears in place["tones"]:
                    for ear in ears:
                        ear["paths"] = np.asarray(ear["paths"]) / factor
    if kept:
        path.write_text(json.dumps({"measurements": [encode(one) for one in kept]}), encoding="utf-8")


def _kept(path: Path) -> list[dict]:
    """The saved measurements, the latest first. A file from before there were several holds just one."""
    if not path.is_file():
        return []
    stored = json.loads(path.read_text(encoding="utf-8"))
    return [decode(one) for one in stored.get("measurements", [stored])]


def _same_pitch(saved: dict, frequency: float) -> bool:
    return abs(saved["frequencies"][0] - frequency) <= SAME_PITCH_HZ


def has_saved(path: Path | None, frequency: float) -> bool:
    """Whether there is a recent measurement for a noise of this pitch, which may still turn out not to fit."""
    return bool(path) and any(_same_pitch(one, frequency) and time.time() - one["saved_at"] <= MAX_AGE_SEC
                              for one in _kept(path))


def speakers_then_saved(session) -> list[MeasuredPosition] | None:
    """Play the speaker test, and the saved measurement as it applies now, or None where the ears have to be measured.

    Where there is one saved for this pitch the test is quieter and shorter, and nothing is asked of the person. If it
    then does not fit, `reuse` plays the ordinary test before it refuses.
    """
    quiet = session.use_saved and has_saved(session.store, session.rig.frequencies[0])
    if not quiet:
        _announce(session)
    session.references = session._test_speakers(quiet)
    if session.head:
        session.head.restart()
    return reuse(session)


def _announce(session) -> None:
    session.say("Sit as you will sit and keep still: the speakers play two short sets of test tones.")
    session.voice("Sit still. Test tones.")
    session.sleep(session.sit_sec())


def speaker_test(session, quiet: bool) -> tuple:
    """What `learn_speakers` is called with: the ordinary test, or one of two rounds, faded and at two thirds."""
    if not quiet:
        return session.args, session.rig, len(session.rig.frequencies)
    args = Namespace(**{**vars(session.args), "probe_amplitude": QUIET_PART * session.args.probe_amplitude})
    return args, Faded(session.rig), len(session.rig.frequencies), QUIET_TURNS


def reuse(session) -> list[MeasuredPosition] | None:
    """The saved measurement as it applies now, or None where the ears have to be measured.

    Call with the tones found and the speaker test done.
    """
    if not (session.use_saved and session.store and (kept := _kept(session.store))):
        return None
    saved = next((one for one in kept if _same_pitch(one, session.rig.frequencies[0])), None)
    if saved is None:
        return _no(session, "the noise has another pitch than when your ears were measured")
    age = (time.time() - saved["saved_at"]) / 60.0
    if age * 60.0 > MAX_AGE_SEC:
        return _no(session, "your ears were last measured long ago")
    session.note("saved found", age_min=age)  # with "reused" or "not reused", how long one lasts
    positions = _fitted_to_now(session, saved)
    if positions is None:
        return None
    session.say(f"using the ears as measured {_how_long(age)} ago. No quieter, or louder? Press m to measure again.")
    session.note("reused", age_min=age)
    return positions


def _how_long(minutes: float) -> str:
    if minutes < 90:
        return f"{minutes:.0f} minutes"
    return f"{minutes / 60:.0f} hours" if minutes < 48 * 60 else f"{minutes / 1440:.0f} days"


def compare(saved_paths: list, paths: list) -> list[tuple[complex, float]]:
    """For each tone, the one factor the speakers' paths were multiplied by since, and how far they are from that."""
    found = []
    for old, new in zip(saved_paths, paths, strict=True):
        old, new = np.asarray(old), np.asarray(new)
        factor = complex(np.vdot(old, new) / max(float(np.vdot(old, old).real), 1e-24))
        found.append((factor, float(np.linalg.norm(new - factor * old) / max(float(np.linalg.norm(new)), 1e-12))))
    return found


def sides(saved_paths: list, paths: list) -> list[list[float]]:
    """For the log, what differs between left and right, at the first tone: each speaker's size and turn in degrees
    against the common factor. Level and delay that both share are already gone."""
    factor = compare(saved_paths, paths)[0][0]
    each = np.asarray(paths[0]) / (factor * np.asarray(saved_paths[0]))
    return [[round(float(abs(one)), 3), round(float(np.degrees(np.angle(one))), 1)] for one in each]


def by_level(saved_paths: list, paths: list) -> list[np.ndarray] | None:
    """One factor for each speaker, where what differs between them is only how loud each is, or None.

    A Mac that moved also turns one speaker against the other, so this does not cover it.
    """
    found = []
    for (factor, _), old, new in zip(compare(saved_paths, paths), saved_paths, paths, strict=True):
        each = np.asarray(new) / (factor * np.asarray(old))
        if (not 1 / VOLUME_TIMES <= abs(factor) <= VOLUME_TIMES or np.max(np.abs(np.angle(each))) > LEVEL_TURN
                or not 1 / LEVEL_TIMES <= np.min(np.abs(each)) <= np.max(np.abs(each)) <= LEVEL_TIMES):
            return None
        found.append(factor * each)
    return found


def changed(saved_paths: list, paths: list) -> tuple[list[complex], float] | None:
    """What the speakers' paths at the Mac were each multiplied by since, and how far they are from that.

    None if the Mac or what is around it has changed, so that what was measured no longer holds. The factor's size
    is the volume, which may be another: only both speakers changing alike matters.
    """
    found = compare(saved_paths, paths)
    if any(apart > SAVED_APART or not 1 / VOLUME_TIMES <= abs(factor) <= VOLUME_TIMES for factor, apart in found):
        return None
    return [factor for factor, _ in found], max(apart for _, apart in found)


def _noise_at_mac(session) -> np.ndarray:
    """The noise's size at the MacBook microphone, with the speakers silent."""
    session.rig.play(np.zeros((len(session.rig.frequencies), 2), dtype=complex))
    session.sleep(2 * LEVEL_SEC + getattr(session.rig, "late_sec", 0.0))
    return np.abs(session.rig.mac_tones(LEVEL_SEC)[0])


def _fitted_to_now(session, saved: dict) -> list[MeasuredPosition] | None:
    now = list(session.rig.frequencies)
    nearest = [int(np.argmin([abs(f - old) for old in saved["frequencies"]])) for f in now]
    if any(abs(f - saved["frequencies"][i]) > SAME_PITCH_HZ for f, i in zip(now, nearest, strict=True)):
        return _no(session, "the noise has another pitch than when your ears were measured")
    saved_paths = [saved["paths"][i] for i in nearest]
    for attempt in range(TESTS):
        if attempt:
            _announce(session)  # the first test was the quiet one and asked nothing
            session.references = session._test_speakers()  # once more: one test can be off
        now_paths = [reference.paths for reference in session.references]
        if (found := changed(saved_paths, now_paths)) is not None:
            break
        off = compare(saved_paths, now_paths)
        session.note("speakers differ", apart=[apart for _, apart in off], times=[abs(factor) for factor, _ in off],
                     sides=sides(saved_paths, now_paths))
        if (each := by_level(saved_paths, now_paths)) is not None:  # no second test: it is corrected as heard
            found = each, max(apart for _, apart in off)
            session.say("one speaker is louder or quieter at the MacBook than when your ears were measured. That is "
                        "corrected for. Press m to measure again if it is not as quiet.")
            break
    if found is None:
        return _no(session, "the speakers sound different at the MacBook than when your ears were measured "
                            "(the Mac, its lid or something beside it has moved)")
    factors, apart = found
    louder = None
    if "noise_at_mac" in saved:  # not in what was saved before it was kept
        heard = np.abs(session.rig.mac_tones(LEVEL_SEC)[0])  # the speaker test ends in silence: no new wait
        louder = float(heard[0] / max(float(np.asarray(saved["noise_at_mac"])[nearest[0]]), 1e-12))
        if not 1 / OTHER_LEVEL <= louder <= OTHER_LEVEL:
            session.say(f"the noise is {louder:.1f} times as loud at the MacBook as when your ears were measured. "
                        "If it has moved, press m.")
    session.left_out = {i for i, f in enumerate(now)
                        if any(abs(f - out) <= SAME_PITCH_HZ for out in saved.get("left_out_hz", []))}
    session.note("saved fits", apart=apart, noise_times=louder, sides=sides(saved_paths, now_paths))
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
