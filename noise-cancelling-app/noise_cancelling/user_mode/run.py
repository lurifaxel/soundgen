"""The sound side of user mode: listen, measure if needed, keep it quiet. Start at `run`.

`window.py` starts this as a process of its own and reads the screens to show from its output (lines
starting `ui `). It types back the lines `live_ears.py` knows. Each run leaves `runs/user/<time>/report.json`
with what happened and how much the user had to do.

    python -m noise_cancelling.user_mode.run    # without the window: the screens are printed

Every start asks how to tune it: by ear, or with the phone. A phone measurement that was kept
(`runs/user/ears.json`) is offered too, and then starts with no phone.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from noise_cancelling import ear_session, live_ears_run
from noise_cancelling.ear_rig import Rig
from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.listen.hum_check import check
from noise_cancelling.live_ears_raw import recorder
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.mac_mic import open_phone
from noise_cancelling.play.closing import close_or_exit
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.keys import single_keys
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.continuous_follow import ContinuousFollower
from noise_cancelling.testbed.mac_audio import (
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)
from noise_cancelling.user_mode import leaving
from noise_cancelling.user_mode.bed import OTHER_SIDE, SIDE_NAMES, BedSession
from noise_cancelling.user_mode.beside import BesideSession
from noise_cancelling.user_mode.by_ear_screens import QuietByEar
from noise_cancelling.user_mode.phone_page import address, phone_ready, wait_for_server
from noise_cancelling.user_mode.session import NO_HUM, SCREENS, QuietSession

SCREEN_LINE = "ui "  # then the screen as JSON
MAX_TONES = 5
LISTEN_SEC = 4.0  # the least the hum check takes
CAMERA_LID_DEG = 110.0
AGAIN = [("Try again", "again")]
CLOSE_SEC = 2.0  # to close the camera and the sound
WITH_PHONE = ("With your phone", "p")
BY_EAR = ("By ear, with sliders", "e")
AS_BEFORE = ("Same as last time", "k")  # on the kept phone measurement


def show(screen: dict) -> None:
    print(SCREEN_LINE + json.dumps(screen), flush=True)


def stopped(why: str) -> None:
    show({"screen": "stopped", "title": "Quiet is off", "text": why, "buttons": AGAIN})


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=live_ears_run.EARS_VOLUME, choices=range(76), metavar="0-75",
                        help="the Mac's volume")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--phone-mic", default="", metavar="NAME",
                        help="use this microphone of the Mac as the phone, such as iPhone: no page or server")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT)
    parser.add_argument("--first-time", action="store_true", help="forget what was measured before")
    parser.add_argument("--no-camera", action="store_true", help="press a button instead of being seen")
    parser.add_argument("--by-ear", action="store_true", help="for tests: straight to the slider, with no phone")
    parser.add_argument("--beside", action="store_true", help="the phone already lies beside the head: measure there")
    parser.add_argument("--bed", action="store_true", help="quiet at the upper ear of someone lying down")
    parser.add_argument("--try-again", action=argparse.BooleanOptionalAction, default=True,
                        help="with --bed: after the safety stop, wait and start again, three times at most")
    return parser.parse_args(argv)


def plain(screen: str, **changed: object) -> None:
    title, text, buttons = SCREENS[screen]
    show({"screen": screen, "title": title, "text": text, "buttons": buttons, **changed})


def steady_hum(mac: MacAudio) -> float | None:
    """The loudest steady tone in the latest few seconds, with nothing playing."""
    time.sleep(LISTEN_SEC)
    try:
        tones = [tone for tone in check(mac.recent(LISTEN_SEC)[0]).tones if tone.steady]
    except ValueError:  # silence
        return None
    return tones[0].frequency_hz if tones else None


def wait_for_hum(mac: MacAudio, read: Callable[[], str | None]) -> bool:
    """Listen until there is a hum to work on. False if told to stop first."""
    plain("listening")
    waiting = False
    while (hum := steady_hum(mac)) is None:
        if not waiting:
            plain("waiting")
            waiting = True
        if read() == "q":
            return False
    plain("found", text=f"It's at about {hum:.0f} Hz.")
    return True


def which_ear(read: Callable[[], str | None]) -> str:
    """"l" or "r", as the person in bed says, or "q"."""
    plain("which_ear")
    while (line := read()) not in ("l", "r", "q"):
        time.sleep(0.1)
    return line


def ask_first(args, read: Callable[[], str | None]) -> str:
    """What has to be known before anything is heard. In bed: which ear is up, "l" or "r". Otherwise how to tune
    it, which goes into `args`, and "". "q" if told to stop."""
    args.measure = False  # with the phone, anew
    if args.bed:
        return which_ear(read)
    if args.beside:
        args.no_camera = True  # the phone does not move
        return ""
    if args.by_ear:
        return ""
    buttons = [WITH_PHONE, BY_EAR]
    if saved_ears("").is_file():
        buttons = [AS_BEFORE, *buttons]
    plain("how", buttons=buttons)
    keys = {key for _, key in buttons}
    while (line := read()) not in (*keys, "q"):
        time.sleep(0.1)
    args.by_ear, args.measure = line == BY_EAR[1], line == WITH_PHONE[1]
    return "q" if line == "q" else ""


class Camera:
    """The camera, opening beside the listening and the speaker test. Calling it waits for it."""

    def __init__(self, log: SessionLog) -> None:
        self.head = None
        self._thread = threading.Thread(target=self._open, args=(log,), daemon=True)
        self._thread.start()

    def _open(self, log: SessionLog) -> None:
        self.head = live_ears_run._camera(log, CAMERA_LID_DEG)

    def __call__(self):
        self._thread.join()
        return self.head

    def ready(self, seconds: float = 1.0):
        """The camera if it is open by now: at the end it is not worth a wait."""
        self._thread.join(seconds)
        return self.head


def saved_ears(side: str) -> Path:
    """Where the measurement is kept: one ear in bed is kept apart from the day's two."""
    return APP_ROOT / "runs" / "user" / (f"bed-{SIDE_NAMES[side]}.json" if side else "ears.json")


def forget(in_bed: bool) -> None:
    """For `--first-time`: in bed, both sides."""
    for one in (OTHER_SIDE if in_bed else [""]):
        saved_ears(one).unlink(missing_ok=True)


def by_ear_store() -> Path:
    """Where what was found with no phone is kept."""
    return APP_ROOT / "runs" / "user" / "by_ear_2.json"  # 2: earlier ones hold settings cut off at the limit


def _without_phone(session: QuietSession, read) -> None:
    """Go on by ear, where that is what was chosen."""
    if session.by_ear:
        session.without_phone = QuietByEar(session.rig, session.args, read=read, show=show, store=by_ear_store(),
                                           references=getattr(session, "references", None))
        session.without_phone.opened = session.began
        session.without_phone.run()


def _why_it_stopped(session: QuietSession) -> str:
    """In plain words, or "" where the user turned it off."""
    return (session.without_phone and session.without_phone.why) or session.why


def quiet(args, log: SessionLog, mac: MacAudio, camera: Camera | None, store: Path, read, began: float,
          side: str, begun: list[QuietSession]) -> QuietSession | None:
    """Keep it quiet until told to stop, listening for a hum first where none has been measured. Each session
    is in `begun` from the start, as closing the window interrupts this before it returns."""
    session = None
    # With ears saved, ear mode finds the tone itself. By ear would stop with an error on one that has only just begun.
    listen = not args.beside and (args.by_ear or args.measure or not store.is_file())  # beside: it waits itself
    while not listen or wait_for_hum(mac, read):
        session = _session(args, mac, camera, store, read, began, side)
        session.takes = log.folder
        session.use_saved = not args.measure
        begun.append(session)
        if args.by_ear:
            session.by_ear = True
        else:
            session.run()
        _without_phone(session, read)
        if session.why != NO_HUM:
            break
        listen = True
    return session


def run(args: argparse.Namespace, read: Callable[[], str | None]) -> None:
    """The caller has set the volume and the sound output."""
    began = time.monotonic()
    log = SessionLog.new(APP_ROOT / "runs" / "user")
    sys.setswitchinterval(live_ears_run.SWITCH_SEC)
    mac = MacAudio(ToneSet(SAMPLE_RATE, MAX_TONES))
    stream = camera = None
    begun: list[QuietSession] = []
    watched = leaving.watch(mac.hush)
    try:
        if args.first_time:
            forget(args.bed)
            by_ear_store().unlink(missing_ok=True)
        if (side := ask_first(args, read)) == "q":
            return
        stream = mac.open(resolve_input_device(args.microphone),
                          resolve_output_device(args.speakers, role="anti")[0])
        stream.start()
        while True:
            store = saved_ears(side)
            # The camera only says where the phone is: after turning over, a side measured before needs neither.
            if not (args.no_camera or args.by_ear) and (camera is None or not store.is_file()):
                camera = Camera(log)
            session = quiet(args, log, mac, camera, store, read, began, side, begun)
            if not getattr(session, "turned_over", False):
                break
            side = OTHER_SIDE[side]
        if why := session and _why_it_stopped(session):
            stopped(why)
    except (RuntimeError, OSError, SystemExit) as problem:
        print("problem:", problem, flush=True)
        stopped(f"Something went wrong: {problem}")
    except KeyboardInterrupt:
        pass
    finally:
        mac.hush()
        _finish(args, log, begun, stream, camera and camera.ready())
        watched()


def _session(args, mac: MacAudio, camera: Camera | None, store: Path, read, began: float,
             side: str) -> QuietSession:
    settings = ear_session.parse_args([])
    settings.speakers, settings.microphone = args.speakers, args.microphone
    phone = open_phone(args.phone_mic, args.server_url, args.server_root)
    if not args.phone_mic:
        wait_for_server(args.server_url)
    phone.prepare()
    rig = Rig(mac, phone)
    rig.volume_check_sec = live_ears_run.VOLUME_EVERY_SEC
    rig.tone_floor_db = live_ears_run.FAINTEST_TONE_DB
    rig.listen_ahead = True  # the sound has been on since before the camera started
    ready = (lambda: phone.streaming) if args.phone_mic else (lambda: phone_ready(args.server_url))
    kind = partial(BedSession, side=side, try_again=args.try_again) if side else QuietSession
    kind = BesideSession if args.beside else kind
    if kind is QuietSession:  # at a desk twice the hums get quieter (simulated); bed and beside keep their own
        kind = partial(QuietSession, follower=ContinuousFollower)
    return kind(rig, phone, mac.player, args=settings, positions=1, camera=camera, max_tones=MAX_TONES,
                        take_raw=recorder(rig, phone, settings), store=store, read=read, began=began, show=show,
                        phone_ready=ready, address=address)


def _by_ear_history(session: QuietSession | None) -> dict:
    return {"by_ear": session.without_phone.history} if session and session.without_phone else {}


def _finish(args, log: SessionLog, begun: list[QuietSession], stream, head) -> None:
    """Keep what happened, and only then close: stopping the sound can hang."""
    session = begun[-1] if begun else None
    hassle = session.hassle() if session else {}
    log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                              "camera": "off" if args.no_camera else "open" if head else "not opened, see events.jsonl",
                              "hassle": hassle, "history": session.history if session else [],
                              **_by_ear_history(session)})
    print("saved", log.folder / "report.json", flush=True)
    closers = [stream.stop, stream.close] if stream else []
    close_or_exit(log.close, *([head.close] if head else []), *closers, seconds=CLOSE_SEC)  # the sound, last


def main(argv: list[str] | None = None) -> None:
    args = parse(argv)
    os.environ["NOISE_VIEW_IN_WINDOW"] = "1"  # the camera's page must not open a browser
    try:
        if not route_macos_output(args.speakers)["ok"]:  # the volume limit is on the Mac's current output
            print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
        lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
        ensure_macos_output_volume(args.volume)
    except (RuntimeError, OSError, SystemExit) as problem:
        stopped(f"I couldn't set your Mac's sound: {problem}")
        return
    with single_keys() as read:
        run(args, read)


if __name__ == "__main__":
    sys.stdout = leaving.Unbroken(sys.stdout)  # the window that reads it may go first
    main()
    leaving.end()
