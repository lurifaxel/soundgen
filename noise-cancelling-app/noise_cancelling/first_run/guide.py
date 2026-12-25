"""Walk the user through the first test, checking each step before going on.

`run_session` is the whole run in order. It only touches the hardware through `rig`, asks through
`ask` and reads the head through `head`, so that the same steps run on a Mac, in the rehearsal room
and in a replay. A step that fails says what to do and can be tried again.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.ear_session import (
    LEVELLED,
    MAX_LEVELLING,
    MAX_MISFIT,
    back_off_if_distorting,
    follow,
    hush,
    learn_ear,
    learn_speakers,
    tune_in,
    warn_if_unsteady,
)
from noise_cancelling.first_run.calibration import Calibration, ear_still_fits, ears_today, kept
from noise_cancelling.first_run.checks import (
    PATH_CHANGE,
    Runaway,
    RunawayGuard,
    Stopped,
    louder_test,
    path_change,
)
from noise_cancelling.first_run.ear_check import check_ear
from noise_cancelling.first_run.listen import listen_after_checks, random_pick, typed
from noise_cancelling.first_run.outlook import expected_db, outlook, ratio_note, self_over_noise, self_warning, verdict
from noise_cancelling.first_run.phone_spot import PhoneSpot, clock_rates
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.recover import Cancelling
from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.solve.ear_positions import HeadAim, MeasuredPosition, ears_at

AT_CAP = 0.94  # the follower stops at 0.95 of the cap, to leave room for its ripple: there it is held back
SIDES = ("left", "right")
QUIET_READINGS = 4
LOW_HZ = 150.0
ALIKE, ALIKE_LOW = 0.2, 0.03  # speaker paths differing less than this mean the phone did not move; low pitches
CALIBRATION_TRIES = 3
MAX_FAILURES = 3  # of one step, before more tries are a waste of the person's time
PHONE_SILENT = "no calibration reading from the phone"
PHONE_WAIT_SEC = 180.0  # to find the phone locked and unlock it
KEEP_VOLUME = "Leave the Mac's volume alone: the app sets it and stops if it changes."
# The head positions measured after the first, as asked and as (right, towards the screen, up) in metres.
PLACES = (("about 8 cm to your right", (0.08, 0.0, 0.0)),
          ("about 8 cm to your left of where you started", (-0.08, 0.0, 0.0)),
          ("about 8 cm towards the screen", (0.0, 0.08, 0.0)),
          ("about 8 cm away from the screen", (0.0, -0.08, 0.0)))
CHECK_PLACE = ("about 5 cm to your right", (0.05, 0.0, 0.0))  # between measured places


@dataclass
class Session:
    """What every step needs."""

    args: object  # as `ear_session.parse_args` gives them
    rig: object
    log: SessionLog
    ask: Callable[[str], str]
    head: Callable[[], float | None]  # how far the head is from where it started, metres
    tell: Callable[[str], object] = print
    positions: int = 1  # how many head positions to measure
    saved: Calibration | None = None  # from an earlier run, instead of ear holds
    quick: tuple[str, bool] | None = None  # the near ear and whether only it counts, for `quick.py`
    listen_rounds: int | None = None  # the listening mode after the checks, with this many blind rounds
    key: Callable[[], str | None] = typed
    checks: int = 1  # how many an unattended run does, for `one_ear.py`
    pick: Callable[[], str] = random_pick  # whether a blind round plays
    phone_clock_ppm: float | None = None  # given: while listening, the phone on a shoulder helps (`phone_spot.py`)
    phone_spot: PhoneSpot | None = None  # once it has been measured there

    def prompt(self, words: str) -> str:
        self.log.event("prompt", words=words)  # before the answer, so that a run stopped here shows it
        answer = str(self.ask(words)).strip().lower()
        self.log.event("answer", prompt=words, answer=answer)
        return answer

    def sit_here(self) -> None:
        getattr(self.head, "restart", lambda: None)()  # without a camera there is nothing to restart

    def has_camera(self) -> bool:
        return hasattr(self.head, "offset")

    def offset(self) -> np.ndarray | None:
        """Which way the head has moved, if the camera can tell."""
        if not self.has_camera():
            return None
        offset = self.head.offset()
        self.log.event("offset", offset_m=None if offset is None else [float(v) for v in offset])
        return None if offset is None else np.asarray(offset, dtype=float)

    def head_moved(self, when: str) -> float | None:
        moved = self.head()
        self.log.event("head", when=when, moved_m=moved)
        return moved

    def attempt(self, name: str, action: Callable[[], object], check: Callable[[object], str] | None = None,
                before: str = ""):
        """Do one step until it passes its check, or the user accepts it or stops.

        After `MAX_FAILURES` it stops by itself, unless the step gave something to go on with.
        """
        failures = 0
        while True:
            if before:
                self.prompt(before)
            value, problem = _try(action, check)
            if not problem:
                return value
            self.log.event("problem", step=name, problem=problem)
            if problem == PHONE_SILENT and self._phone_returns():
                continue  # not the step's fault, so not counted against it
            failures += 1
            if self._go_on_anyway(name, problem, value, failures):
                return value

    def _phone_returns(self) -> bool:
        """Say that the phone has gone quiet, and why it might have, and wait for it."""
        self.tell("The phone has stopped answering. Unlock it, open the Noise app and keep it on the screen. "
                  "This goes on by itself when the phone answers.")
        back = self.rig.wait_for_phone(PHONE_WAIT_SEC)
        if back:
            self.tell("the phone answers again")
        return back

    def _go_on_anyway(self, name: str, problem: str, value: object, failures: int) -> bool:
        """Ask what to do about a failed step: True to go on with what it gave, False to try again."""
        if failures >= MAX_FAILURES:
            if value is not None and self.prompt(
                    f"Problem with {name}: {problem}\nIt has failed {failures} times, so more tries are unlikely "
                    "to help. Type c to go on anyway, or press Enter to stop.") == "c":
                return True
            raise Stopped(f"{name} failed {failures} times: {problem}")
        keep = "" if value is None else ", c to go on anyway"
        answer = self.prompt(f"Problem with {name}: {problem}\nPress Enter to try again{keep}, or q to stop.")
        if answer == "q":
            raise Stopped(name)
        return answer == "c" and value is not None


def _try(action: Callable[[], object], check: Callable[[object], str] | None) -> tuple[object, str]:
    """What the step gave, and what is wrong with it ("" for nothing)."""
    value = None
    try:
        value = action()
        return value, check(value) if check else ""
    except (RuntimeError, OSError, SystemExit) as error:
        return value, str(error)


def run_session(session: Session, report: dict, steps: Callable[[Session, dict], None] | None = None) -> None:
    try:
        (steps or _steps)(session, report)
    except Runaway as problem:
        session.log.event("runaway", problem=str(problem))
        session.tell(str(problem))
        raise Stopped(str(problem)) from problem
    except Spoiled as problem:  # outside the steps that can mend it
        session.rig.play(np.zeros((len(session.rig.frequencies), 2), dtype=complex))
        session.tell(f"Stopped, and the anti-tones are off: {problem}. Run again.")
        raise Stopped(str(problem)) from problem


def _steps(session: Session, report: dict) -> None:
    args, rig = session.args, session.rig
    frequencies = session.attempt("listening for the noise", lambda: rig.find_tones(args.listen_sec, args.max_tones),
                                  before="Start the noise, sit as you will sit and press Enter.")
    report["frequencies_hz"] = list(frequencies)
    session.tell("the MacBook hears " + ", ".join(f"{f:.2f} Hz" for f in frequencies))
    noise, report["mac_scatter"] = _quiet_noise(session)
    report["mac_noise"], report["probe_amplitude"] = noise, args.probe_amplitude

    references, ears, positions = _calibrate(session, report, noise)
    warn_if_unsteady(frequencies, ears, report)
    report["ear_responses"] = {side: [{"noise": e.noise, "paths": e.paths, "misfit": e.misfit} for e in ear]
                               for side, ear in zip(SIDES, ears, strict=True)}
    report["positions_m"] = [p.offset.tolist() for p in positions]
    report["head_moved_holds_m"] = session.head_moved("after the holds")
    report["expected_db"] = expected_db(ears, noise, args.max_anti_amplitude)
    session.tell(outlook(report["expected_db"]))
    report["self_over_noise"] = self_over_noise(ears, references, noise, args.max_anti_amplitude)
    if warning := self_warning(report["self_over_noise"]):
        session.tell(warning)

    session.prompt("Put the phone down, sit as before and press Enter to start cancelling. The anti-tones are "
                   f"quiet: what you should notice is the hum getting weaker, not a new sound. {KEEP_VOLUME}")
    _cancel(session, report, noise, references, positions)


def _cancel(session: Session, report: dict, noise: np.ndarray, references: list, positions: list) -> None:
    """Cancel and check each ear. A stall or a volume change on the way is mended, and the step done again."""
    args, rig = session.args, session.rig

    def distortion_test(cancelling: Cancelling, followers: list) -> None:
        report["spill"] = session.attempt("the distortion test", lambda: back_off_if_distorting(rig, followers))

    cancelling = Cancelling(session, references, positions, lambda: _calibrate(session, report, noise),
                            distortion_test)
    report["recoveries"] = cancelling.recoveries
    kept = {"holding": False}  # the head's aim and the runaway guard, until a recovery makes new followers

    def guard() -> RunawayGuard:
        if kept.get("after") != len(cancelling.recoveries):
            head = _reaiming(session, cancelling.positions)
            kept.update(after=len(cancelling.recoveries), head=head, guard=RunawayGuard(rig, head))
        if isinstance(kept["head"], HeadAim):
            kept["head"].holding = kept["holding"]
        return kept["guard"]

    aimed = cancelling.run(lambda followers: [f.aim for f in followers])
    # A saved calibration that no longer fits can make the ears louder, so it is checked before playing on.
    cancelling.run(lambda followers: follow(rig, followers, 0.0 if session.saved else args.hold_sec, guard()))
    kept["holding"] = True  # from here the phone is at an ear, in front of the face
    report["ears"] = [cancelling.run(lambda followers, side=side: check_ear(session, followers, side, guard()))
                      for side in SIDES]
    for side, expected, check in zip(SIDES, report["expected_db"], report["ears"], strict=True):
        session.tell(verdict(side, expected, check["reduction_db"]))
    if len(positions) == 1:
        _tell_ratios(session, report["ears"], cancelling.positions[0])
    report["head_moved_check_m"] = session.head_moved("after the check")
    if len(positions) > 1:
        report["ears_moved"] = cancelling.run(lambda followers: _check_moved(session, followers, guard(), aimed))
    if session.saved:
        _judge_saved(session, report)
    if session.listen_rounds is not None:
        kept["holding"] = False  # the phone is down again, so a face out of sight is a reason to fall silent
        _listen(session, report, cancelling, guard, kept)
    _finish(session, report, noise, cancelling)


def _phone_on_shoulder(session: Session, cancelling: Cancelling) -> PhoneSpot | None:
    """Measure the phone where it now rests, to help while listening. None if the Mac has to do alone."""
    args, rig = session.args, session.rig
    session.prompt("Rest the phone on your shoulder, where it can stay without moving, and press Enter. You will "
                   f"hear faint test tones once more. Sit still until they end. {KEEP_VOLUME}")
    rates = clock_rates(rig.frequencies, session.phone_clock_ppm)

    def measure(followers: list) -> list:
        hush(rig, followers)
        return learn_ear(args, rig, cancelling.references, rates)

    try:
        spot = cancelling.run(measure)
    except (RuntimeError, OSError) as problem:
        session.tell(f"The phone's help is off: {problem}. The Mac's microphone does it alone.")
        return None
    if max(tone.misfit for tone in spot) > MAX_MISFIT:
        session.tell("The phone's help is off: its readings on your shoulder were unsteady. The Mac's microphone "
                     "does it alone.")
        return None
    session.log.event("phone_spot", noise=[t.noise for t in spot], paths=[t.paths for t in spot], rates=rates)
    return PhoneSpot(rig, spot, rates)


def _listen(session: Session, report: dict, cancelling: Cancelling, guard: Callable, kept: dict) -> None:
    """The listening mode, with the phone on a shoulder as a second reference if asked for."""
    spot = session.phone_spot = (_phone_on_shoulder(session, cancelling)
                                 if session.phone_clock_ppm is not None else None)
    if spot:  # in the place of the head's aim, until a recovery makes new followers
        kept.update(after=len(cancelling.recoveries), head=spot, guard=RunawayGuard(session.rig, spot))
    listen_after_checks(session, report, cancelling, guard)
    if spot:
        report["phone_spot"] = spot.report()
        session.tell(spot.in_words())


def _finish(session: Session, report: dict, noise: np.ndarray, cancelling: Cancelling) -> None:
    """Silence, and see whether the desk is still as it was."""
    args, rig = session.args, session.rig
    followers = cancelling.run(lambda followers: followers)
    checks = report["ears"] + report.get("ears_moved", [])
    report["command_share_of_limit"] = max(check["command_share"] for check in checks)
    if report["command_share_of_limit"] >= AT_CAP:
        session.tell("warning: the anti-tones reached the speaker cap (--max-anti-amplitude), so the reductions "
                     "may be smaller than they could be. Turn the noise down and run again.")
    report["followers"] = [{"aim": f.aim, "held": f.held, "drift": f.drift} for f in followers]
    rig.play(np.zeros((len(followers), 2), dtype=complex))
    try:
        report["speaker_change"] = path_change(cancelling.references,
                                               learn_speakers(args, rig, len(rig.frequencies)))
        if report["speaker_change"] > PATH_CHANGE:
            session.tell(f"warning: the speaker paths changed {report['speaker_change']:.0%} during the run, "
                         "so something on the desk or in the sound settings changed")
        report["noise_change"] = float(np.linalg.norm(_quiet_noise(session)[0]) / np.linalg.norm(noise)) - 1.0
    except Spoiled as problem:  # the results are in: nothing left to mend
        session.tell(f"{problem}, after the last check. The results above stand.")


def _calibrate(session: Session, report: dict, noise: np.ndarray) -> tuple[list, list, list[MeasuredPosition]]:
    """The speaker test and the ear holds, redone if spoiled."""
    def test_and_hold() -> tuple[list, list, list[MeasuredPosition]]:
        references = _test_speakers(session, report, noise)
        _find_face(session)
        saved = session.saved
        measured = _reuse(session, report, references) if saved else _measure_places(session, references, noise)
        report["calibration"] = kept(list(session.rig.frequencies), references, measured[1])
        return references, *measured
    return _redone_if_spoiled(session, "the speaker test and ear holds", test_and_hold)


def _redone_if_spoiled(session: Session, what: str, calibrate: Callable[[], tuple]) -> tuple:  # stall or volume
    for attempt in range(1, CALIBRATION_TRIES + 1):
        try:
            session.rig.watch()
            return calibrate()
        except Spoiled as problem:
            session.rig.play(np.zeros((len(session.rig.frequencies), 2), dtype=complex))
            session.log.event("problem", step="the calibration", problem=str(problem))
            if attempt == CALIBRATION_TRIES:
                session.tell(f"Stopped: {problem}. That was try {attempt} of {CALIBRATION_TRIES}.")
                raise Stopped(str(problem)) from problem
            session.tell(f"{problem}. What was measured no longer holds, so {what} start again. "
                         "Leave the volume keys alone and close other busy programs.")


def _reuse(session: Session, report: dict, references: list) -> tuple[list, list[MeasuredPosition]]:
    """The saved ears in place of the holds, carried over to today's speaker test."""
    try:
        positions, unlike = ears_today(session.saved, list(session.rig.frequencies), references)
    except ValueError as problem:
        session.tell(f"The saved calibration does not fit: {problem}. Run without --reuse.")
        raise Stopped(str(problem)) from problem
    report["reused_speaker_unlikeness"] = unlike
    if unlike > PATH_CHANGE:
        session.tell("warning: the speakers no longer sound as they did at the MacBook microphone, so something "
                     "has moved. Expect the saved calibration not to fit.")
    seat = ears_at(positions, np.zeros(3)) if len(positions) > 1 else positions[0].tones
    return [list(side) for side in zip(*seat, strict=True)], positions


def _judge_saved(session: Session, report: dict) -> None:
    worse = [check["side"] for check in report["ears"]
             if not ear_still_fits(session.saved.ears_db[check["side"]], check["reduction_db"])]
    report["saved_calibration_fits"] = not worse
    report["calibration"]["ears_db"] = session.saved.ears_db
    session.tell(f"The saved calibration no longer fits at the {' and '.join(worse)} ear: something has moved. "
                 "Run again without --reuse." if worse else "The saved calibration still fits.")


def _find_face(session: Session) -> None:
    """Better to hear of a camera that cannot see you now than after all the holds."""
    if session.positions > 1 and session.has_camera():
        session.attempt("the camera", session.offset, lambda seen: "" if seen is not None else
                        "the camera cannot see your face. Face the screen with light on your face, then keep still")


def _test_speakers(session: Session, report: dict, noise: np.ndarray) -> list:
    args, rig = session.args, session.rig
    tones = len(rig.frequencies)

    def speaker_test() -> list:
        session.sit_here()  # asked to keep still: this is where later movement is measured from
        return learn_speakers(args, rig, tones)

    references = session.attempt("the speaker test", speaker_test,
                                 lambda found: _unheard_speaker(found, args.probe_amplitude, np.abs(noise)),
                                 before=("Sit as before. " if session.positions > 1 else "")
                                 + "Keep still and press Enter: each speaker plays a short test tone. It is "
                                 f"meant to be faint, and at a low pitch you may not hear it. {KEEP_VOLUME}")
    session.head_moved("seated")
    report["speakers"] = [{"paths": r.paths, "drift": r.drift} for r in references]
    references = tune_in(rig, references)
    report["speaker_level_change"] = louder_test(args, rig, references)
    if report["speaker_level_change"] > PATH_CHANGE:
        session.tell(f"warning: played at another level, the speakers sound {report['speaker_level_change']:.0%} "
                     "different from expected. Lower the Mac's volume or --max-anti-amplitude.")
    return references


def _hold_both(session: Session, references: list, noise: np.ndarray) -> list:
    """The phone at each ear in turn: for each side, what that ear hears of each tone."""
    ears = []
    for side in SIDES:
        ears.append(session.attempt(
            f"the {side.upper()} ear hold", lambda: learn_ear(session.args, session.rig, references),
            lambda found: _judge_hold(session, found, ears, noise),
            before=f"Hold the phone at your {side.upper()} ear, microphone by the ear, and press Enter. "
                   f"You will hear faint test tones, or hardly any at a low pitch. {KEEP_VOLUME}"))
    return ears


def _measure_places(session: Session, references: list, noise: np.ndarray) -> tuple[list, list[MeasuredPosition]]:
    """The ears at each place asked for: the first one's readings, and every place with where it was.

    Places are where the user sits and around it. Four leave out the seat itself: in simulation the
    four around it do as well as all five.
    """
    places = [("", (0.0, 0.0, 0.0)), *PLACES[: session.positions - 1]]
    if session.positions == 4:
        places = list(PLACES)
    if session.positions > 1 and not session.has_camera():
        session.tell("without the camera the head cannot be followed, so only this position is measured")
        places = [("", (0.0, 0.0, 0.0))]
    first, positions = None, []
    for words, asked in places:
        if words:
            session.prompt(f"Move your head {words}, keep it there and press Enter.")
        ears = _hold_both(session, references, noise)
        first = first or ears
        seen = session.offset()
        if seen is None and words:
            session.tell("the camera did not see your face, so the position is taken to be as asked")
        positions.append(MeasuredPosition(np.array(asked) if seen is None else seen, list(zip(*ears, strict=True))))
    return first, positions


def _reaiming(session: Session, positions: list[MeasuredPosition]) -> Callable[[list], None]:
    """What `follow` calls to keep the aim on the head. With one position there is nothing to do."""
    if len(positions) < 2 or not session.has_camera():
        return lambda followers: None
    return HeadAim(positions, session.offset, lambda words: session.tell(words))  # `tell` changes while listening


def _check_moved(session: Session, followers: list, again: Callable, aimed: list) -> list[dict]:
    """With the head somewhere else: how much quieter when re-aimed, and when the aim is left as it was."""

    def left_as_it_was(followers: list) -> None:
        for follower, wanted in zip(followers, aimed, strict=True):
            follower.aim = wanted

    hush(session.rig, followers)
    session.prompt(f"Move your head {CHECK_PLACE[0]}, keep it there and press Enter.")
    kept = RunawayGuard(session.rig, left_as_it_was)
    return [check_ear(session, followers, side, again, kept) for side in SIDES]


def _tell_ratios(session: Session, checks: list[dict], position: MeasuredPosition) -> None:
    for i, (side, check) in enumerate(zip(SIDES, checks, strict=True)):
        ears = [tone[i] for tone in position.tones]
        if note := ratio_note(side, ears, check["off_levels"], check["mac_levels"]):
            session.tell(note)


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


def _judge_hold(session: Session, found: list, earlier: list, noise: np.ndarray) -> str:
    """What is wrong with an ear hold, and whether another try is worth it."""
    args = session.args
    heard = np.array([np.abs(e.paths).sum() for e in found]) * args.max_anti_amplitude
    at_ear = np.array([abs(e.noise) for e in found]) * np.abs(noise)
    faint = 0.0 < float(np.min(heard / np.maximum(at_ear, 1e-12))) < 1.0  # for the weakest tone
    problem = _bad_hold(found, earlier, args.probe_amplitude, np.abs(noise), max(session.rig.frequencies))
    if not problem and faint:
        session.tell("warning: the speakers are quieter than the noise at this ear, so expect only a small "
                     "reduction there.")
    if problem.startswith("the readings are unsteady"):
        problem += (" The speakers are also quieter than the noise here, so another try is unlikely to help."
                    if faint else " One more try is worth it if something moved or made a noise.")
    return problem


def _bad_hold(found: list, earlier: list, probe: float, noise: np.ndarray, highest_hz: float = LOW_HZ) -> str:
    worst = max(response.misfit for response in found)
    at_phone = np.array([abs(e.noise) for e in found]) * noise
    heard = np.array([np.abs(e.paths) * probe for e in found])
    for column, side in enumerate(SIDES):
        if np.all(heard[:, column] < 0.05 * np.maximum(at_phone, noise)):
            return f"the phone did not hear the {side} speaker. Is the phone's microphone uncovered?"
    alike = ALIKE_LOW if highest_hz < LOW_HZ else ALIKE
    if earlier and _alike(found, earlier[0], alike):
        return "the readings are the same as for the other ear. Did the phone move to this ear?"
    if max(response.levelling for response in found) > MAX_LEVELLING:
        return f"{LEVELLED}. Do not go on anyway: cancelling could make your ears louder."
    if worst > MAX_MISFIT:
        return f"the readings are unsteady ({worst:.0%} unexplained). Hold still in a quiet moment."
    return ""


def _alike(one: list, other: list, within: float) -> bool:
    """Was the phone at the same place both times? Then the speakers sound the same.

    Only the speakers are compared. A low hum sounds nearly the same at both ears and is far
    bigger than the test tones, so with it in the comparison two different ears look alike.
    At a low pitch the speakers too sound nearly the same at both ears, as these are close
    together for a wave of 3 m, and only readings that all but repeat say the phone stayed.
    """
    # A turn of the phone's clock between the holds turns noise and speakers alike, so take it out.
    first, second = (np.concatenate([e.paths * np.exp(-1j * np.angle(e.noise)) for e in ear]) for ear in (one, other))
    return float(np.linalg.norm(first - second) / max(np.linalg.norm(second), 1e-12)) < within
