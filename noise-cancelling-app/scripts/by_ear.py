#!/usr/bin/env python3
"""Cancel a hum at your ears with no phone: you say what sounds quieter. See noise_cancelling/by_ear.py.

    python scripts/by_ear.py

Each run leaves `runs/by-ear/<time>/report.json`, with every answer.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.by_ear import ByEar  # noqa: E402
from noise_cancelling.ear_rig import Rig  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.play.keys import single_keys  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tones", type=int, default=1, choices=range(1, 6),
                        help="the loudest tone, and others to tune after it (s: next)")
    parser.add_argument("--volume", type=int, default=70, choices=range(76), metavar="0-75", help="the Mac's volume")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)

    log = SessionLog.new(APP_ROOT / "runs" / "by-ear")
    mac = MacAudio(ToneSet(SAMPLE_RATE, args.tones))
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    session = None
    try:
        stream.start()
        with single_keys() as read:
            session = ByEar(Rig(mac, None), ear_session.parse_args([]), tones=args.tones, read=read,
                            store=APP_ROOT / "runs" / "by_ear_saved.json")
            session.run()
    except KeyboardInterrupt:
        pass
    finally:
        log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                                  "history": session.history if session else []})  # before closing, which can hang
        print("saved", log.folder / "report.json", flush=True)
        close_or_exit(stream.stop, stream.close, log.close)


if __name__ == "__main__":
    main()
