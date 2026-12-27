#!/usr/bin/env python3
"""Quiet low hums around the Mac by itself, with nothing measured at your ears. See noise_cancelling/always_on.

    python scripts/always_on.py

y: it got quieter (that hum at full strength)   n: worse (leave that hum)   o: off / on   q: stop
Each run leaves `runs/always-on/<time>/report.json`, second by second.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.always_on.decide import Context  # noqa: E402
from noise_cancelling.always_on.live import SLOTS, Live  # noqa: E402
from noise_cancelling.ear_rig import Rig  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog, encode  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.play.keys import TOGGLE, single_keys  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.solve.start_guess import mac_model, profile  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

HELP = "y: that got quieter   n: worse, leave that hum   o: off / on   q: stop"


def run(live: Live, read, seconds: float) -> None:
    off = False
    while not live.stopped and live.at < seconds * SAMPLE_RATE:
        key = read()
        if key == "q":
            return
        if key in ("o", TOGGLE):
            off = not off
            print("switched OFF" if off else "on again", flush=True)
        elif key == "y":
            print("full strength", flush=True)
        elif key == "n":
            print("leaving that hum", flush=True)
        elif key is not None:
            print(HELP, flush=True)
        live.step(Context(off=off, quieter=key == "y", worse=key == "n"))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=70, choices=range(76), metavar="0-75", help="the Mac's volume")
    parser.add_argument("--minutes", type=float, default=60.0)
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)

    log = SessionLog.new(APP_ROOT / "runs" / "always-on")
    mac = MacAudio(ToneSet(SAMPLE_RATE, SLOTS))
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    live = None
    try:
        stream.start()
        live = Live(Rig(mac, None), ear_session.parse_args([]), mac_model(), say=lambda words: print(words, flush=True))
        live.delay_sec = float(np.sum(getattr(stream, "latency", 0.0)))
        print(f"profile: {profile()} ({mac_model() or 'unknown Mac'}). Listening; a new hum takes about 20 s.\n{HELP}",
              flush=True)
        with single_keys() as read:
            run(live, read, args.minutes * 60.0)
    except KeyboardInterrupt:
        pass
    finally:
        log.write("report.json", encode({"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                                         "model": mac_model(), "history": live.history if live else []}))
        print("saved", log.folder / "report.json", flush=True)
        close_or_exit(stream.stop, stream.close, log.close)


if __name__ == "__main__":
    main()
