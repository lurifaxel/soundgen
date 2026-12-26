"""The first test on the Mac, guided and recorded. See docs/first-test.md.

    python scripts/first_run.py
    python scripts/first_run.py --rehearse          # the same steps in a made-up room, no hardware

Everything is saved in `runs/sessions/<time>/`.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
from collections.abc import Callable
from pathlib import Path

import numpy as np

from noise_cancelling.ear_rig import Rig
from noise_cancelling.ear_session import parse_args as ear_args
from noise_cancelling.first_run import calibration
from noise_cancelling.first_run.camera import HeadWatch
from noise_cancelling.first_run.checks import mac_volume, note_stream
from noise_cancelling.first_run.compare import as_table, compare_with_simulator
from noise_cancelling.first_run.guide import Session, Stopped, run_session
from noise_cancelling.first_run.listen import typed
from noise_cancelling.first_run.one_ear import one_ear_steps
from noise_cancelling.first_run.phone_spot import CLOCK_PPM
from noise_cancelling.first_run.quick import quick_steps
from noise_cancelling.first_run.recording import RecordingMacAudio, RecordingPhone, RecordingRig
from noise_cancelling.first_run.rehearsal import FAULTS, SimulatedRig
from noise_cancelling.first_run.session_log import (
    NOISE_QUESTION,
    ROOM_QUESTION,
    SESSIONS,
    SessionLog,
    code_version,
    read_events,
)
from noise_cancelling.first_run.summary import write_summary
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.play.players import ToneSet
from noise_cancelling.play.test_noise import TestNoise, mac_tone
from noise_cancelling.see.debug_view import DebugView, sound_levels
from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, lower_output_volume, route_macos_output

MAC_SPEAKERS = "MacBook Pro Speakers"
WIRED_PROBE = 0.01  # the first test tones on speakers whose own volume is not known
QUESTIONS = (ROOM_QUESTION,
             NOISE_QUESTION,
             "Anything else to note, such as where the noise comes from (Enter to skip)?")


def main(argv: list[str] | None = None, ask: Callable[[str], str] | None = None,
         key: Callable[[], str | None] = typed) -> Path:
    args, rest = parse_args(argv)
    settings = ear_args(rest)
    # A limit the user gave stands, and speakers with their own knob are never turned up.
    given = any(word.startswith("--max-vo") for word in rest)
    settings.volume_by_need = not given and settings.speakers == MAC_SPEAKERS
    saved = _saved(args)  # before anything opens, so that a wrong folder stops here
    log = SessionLog.new(args.sessions)
    print("This records sound, which may hold speech. It stays in", log.folder, flush=True)
    report: dict = {"rehearsal": args.rehearse}
    with contextlib.ExitStack() as closing:
        closing.callback(log.close)
        closing.callback(lambda: write_summary(log.folder, report))  # runs after the report is written
        closing.callback(lambda: log.write("report.json", report))  # also after a failure
        answer = ask or (lambda prompt: input(prompt + " "))
        if args.one_ear:
            answer = ask or (lambda prompt: "")  # nobody is there
        if args.rehearse:
            rig, head, answer = _rehearsal(args, answer)
        else:
            rig, head = _hardware(args, settings, log, closing)
        recorded = RecordingRig(rig, log)
        closing.callback(recorded.finish)  # the phone's last recording, however the run ends
        try:
            _run(args, rest, settings, log, recorded, head, answer, report, saved, key)
        except BaseException as problem:  # whatever ends a run is worth knowing afterwards
            report.setdefault("stopped", str(problem) or type(problem).__name__)
            raise
    print("saved in", log.folder)
    return log.folder


def _run(args, rest, settings, log, rig, head, ask, report, saved, key) -> None:
    session = Session(settings, rig, log, ask, head, positions=len(saved.places) if saved else args.positions,
                      saved=saved, tell=_telling(log), quick=(args.quick, args.near_only) if args.quick else None,
                      listen_rounds=args.listen_rounds if args.listen else None, key=key, checks=args.checks,
                      phone_clock_ppm=args.phone_clock_ppm if args.phone_spot else None)
    log.write("session.json", {"code": code_version(), "options": vars(args), "ear_settings": vars(settings),
                               "sample_rate": SAMPLE_RATE})  # already, in case the run ends at a question
    # A reused calibration means the same room and noise, so what was said of them still holds.
    notes = _notes_of(args) if saved else {question: session.prompt(question) for question in QUESTIONS}
    _use_distance(head, args.distance_cm)
    log.event("settings", ear_args=rest, positions=args.positions, listen_rounds=session.listen_rounds,
              quick=session.quick, phone_clock_ppm=session.phone_clock_ppm)
    log.write("session.json", {"code": code_version(), "options": vars(args), "ear_settings": vars(settings),
                               "notes": notes, "sample_rate": SAMPLE_RATE, "camera": getattr(head, "setup", None)})
    log.event("volume", when="start", percent=(volume := mac_volume()))
    try:
        run_session(session, report, _steps_for(args))
    except (Stopped, KeyboardInterrupt) as stop:
        report["stopped"] = str(stop) or "interrupted"
        print("stopped; what was measured is saved", flush=True)
        return
    finally:
        note_trouble(log, getattr(rig.rig, "volume_set", None) or volume, report)
    if args.mac_tone:
        print("The noise came from the Mac's own speaker: this shows the run works, not how much a noise "
              "from the room would be reduced.", flush=True)
    if not args.quick and not args.one_ear:  # which measure no two ears to compare
        report["against_simulator"] = compare_with_simulator(report)
        print(as_table(report["against_simulator"]))


def _steps_for(args):
    """The steps of this kind of run, or None for the plain one."""
    if args.one_ear:
        return one_ear_steps
    return quick_steps if args.quick else None


def _notes_of(args) -> dict[str, str]:
    """The answers given to the run whose calibration is reused."""
    try:
        return json.loads((Path(args.reuse) / "session.json").read_text(encoding="utf-8")).get("notes") or {}
    except (OSError, ValueError):
        return {}


def _saved(args) -> calibration.Calibration | None:
    if not args.reuse:
        return None
    if args.reuse == "last":
        args.reuse = str(calibration.last(args.sessions, args.rehearse))
    folder = Path(args.reuse)
    print("reusing the ear measurements in", folder, flush=True)
    return calibration.load(folder, args.rehearse)


def _telling(log: SessionLog) -> Callable[[str], None]:
    """Show a message and keep it with the run."""

    def tell(words: str) -> None:
        log.event("say", words=words)
        print(words, flush=True)

    return tell


def warn_if_busy() -> None:
    """Other heavy work makes the sound stall, which spoils a run."""
    try:
        load = os.getloadavg()[0]
    except (AttributeError, OSError):
        return
    if load > 0.6 * (os.cpu_count() or 1):
        print(f"warning: the computer is busy (load {load:.0f}), which can make the sound stall. Close other "
              "programs, tests and uploads first.", flush=True)


def note_trouble(log: SessionLog, volume: int | None, report: dict) -> None:
    """Say whether the volume was changed or audio was lost during the run."""
    after = mac_volume()
    log.event("volume", when="end", percent=after)
    report["audio_problems"] = sum(event["kind"] == "audio_status" for event in read_events(log.folder))
    if report["audio_problems"]:
        print(f"warning: the sound system reported {report['audio_problems']} problems, such as lost audio", flush=True)
    if after != volume:
        print(f"warning: the volume changed from {volume} to {after} during the run", flush=True)


def _use_distance(head, answer: str) -> None:
    """Give the camera the measured distance, which settles how large the face is."""
    if not answer or not hasattr(head, "use_distance"):
        return
    try:
        cm = float(answer.replace(",", ".").removesuffix("cm"))
    except ValueError:
        cm = 0.0
    if not 30.0 <= cm <= 120.0:
        print(f"'{answer}' is not a distance from 30 to 120 cm, so the camera goes without it", flush=True)
        return
    head.use_distance(cm / 100.0)


def _rehearsal(args, answer: Callable[[str], str]):
    """A made-up room: each prompt also moves the made-up phone."""
    rig = SimulatedRig(tuple(args.fault))

    def ask(prompt: str) -> str:
        rig.ask(prompt)
        return answer(prompt)

    def head() -> float | None:
        return None if args.no_camera else float(np.linalg.norm(rig.offset()))

    if not args.no_camera:
        head.offset, head.restart = rig.offset, rig.restart
    return rig, head, ask


def _use_wired_speakers(settings) -> None:
    """Make them the Mac's output, so that the volume limit is on them, and start quietly.

    Their own volume knob is beyond that limit.
    """
    if not route_macos_output(settings.speakers)["ok"]:
        raise SystemExit(f"set the Mac's sound output to {settings.speakers} and run again")
    settings.probe_amplitude = min(settings.probe_amplitude, WIRED_PROBE)
    print(f"\nPlaying through {settings.speakers}. FIRST turn their own volume knob nearly all the way down: the "
          "app's limit does not cover it. If a speaker is then not heard, turn it up a little and try again.\n",
          flush=True)


def _set_volume(percent: int) -> None:
    """Start at the volume limit, up or down: a run started on a quiet Mac could not hear its own test tone."""
    lower_output_volume(percent)  # first: this stops the run if a louder Mac cannot be turned down
    if ensure_macos_output_volume(percent).get("ok"):
        print(f"the Mac's volume is set to {percent} (change with --max-volume)", flush=True)


def _hardware(args, settings, log: SessionLog, closing: contextlib.ExitStack):
    """Open the sound, the noise, the phone and the camera, and note how to close each."""
    warn_if_busy()
    phone = RecordingPhone(settings.server_url, settings.server_root, log, keep_audio=args.phone_audio)
    mac = RecordingMacAudio(ToneSet(SAMPLE_RATE, settings.max_tones), log)
    closing.callback(mac.close)
    anti = resolve_output_device(settings.speakers, role="anti")[0]
    if settings.speakers != MAC_SPEAKERS:
        _use_wired_speakers(settings)
    _set_volume(settings.max_volume)
    stream = mac.open(resolve_input_device(settings.microphone), anti)
    closing.callback(stream.close)
    closing.callback(stream.stop)
    stream.start()
    note_stream(log, stream)
    phone.prepare()
    if args.source_wav:
        noise = TestNoise(args, anti)
        closing.callback(noise.stream.close)
        closing.callback(noise.stream.stop)
        noise.stream.start()
    if args.mac_tone:
        tone = mac_tone(anti, args.mac_tone)
        closing.callback(tone.close)
        closing.callback(tone.stop)
        tone.start()
    view = None
    if args.debug:
        view = DebugView(sound=lambda: sound_levels(mac, phone))
        closing.callback(view.close)  # registered before the camera watch, so closed after it
    head = _camera(args, log, closing, view)
    rig = Rig(mac, phone)
    rig.may_turn_up = settings.volume_by_need
    return rig, head


def _camera(args, log: SessionLog, closing: contextlib.ExitStack, view: DebugView | None = None):
    if args.no_camera:
        return lambda: None
    try:
        watch = HeadWatch(log, index=args.camera, lid_deg=args.lid_deg,
                          video=log.folder / "video.mp4" if args.save_video else None, view=view)
    except (RuntimeError, ImportError, OSError) as problem:
        print(f"No camera ({problem}). Going on without it: keep your head still.", flush=True)
        log.event("camera_missing", problem=str(problem))
        return lambda: None
    closing.callback(watch.close)

    def head() -> float | None:
        return watch.moved()

    head.setup, head.restart, head.offset = watch.setup, watch.restart, watch.offset
    head.use_distance = watch.use_distance
    return head


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, list[str]]:
    """This script's options; anything else is passed to the ear session (see run_ears.py --help)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rehearse", action="store_true", help="use a made-up room instead of the hardware")
    parser.add_argument("--fault", action="append", default=[], choices=FAULTS, help="rehearse something going wrong")
    parser.add_argument("--sessions", type=Path, default=SESSIONS)
    parser.add_argument("--positions", type=int, default=1, choices=(1, 3, 4, 5),
                        help="head positions to measure; more than one re-aims as you move (needs the camera)")
    parser.add_argument("--reuse", metavar="FOLDER", help="skip the ear holds: use those of an earlier session, or "
                        "'last'. Only for the same noise with the Mac and noise unmoved")
    parser.add_argument("--listen", action="store_true", help="after the checks, keep cancelling while you sit: Enter "
                        "switches it off and on, then a blind test")
    parser.add_argument("--listen-rounds", type=int, default=8, help="rounds of the blind test with --listen")
    parser.add_argument("--phone-spot", action="store_true", help="with --listen: the phone rests on your "
                        "shoulder and helps the Mac's microphone follow the noise (experimental)")
    parser.add_argument("--phone-clock-ppm", type=float, default=CLOCK_PPM,
                        help="with --phone-spot: the phone's sample clock against the Mac's, as measured")
    parser.add_argument("--quick", choices=("left", "right"), help="a new low hum: one short hold of the phone beside "
                        "this ear instead of the ear holds, up to 150 Hz")
    parser.add_argument("--near-only", action="store_true", help="with --quick: only that ear counts, at any pitch")
    parser.add_argument("--one-ear", action="store_true", help="unattended: nothing is asked, and where the phone "
                        "lies is the only ear")
    parser.add_argument("--checks", type=int, default=1, help="with --one-ear: how many times to hear the phone with "
                        "the anti-tones on and off, --hold-sec of cancelling apart")
    parser.add_argument("--no-camera", action="store_true")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--lid-deg", type=float, default=110.0, help="how far the lid is open; 90 is upright")
    parser.add_argument("--distance-cm", default="", help="camera to the bridge of your nose, if you know it; "
                        "only makes the saved positions truer in size")
    parser.add_argument("--debug", action="store_true", help="show the camera and sound levels in the browser")
    parser.add_argument("--phone-audio", action="store_true", help="also keep the phone's raw sound of every reading, "
                        "to check a doubtful one; adds about 3 s to each")
    parser.add_argument("--save-video", action="store_true", help="also keep the camera's video, which shows you")
    noise = parser.add_mutually_exclusive_group()
    noise.add_argument("--source-wav", type=Path, help="play this noise on a second speaker")
    noise.add_argument("--mac-tone", type=float, metavar="HZ",
                       help="without a second speaker: the Mac's left speaker plays this tone as the noise. "
                       "An easy case that only shows the run works")
    parser.add_argument("--source-peak", type=float, default=0.07)
    parser.add_argument("--source-output-device", default="Huset JBL Flip 6")
    args, rest = parser.parse_known_args(argv)
    args.source_tones, args.add_tones, args.replace = "", "", False  # what TestNoise also reads
    if args.quick and (args.reuse or args.positions > 1):
        parser.error("--quick takes no --reuse or --positions")
    if args.phone_spot and (not args.listen or args.quick or args.positions > 1):
        parser.error("--phone-spot needs --listen, and takes no --quick or --positions")
    if args.one_ear:
        if args.quick or args.reuse or args.listen or args.positions > 1:
            parser.error("--one-ear takes no --quick, --reuse, --listen or --positions")
        args.no_camera = True
    return args, rest


if __name__ == "__main__":
    main()
