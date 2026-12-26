"""The sound side of user mode: listen, measure if needed, keep it quiet. Start at `run`.

`window.py` starts this as a process of its own and reads the screens to show from its output (lines
starting `ui `). It types back the lines `live_ears.py` knows. Each run leaves `runs/user/<time>/report.json`
with what happened and how much the user had to do.

    python -m noise_cancelling.user_mode.run    # without the window: the screens are printed

The first time, or when the saved measurement no longer fits, the phone is needed. Otherwise it starts on
what was measured before (`runs/user/ears.json`), with no phone.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from noise_cancelling import ear_session, live_ears_run
from noise_cancelling.ear_rig import Rig
from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.listen.hum_check import check
from noise_cancelling.live_ears_raw import recorder
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import STEADY_MIC, Phone
from noise_cancelling.play.closing import close_or_exit
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.keys import single_keys
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.testbed.mac_audio import (
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)
from noise_cancelling.user_mode.phone_page import address, phone_ready, wait_for_server
from noise_cancelling.user_mode.session import QuietSession

SCREEN_LINE = "ui "  # then the screen as JSON
MAX_TONES = 5
LISTEN_SEC = 6.0
CAMERA_LID_DEG = 110.0
AGAIN = [("Try again", "again")]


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
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT)
    parser.add_argument("--first-time", action="store_true", help="forget what was measured before")
    parser.add_argument("--no-camera", action="store_true", help="press a button instead of being seen")
    return parser.parse_args(argv)


def hum_words(mac: MacAudio) -> str | None:
    """Listen with nothing playing. What it hears in plain words, or None where there is no hum to work on."""
    show({"screen": "listening", "title": "Listening to your room", "text": "A few seconds. Nothing is played.",
          "buttons": []})
    try:
        time.sleep(LISTEN_SEC)
        tones = [tone for tone in check(mac.recent(LISTEN_SEC)[0]).tones if tone.steady]
    except ValueError:
        return None
    if not tones:
        return None
    return f"I hear a hum at about {tones[0].frequency_hz:.0f} Hz. I can try to make it quieter."


def run(args: argparse.Namespace, read: Callable[[], str | None]) -> None:
    """The caller has set the volume and the sound output."""
    began = time.monotonic()
    log = SessionLog.new(APP_ROOT / "runs" / "user")
    store = APP_ROOT / "runs" / "user" / "ears.json"
    if args.first_time:
        store.unlink(missing_ok=True)
    sys.setswitchinterval(live_ears_run.SWITCH_SEC)
    mac = MacAudio(ToneSet(SAMPLE_RATE, MAX_TONES))
    stream = head = session = None
    try:
        stream = mac.open(resolve_input_device(args.microphone),
                          resolve_output_device(args.speakers, role="anti")[0])
        stream.start()
        if not store.is_file():
            if not (words := hum_words(mac)):
                stopped("I don't hear a steady hum that I can make quieter. Rushing, speech and music are "
                        "beyond me.")
                return
            show({"screen": "found", "title": "Found a hum", "text": words, "buttons": []})
        head = None if args.no_camera else live_ears_run._camera(log, CAMERA_LID_DEG)
        session = _session(args, mac, head, store, read, began)
        session.run()
        if session.why:
            stopped(session.why)
    except (RuntimeError, OSError, SystemExit) as problem:
        print("problem:", problem, flush=True)
        stopped(f"Something went wrong: {problem}")
    except KeyboardInterrupt:
        pass
    finally:
        _finish(args, log, session, stream, head)


def _session(args, mac: MacAudio, head, store: Path, read, began: float) -> QuietSession:
    settings = ear_session.parse_args([])
    settings.speakers, settings.microphone = args.speakers, args.microphone
    phone = Phone(args.server_url, args.server_root, STEADY_MIC)
    wait_for_server(args.server_url)
    phone.prepare()
    rig = Rig(mac, phone)
    rig.volume_check_sec = live_ears_run.VOLUME_EVERY_SEC
    rig.tone_floor_db = live_ears_run.FAINTEST_TONE_DB
    rig.listen_ahead = True  # the sound has been on since before the camera started
    return QuietSession(rig, phone, mac.player, args=settings, positions=1, head=head, max_tones=MAX_TONES,
                        take_raw=recorder(rig, phone, settings), store=store, read=read, began=began, show=show,
                        phone_ready=lambda: phone_ready(args.server_url), address=address)


def _finish(args, log: SessionLog, session: QuietSession | None, stream, head) -> None:
    """Keep what happened, and only then close: stopping the sound can hang."""
    hassle = session.hassle() if session else {}
    log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                              "hassle": hassle, "history": session.history if session else []})
    print("saved", log.folder / "report.json", flush=True)
    closers = [close for close in (stream.stop, stream.close)] if stream else []
    close_or_exit(*closers, *([head.close] if head else []), log.close)


def main(argv: list[str] | None = None) -> None:
    args = parse(argv)
    os.environ["NOISE_VIEW_IN_WINDOW"] = "1"  # the camera's page must not open a browser
    try:
        if not route_macos_output(args.speakers)["ok"]:  # the volume limit is on the Mac's current output
            print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
        lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
        ensure_macos_output_volume(args.volume)
    except (RuntimeError, OSError, SystemExit) as problem:
        stopped(f"I couldn't set the Mac's sound: {problem}")
        return
    with single_keys() as read:
        run(args, read)


if __name__ == "__main__":
    main()
