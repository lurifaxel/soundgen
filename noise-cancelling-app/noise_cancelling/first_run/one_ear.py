"""An unattended run: the phone stays in one place, which counts as the only ear. Start at `one_ear_steps`.

Nobody is there, so nothing is asked (`run.py` answers every prompt with Enter, and a step that keeps
failing ends the run). The speaker test, one hold where the phone lies, then cancelling with the phone
heard with the anti-tones on and off, `--checks` times with `--hold-sec` of cancelling before each.
`scripts/unattended_run.py` runs a series of these. Volume, its limit and the runaway stop are the
same as in every run.
"""

from __future__ import annotations

from noise_cancelling.ear_session import back_off_if_distorting, follow, learn_ear, warn_if_unsteady
from noise_cancelling.first_run.checks import RunawayGuard, Stopped
from noise_cancelling.first_run.ear_check import check_ear
from noise_cancelling.first_run.guide import (
    _finish,
    _judge_hold,
    _quiet_noise,
    _redone_if_spoiled,
    _test_speakers,
)
from noise_cancelling.first_run.outlook import expected_db
from noise_cancelling.first_run.recover import Cancelling
from noise_cancelling.solve.ear_positions import MeasuredPosition

SPOT = "phone"  # what the one place is called where the other modes say "left" and "right"
LOUDER_DB = 3.0  # this much louder with the anti-tones on ends the run


def one_ear_steps(session, report: dict) -> None:
    args, rig = session.args, session.rig
    frequencies = session.attempt("listening for the noise", lambda: rig.find_tones(args.listen_sec, args.max_tones),
                                  before="Unattended: listening.")
    report["frequencies_hz"] = list(frequencies)
    session.tell("the MacBook hears " + ", ".join(f"{f:.2f} Hz" for f in frequencies))
    noise, report["mac_scatter"] = _quiet_noise(session)
    report["mac_noise"], report["probe_amplitude"] = noise, args.probe_amplitude

    def test_and_hold() -> tuple[list, list, list[MeasuredPosition]]:
        references = _test_speakers(session, report, noise)
        ear = session.attempt("the hold", lambda: learn_ear(args, rig, references),
                              lambda found: _judge_hold(session, found, [], noise), before="Unattended: the hold.")
        report["ear_responses"] = {SPOT: [{"noise": e.noise, "paths": e.paths, "misfit": e.misfit} for e in ear]}
        report["expected_db"] = expected_db([ear], noise, args.max_anti_amplitude)
        session.tell(f"expect at most {report['expected_db'][0]:.0f} dB at the phone")
        return references, [ear], [MeasuredPosition(session.offset(), [[one] for one in ear])]

    def calibrate() -> tuple[list, list, list[MeasuredPosition]]:
        return _redone_if_spoiled(session, "the speaker test and the hold", test_and_hold)

    def distortion_test(cancelling: Cancelling, followers: list) -> None:
        report["spill"] = session.attempt("the distortion test", lambda: back_off_if_distorting(rig, followers))

    references, ears, positions = calibrate()
    warn_if_unsteady(frequencies, ears, report)
    cancelling = Cancelling(session, references, positions, calibrate, distortion_test)
    report["recoveries"] = cancelling.recoveries

    def guard() -> RunawayGuard:
        return RunawayGuard(rig, lambda followers: None)

    report["ears"] = []
    for number in range(1, session.checks + 1):
        cancelling.run(lambda followers: follow(rig, followers, args.hold_sec, guard()))
        check = cancelling.run(lambda followers: check_ear(session, followers, SPOT, guard()))
        report["ears"].append(check)
        session.log.event("check", number=number, of=session.checks, reduction_db=check["reduction_db"])
        if check["reduction_db"] < -LOUDER_DB:
            raise Stopped("the anti-tones made it louder at the phone")
    _finish(session, report, noise, cancelling)
