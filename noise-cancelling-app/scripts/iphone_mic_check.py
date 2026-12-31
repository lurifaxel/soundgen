#!/usr/bin/env python3
"""Can the iPhone, as the Mac's microphone, replace the phone page? See noise_cancelling/phone/mic_check.py.

    python scripts/iphone_mic_check.py               # about 4 minutes, one press of Enter near the end
    python scripts/iphone_mic_check.py --rehearse    # made-up iPhone and room, no sound

It plays quiet hums on the MacBook speakers with the Mac at volume 40. With `--noise-elsewhere` a 120 Hz hum
from another computer is cancelled instead of its own. Results are in `runs/iphone_mic/<time>/`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone import mic_check  # noqa: E402
from noise_cancelling.phone.mac_mic import MacMicPhone, device_input  # noqa: E402
from noise_cancelling.phone.mic_check_made_up import FAULTS, MadeUp  # noqa: E402

VOLUME = 40


def summary(report: dict) -> str:
    lines = [f"{'PASS' if entry['passed'] else 'FAIL'}  {name}: "
             + ", ".join(f"{key} {value}" for key, value in entry.items() if key != "passed")
             for name, entry in report.items() if isinstance(entry, dict)]
    untested = "" if "at_ear" in report else " (at the ear: not tested)"
    lines.append(f"{'PASS' if report['passed'] else 'FAIL'}  overall{untested}")
    return "\n".join(lines) + "\n"


def _real(args: argparse.Namespace):
    """The bench on the Mac, and what closes it."""
    from noise_cancelling.play.devices import open_output, resolve_output_device
    from noise_cancelling.play.players import ToneSet
    from noise_cancelling.testbed.mac_audio import (
        ensure_macos_output_volume,
        lower_output_volume,
        route_macos_output,
    )

    if not route_macos_output(args.speakers)["ok"]:  # the volume limit is on the Mac's current output
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(VOLUME)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(VOLUME)
    mics = [MacMicPhone(device_input(name)) for name in (args.phone_mic, args.microphone)]
    noise, anti = ToneSet(48_000, 4), ToneSet(48_000, 1)
    device = resolve_output_device(args.speakers, role="anti")[0]
    streams = [open_output(device, 48_000, player) for player in (noise, anti)]
    for stream in streams:
        stream.start()

    def wait(prompt: str) -> None:
        print("\a" + prompt, flush=True)
        input()

    def close() -> None:
        for stream in [*streams, *mics]:
            stream.close()

    bench = mic_check.Bench(*mics, noise, anti, lambda words: print(words, flush=True), wait, time.monotonic,
                            time.sleep, elsewhere=args.noise_elsewhere)
    return bench, close


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--phone-mic", default="iPhone", help="part of the iPhone microphone's name")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--noise-elsewhere", action="store_true")
    parser.add_argument("--no-ear", action="store_true", help="nobody there: skip holding the iPhone")
    parser.add_argument("--rehearse", action="store_true")
    parser.add_argument("--fault", default="", choices=("", *FAULTS), help="rehearse something going wrong")
    parser.add_argument("--runs", type=Path, default=APP_ROOT / "runs" / "iphone_mic")
    args = parser.parse_args(argv)
    bench, close = (MadeUp(args.fault).bench, lambda: None) if args.rehearse else _real(args)
    folder = args.runs / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        report = mic_check.run(bench, at_ear=not args.no_ear)
    finally:
        for player in (bench.noise, bench.anti):
            for i in range(player.count):
                player.set(i, 100.0, 0.0)
        close()
    for name, (audio, rate) in bench.sounds.items():
        wavfile.write(folder / f"{name}.wav", rate, audio.astype(np.float32))
    (folder / "report.json").write_text(json.dumps({"rehearsed": args.rehearse, **report}, indent=2))
    (folder / "summary.txt").write_text(summary(report))
    print(summary(report) + f"saved in {folder}", flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
