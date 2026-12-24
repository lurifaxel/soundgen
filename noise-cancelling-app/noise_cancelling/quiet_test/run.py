"""Measure the MacBook speakers and the phone in a quiet room. See docs/quiet-test.md.

    python scripts/quiet_test.py
    python scripts/quiet_test.py --rehearse     # the same steps on a made-up desk, no hardware

It needs no noise and cancels nothing. Everything is saved in `runs/sessions/<time>/`.
"""

from __future__ import annotations

import argparse
import contextlib
from collections.abc import Callable
from pathlib import Path

from noise_cancelling.ear_rig import Rig
from noise_cancelling.ear_session import MAX_PHONE_TONES
from noise_cancelling.ear_session import parse_args as ear_args
from noise_cancelling.first_run.checks import mac_volume, note_stream
from noise_cancelling.first_run.guide import Session, Stopped
from noise_cancelling.first_run.recording import RecordingMacAudio, RecordingPhone, RecordingRig
from noise_cancelling.first_run.run import note_trouble
from noise_cancelling.first_run.session_log import (
    NOISE_QUESTION,
    ROOM_QUESTION,
    SESSIONS,
    SessionLog,
    code_version,
)
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.quiet_test.analyse import analyse
from noise_cancelling.quiet_test.made_up_desk import FAULTS, MadeUpDesk
from noise_cancelling.quiet_test.results import in_words
from noise_cancelling.quiet_test.sounds import TonesAndSweeps
from noise_cancelling.quiet_test.steps import Bench, run_steps
from noise_cancelling.see.debug_view import DebugView, sound_levels

QUESTION = "Anything worth noting about the desk, the room or the phone's case (Enter to skip)?"
TEST_AMPLITUDE = 0.02


def main(argv: list[str] | None = None, ask: Callable[[str], str] | None = None) -> Path:
    args, rest = parse_args(argv)
    # Its speaker steps compare this level with the loudest, so it stays low here (first_run plays louder).
    settings = ear_args(["--probe-amplitude", str(TEST_AMPLITUDE), *rest])
    log = SessionLog.new(args.sessions)
    print("This records sound, which may hold speech. It stays in", log.folder, flush=True)
    with contextlib.ExitStack() as closing:
        closing.callback(log.close)
        answer = ask or (lambda prompt: input(prompt + " "))
        if args.rehearse:
            desk = MadeUpDesk(log, tuple(args.fault))
            closing.callback(desk.mac.close)
            bench, answer = _bench(desk.rig, log), desk.listening_to(answer)
        else:
            view = DebugView() if args.debug else None
            if view is not None:
                closing.callback(view.close)
            bench = _bench(_hardware(settings, log, closing, view), log)
        closing.callback(bench.rig.finish)  # the phone's last recording, however the run ends
        _run(args, rest, settings, Session(settings, bench.rig, log, answer, lambda: None), bench)
    print("saved in", log.folder)
    return log.folder


def _run(args, rest, settings, session: Session, bench: Bench) -> None:
    log, report = session.log, {"test": "quiet", "rehearsal": args.rehearse}
    notes = {question: session.prompt(question) for question in (ROOM_QUESTION, NOISE_QUESTION, QUESTION)}
    log.event("settings", ear_args=rest)
    log.write("session.json", {"test": "quiet", "code": code_version(), "options": vars(args),
                               "ear_settings": vars(settings), "notes": notes, "sample_rate": SAMPLE_RATE})
    log.event("volume", when="start", percent=(volume := mac_volume()))
    try:
        run_steps(session, bench, long_gain=args.long_gain)
    except (Stopped, KeyboardInterrupt) as stop:
        report["stopped"] = str(stop) or "interrupted"
        print("stopped; what was measured is saved", flush=True)
    finally:
        bench.use(())
        bench.rig.finish()
        note_trouble(log, volume, report)
        report.update(analyse(log.folder))
        log.write("report.json", report)
    print("\n" + "\n".join(in_words(report)) + "\n")


def _bench(rig: Rig, log: SessionLog) -> Bench:
    return Bench(RecordingRig(rig, log), rig.mac, rig.phone)


def _hardware(settings, log: SessionLog, closing: contextlib.ExitStack, view: DebugView | None) -> Rig:
    """Open the sound and the phone, and note how to close each."""
    phone = RecordingPhone(settings.server_url, settings.server_root, log)
    mac = RecordingMacAudio(TonesAndSweeps(SAMPLE_RATE, MAX_PHONE_TONES), log)
    closing.callback(mac.close)
    stream = mac.open(resolve_input_device(settings.microphone),
                      resolve_output_device(settings.speakers, role="anti")[0])
    closing.callback(stream.close)
    closing.callback(stream.stop)
    stream.start()
    if view is not None:
        view.sound = lambda: sound_levels(mac, phone)
    note_stream(log, stream)
    phone.prepare()
    return Rig(mac, phone)


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, list[str]]:
    """This script's options; anything else is passed to the ear session (see run_ears.py --help)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rehearse", action="store_true", help="use a made-up desk instead of the hardware")
    parser.add_argument("--fault", action="append", default=[], choices=FAULTS, help="rehearse something going wrong")
    parser.add_argument("--debug", action="store_true", help="show the sound levels live in the browser")
    parser.add_argument("--long-gain", action="store_true",
                        help="20 more seconds of quiet, to catch a phone gain that adjusts slowly")
    parser.add_argument("--sessions", type=Path, default=SESSIONS)
    return parser.parse_known_args(argv)


if __name__ == "__main__":
    main()
