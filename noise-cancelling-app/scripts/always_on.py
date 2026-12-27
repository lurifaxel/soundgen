#!/usr/bin/env python3
"""Quiet low hums around the Mac by itself, with nothing measured at your ears. See noise_cancelling/always_on.

    python scripts/always_on.py

y: it got quieter (keep it, at full strength)   n: not quieter (one hum at a time)   o: off / on   q: stop
Each run leaves `runs/always-on/<time>/report.json`, second by second, and ends with a RESULT: PASS or FAIL line.
Unattended: `--seconds 60 --expect 150`.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.always_on.chair import Chair  # noqa: E402
from noise_cancelling.always_on.decide import Context  # noqa: E402
from noise_cancelling.always_on.live import SLOTS, Live  # noqa: E402
from noise_cancelling.always_on.verdict import verdict  # noqa: E402
from noise_cancelling.ear_rig import Rig  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog, encode  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.play.keys import TOGGLE, single_keys  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.see.apart import WatchApart  # noqa: E402
from noise_cancelling.solve.start_guess import mac_model, profile  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

CAMERA_EVERY_SEC = 0.2  # whether anyone is there needs no more
HELP = "y: that got quieter   n: it did not: try one hum at a time, or the next setting   o: off / on   q: stop"


def open_camera(folder: Path) -> Chair:
    """The camera, to go quiet when the chair is empty. Without it everything else works."""
    try:
        chair = Chair(WatchApart(folder, every_sec=CAMERA_EVERY_SEC))
    except Exception as problem:  # whatever is wrong with the camera, the hum is still quieted
        print(f"no camera ({problem}): it will not go quiet when you leave", flush=True)
        return Chair()
    print("the camera is on: quiet after 10 s with nobody in view, back when you are", flush=True)
    return chair


def run(live: Live, read, seconds: float, chair: Chair | None = None) -> None:
    chair = chair or Chair()
    off = False
    while not live.stopped and live.at < seconds * SAMPLE_RATE:
        key = read()
        if key == "q":
            return
        if key in ("o", TOGGLE):
            off = not off
            print("switched OFF" if off else "on again", flush=True)
        elif key not in (None, "y", "n"):  # `live` says what these two do
            print(HELP, flush=True)
        live.step(Context(face=chair.face(), off=off, quieter=key == "y", worse=key == "n"))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=70, choices=range(76), metavar="0-75", help="the Mac's volume")
    parser.add_argument("--minutes", type=float, default=60.0)
    parser.add_argument("--seconds", type=float, help="stop after this long, for a run nobody watches")
    parser.add_argument("--expect", type=float, metavar="HZ", help="the pitch played, for the pass or fail at the end")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--no-camera", action="store_true", help="do not go quiet when the chair is empty")
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)

    log = SessionLog.new(APP_ROOT / "runs" / "always-on")
    mac = MacAudio(ToneSet(SAMPLE_RATE, SLOTS))
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    live, chair = None, Chair()
    try:
        chair = chair if args.no_camera else open_camera(log.folder / "camera")  # before the sound starts
        stream.start()
        live = Live(Rig(mac, None), ear_session.parse_args([]), mac_model(), say=lambda words: print(words, flush=True))
        live.delay_sec = float(np.sum(getattr(stream, "latency", 0.0)))
        print(f"profile: {profile()} ({mac_model() or 'unknown Mac'}). Listening; a new hum takes about 20 s.\n{HELP}",
              flush=True)
        with single_keys() as read:
            run(live, read, args.seconds or args.minutes * 60.0, chair)
    except KeyboardInterrupt:
        pass
    finally:
        history = live.history if live else []
        line, summary = verdict(history, args.expect, live.stopped if live else "it did not start")
        log.write("report.json", encode({"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                                         "model": mac_model(), "summary": summary, "history": history}))
        print("saved", log.folder / "report.json", flush=True)
        print(line, flush=True)
        close_or_exit(stream.stop, stream.close, chair.close, log.close)


if __name__ == "__main__":
    main()
