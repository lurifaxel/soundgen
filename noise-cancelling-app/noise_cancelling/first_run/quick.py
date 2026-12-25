"""The quick mode: a new low hum, with one short hold of the phone beside an ear. Start at `quick_steps`.

No saved calibration and no ear holds. The phone measures the noise and both speakers about 10 cm from
one ear, the anti-tones are aimed to silence that spot, and the MacBook microphone follows the noise from
there. A low hum is much the same at both ears, a higher one is not, so above `BOTH_EARS_HZ` it runs only
with `--near-only`. Each ear is then measured once with the anti-tones on and off, the far one first, and
an ear made louder ends the run. See docs/experiments/2026-12-25_00-40_quick_mode_built.md.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.ear_session import back_off_if_distorting, follow, learn_ear, warn_if_unsteady
from noise_cancelling.first_run.checks import RunawayGuard, Stopped
from noise_cancelling.first_run.ear_check import check_ear
from noise_cancelling.first_run.guide import (
    KEEP_VOLUME,
    SIDES,
    _finish,
    _judge_hold,
    _quiet_noise,
    _redone_if_spoiled,
    _test_speakers,
)
from noise_cancelling.first_run.listen import listen_after_checks
from noise_cancelling.first_run.recover import Cancelling
from noise_cancelling.solve.ear_positions import MeasuredPosition

BOTH_EARS_HZ = 151.0  # above this the far ear is often made louder (simulated)
FAR_LOUDER_DB = 3.0  # with --near-only the far ear may get this much louder before the run ends
SPOT = "about 10 cm out from your {ear} ear and a little forward, microphone towards you"


def quick_steps(session, report: dict) -> None:
    args, rig = session.args, session.rig
    near, near_only = session.quick
    report["quick"] = {"near": near, "near_only": near_only}
    frequencies = session.attempt("listening for the noise", lambda: rig.find_tones(args.listen_sec, args.max_tones),
                                  before="Start the noise, sit as you will sit and press Enter.")
    report["frequencies_hz"] = list(frequencies)
    session.tell("the MacBook hears " + ", ".join(f"{f:.2f} Hz" for f in frequencies))
    if not near_only and max(frequencies) > BOTH_EARS_HZ:
        session.tell(f"The quick mode does both ears only up to 150 Hz, and this noise has {max(frequencies):.0f} Hz. "
                     "Add --near-only to quieten just the ear beside the phone, or do the ear holds.")
        raise Stopped("too high a pitch for both ears")
    noise, report["mac_scatter"] = _quiet_noise(session)
    report["mac_noise"], report["probe_amplitude"] = noise, args.probe_amplitude

    def test_and_hold() -> tuple[list, list, list[MeasuredPosition]]:
        references = _test_speakers(session, report, noise)
        spot = session.attempt(
            "the hold beside your ear", lambda: learn_ear(args, rig, references),
            lambda found: _judge_hold(session, found, [], noise),
            before=f"Hold the phone {SPOT.format(ear=near.upper())}, keep still and press Enter. {KEEP_VOLUME}")
        position = MeasuredPosition(np.zeros(3), [[one] for one in spot])
        return references, [spot], [position]

    def calibrate() -> tuple[list, list, list[MeasuredPosition]]:
        return _redone_if_spoiled(session, "the speaker test and the hold", test_and_hold)

    def distortion_test(cancelling: Cancelling, followers: list) -> None:
        report["spill"] = session.attempt("the distortion test", lambda: back_off_if_distorting(rig, followers))

    references, spots, positions = calibrate()
    warn_if_unsteady(frequencies, spots, report)
    cancelling = Cancelling(session, references, positions, calibrate, distortion_test)
    report["recoveries"] = cancelling.recoveries

    def guard() -> RunawayGuard:
        return RunawayGuard(rig, lambda followers: None)

    far = SIDES[1 - SIDES.index(near)]
    allowed = -FAR_LOUDER_DB if near_only else 0.0
    report["ears"] = []
    for side, least in ((far, allowed), (near, 0.0)):
        check = cancelling.run(lambda followers, side=side: check_ear(session, followers, side, guard()))
        report["ears"].append(check)
        if check["reduction_db"] < least:
            session.tell(f"The {side} ear gets louder this way, so the anti-tones stay off. "
                         "Do the ear holds instead: run without --quick.")
            raise Stopped(f"the {side} ear was made louder")
    if near_only and report["ears"][0]["reduction_db"] < 0.0:
        session.tell(f"Note: the {far} ear is a little louder with the anti-tones on. You asked for the {near} one.")
    session.tell(f"Cancelling for {args.hold_sec:.0f} s. Put the phone down and sit as before.")
    cancelling.run(lambda followers: follow(rig, followers, args.hold_sec, guard()))
    if session.listen_rounds is not None and not near_only:
        listen_after_checks(session, report, cancelling, guard)
    _finish(session, report, noise, cancelling)
