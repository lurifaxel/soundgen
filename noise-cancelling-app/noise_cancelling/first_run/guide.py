"""Walk the user through the first test, checking each step before going on.

`run_session` is the whole run in order. It only touches the hardware through `rig`, asks through
`ask` and reads the head through `head`, so that the same steps run on a Mac, in the rehearsal room
and in a replay. A step that fails says what to do and can be tried again.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.ear_rig import SETTLE_SEC
from noise_cancelling.ear_session import follow, learn_ear, learn_speakers, start_following, tune_in
from noise_cancelling.first_run.session_log import SessionLog

SIDES = ("left", "right")
QUIET_READINGS = 4


class Stopped(Exception):
    """The user chose to stop."""


@dataclass
class Session:
    """What every step needs."""

    args: object  # as `ear_session.parse_args` gives them
    rig: object
    log: SessionLog
    ask: Callable[[str], str]
    head: Callable[[], float | None]  # how far the head is from where it started, metres
    tell: Callable[[str], object] = print

    def prompt(self, words: str) -> str:
        answer = str(self.ask(words)).strip().lower()
        self.log.event("answer", prompt=words, answer=answer)
        return answer

    def sit_here(self) -> None:
        getattr(self.head, "restart", lambda: None)()  # without a camera there is nothing to restart

    def head_moved(self, when: str) -> float | None:
        moved = self.head()
        self.log.event("head", when=when, moved_m=moved)
        return moved

    def attempt(self, name: str, action: Callable[[], object], check: Callable[[object], str] | None = None,
                before: str = ""):
        """Do one step until it passes its check, or the user accepts it or stops."""
        while True:
            if before:
                self.prompt(before)
            value, problem = _try(action, check)
            if not problem:
                return value
            self.log.event("problem", step=name, problem=problem)
            keep = "" if value is None else ", c to go on anyway"
            answer = self.prompt(f"Problem with {name}: {problem}\nPress Enter to try again{keep}, or q to stop.")
            if answer == "q":
                raise Stopped(name)
            if answer == "c" and value is not None:
                return value


def _try(action: Callable[[], object], check: Callable[[object], str] | None) -> tuple[object, str]:
    """What the step gave, and what is wrong with it ("" for nothing)."""
    value = None
    try:
        value = action()
        return value, check(value) if check else ""
    except (RuntimeError, OSError, SystemExit) as error:
        return value, str(error)


def run_session(session: Session, report: dict) -> None:
    args, rig = session.args, session.rig
    frequencies = session.attempt("listening for the noise", lambda: rig.find_tones(args.listen_sec, args.max_tones),
                                  before="Start the noise, sit as you will sit and press Enter.")
    report["frequencies_hz"] = list(frequencies)
    session.tell("the MacBook hears " + ", ".join(f"{f:.2f} Hz" for f in frequencies))
    noise, report["mac_scatter"] = _quiet_noise(session)
    report["mac_noise"], report["probe_amplitude"] = noise, args.probe_amplitude

    def speaker_test() -> list:
        session.sit_here()  # asked to keep still: this is where later movement is measured from
        return learn_speakers(args, rig, len(frequencies))

    references = session.attempt("the speaker test", speaker_test,
                                 lambda found: _unheard_speaker(found, args.probe_amplitude, np.abs(noise)),
                                 before="Keep still and press Enter: each speaker plays a short test tone.")
    session.head_moved("seated")
    report["speakers"] = [{"paths": r.paths, "drift": r.drift} for r in references]
    references = tune_in(rig, references)

    ears = []
    for side in SIDES:
        ears.append(session.attempt(
            f"the {side.upper()} ear hold", lambda: learn_ear(args, rig, references),
            lambda found: _bad_hold(found, ears, args.probe_amplitude, np.abs(noise)),
            before=f"Hold the phone at your {side.upper()} ear, microphone by the ear, and press Enter."))
    report["ear_responses"] = {side: [{"noise": e.noise, "paths": e.paths} for e in ear]
                               for side, ear in zip(SIDES, ears, strict=True)}
    report["head_moved_holds_m"] = session.head_moved("after the holds")

    session.prompt("Put the phone down, sit as before and press Enter to start cancelling.")
    followers = start_following(args, rig, references, list(zip(*ears, strict=True)))
    follow(rig, followers, args.hold_sec)
    report["ears"] = [_check_ear(session, followers, side) for side in SIDES]
    report["head_moved_check_m"] = session.head_moved("after the check")
    report["command_share_of_limit"] = max(float(np.abs(f.commands(0.0)).max()) / f.limit for f in followers)
    report["followers"] = [{"aim": f.aim, "held": f.held, "drift": f.drift} for f in followers]
    rig.play(np.zeros((len(followers), 2), dtype=complex))
    report["noise_change"] = float(np.linalg.norm(_quiet_noise(session)[0]) / np.linalg.norm(noise)) - 1.0


def _quiet_noise(session: Session) -> tuple[np.ndarray, float]:
    """Each tone's level with our speakers silent, and how much one reading differs from the next."""
    levels = []
    for _ in range(QUIET_READINGS):
        session.rig.sleep(session.args.window_sec)
        levels.append(np.abs(session.rig.mac_tones(session.args.window_sec)[0]))
    levels = np.array(levels)
    mean = levels.mean(axis=0)
    return mean, float(np.median(levels.std(axis=0, ddof=1) / np.maximum(mean, 1e-12)))


def _unheard_speaker(references: list, probe: float, noise: np.ndarray) -> str:
    heard = np.array([np.abs(r.paths) * probe for r in references])  # tone, speaker
    for column, side in enumerate(SIDES):
        if np.all(heard[:, column] < 0.05 * noise):
            return f"the {side} speaker was not heard. Check the Mac's output device and volume."
    return ""


def _bad_hold(found: list, earlier: list, probe: float, noise: np.ndarray) -> str:
    at_phone = np.array([abs(e.noise) for e in found]) * noise
    heard = np.array([np.abs(e.paths) * probe for e in found])
    for column, side in enumerate(SIDES):
        if np.all(heard[:, column] < 0.05 * np.maximum(at_phone, noise)):
            return f"the phone did not hear the {side} speaker. Is the phone's microphone uncovered?"
    if earlier and _alike(found, earlier[0]):
        return "the readings are the same as for the other ear. Did the phone move to this ear?"
    return ""


def _alike(one: list, other: list) -> bool:
    values = [np.concatenate([[e.noise, *e.paths] for e in ear]) for ear in (one, other)]
    return float(np.linalg.norm(values[0] - values[1]) / np.linalg.norm(values[1])) < 0.2  # ears differ far more


def _check_ear(session: Session, followers: list, side: str) -> dict:
    """The level of each tone at one ear with the anti-tones on and off."""
    rig = session.rig

    def measure():
        follow(rig, followers, 3.0)
        on = np.abs(rig.phone_tones()[0])
        rig.play(np.zeros((len(followers), 2), dtype=complex))
        rig.sleep(SETTLE_SEC)
        off = [np.abs(rig.phone_tones()[0]) for _ in range(2)]
        follow(rig, followers, 1.0)
        return on, off

    on, off = session.attempt(f"the {side.upper()} ear check", measure,
                              before=f"Hold the phone at your {side.upper()} ear again and press Enter.")
    mean_off = (off[0] + off[1]) / 2.0
    total = _decibels(np.linalg.norm(mean_off), np.linalg.norm(on))
    session.tell(f"{side} ear: {total:.1f} dB quieter with the anti-tones on")
    return {"side": side, "reduction_db": total,
            "tones_db": [_decibels(a, b) for a, b in zip(mean_off, on, strict=True)],
            "off_levels": mean_off,
            "phone_scatter": float(np.median(np.abs(off[0] - off[1]) / np.maximum(mean_off, 1e-12)) / math.sqrt(2.0))}


def _decibels(off: float, on: float) -> float:
    return 20.0 * math.log10(max(float(off), 1e-9) / max(float(on), 1e-9))
