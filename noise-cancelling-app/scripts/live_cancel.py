#!/usr/bin/env python3
"""Cancel a hum where the phone is, starting in seconds, and keep correcting. See noise_cancelling/live.py.

    python scripts/web_phone.py          # in one terminal: the phone over Wi-Fi
    python scripts/live_cancel.py        # in another, then keep the phone by your ear

With `--phone-mic iPhone` the iPhone is used as a microphone of the Mac, and `web_phone.py` is not needed.

To play a recording as the noise on a second speaker, add `--source-wav hum.wav`.

With `--ears` the quiet spot can be moved from the phone to your ears and back, the camera moving the aim
with your head: see noise_cancelling/live_ears.py.

A page opens with the level at the phone. Each run leaves `runs/live/<time>/report.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import live_ears_run  # noqa: E402
from noise_cancelling.live import Live, live  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.mac_mic import open_phone  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import open_output, resolve_output_device  # noqa: E402
from noise_cancelling.play.keys import TOGGLE, single_keys  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.play.test_noise import TestNoise  # noqa: E402
from noise_cancelling.see.debug_view import DebugView, sound_levels  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

SAMPLE_RATE = 48_000
PHONE_VOLUME = 40


def _beside_unattended(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """`--beside --yes` runs for `--seconds`, a minute if none is given, an hour at most."""
    if args.beside and args.yes:
        args.unattended = min(args.seconds, 3600.0) if args.seconds != parser.get_default("seconds") else 60.0
    elif args.beside and args.unattended:
        parser.error("--beside runs unattended with --yes")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-tones", type=int, default=5, choices=range(1, 6),
                        help="the loudest tone, and others as far as they get quieter")
    parser.add_argument("--volume", type=int, choices=range(0, 76), metavar="0-75",
                        help="the Mac's volume: 70 with --ears, else 40")
    parser.add_argument("--seconds", type=float, default=600.0)
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT)
    parser.add_argument("--source-wav", type=Path, help="play this noise on a second speaker")
    parser.add_argument("--source-output-device", default="Huset JBL Flip 6")
    parser.add_argument("--source-peak", type=float, default=0.07)
    parser.add_argument("--ears", action="store_true", help="quiet at your ears from the start (p: at the phone)")
    parser.add_argument("--positions", type=int, default=5, choices=range(1, 6),
                        help="with --ears: head positions to measure; 1 is quickest and does not follow the head")
    parser.add_argument("--sweep", action="store_true",
                        help="with --ears: measure by moving the phone about each ear, for a wider area (also: w)")
    parser.add_argument("--spots", type=int, nargs="?", const=5, default=0, choices=(0, 5, 9),
                        help="with --ears: also measure 5 (or 9) places around each ear, so high tones follow you")
    parser.add_argument("--pause", type=float, default=2.4, metavar="SEC",
                        help="with --ears: how long the phone first records at each ear")
    parser.add_argument("--holds", action="store_true",
                        help="with --ears: measure by long holds, at --positions head positions")
    parser.add_argument("--continuous", action=argparse.BooleanOptionalAction, default=False,
                        help="with --ears: follow a drifting hum every 0.1 s (off until it helps on the Mac)")
    parser.add_argument("--phone-by-noise", action="store_true",
                        help="with --ears: after measuring, lay the phone by the noise and follow it from there")
    parser.add_argument("--beside", action="store_true",
                        help="with --ears: measure once, with the phone lying beside your head")
    parser.add_argument("--yes", action="store_true",
                        help="with --beside: ask nothing, run --seconds (60), and print a RESULT line")
    parser.add_argument("--adaptive", action="store_true",
                        help="with --ears: also adjust level and speaker paths while following, as the guided run does")
    parser.add_argument("--no-camera", action="store_true", help="with --ears: do not follow the head")
    parser.add_argument("--extra-speaker", default="", metavar="NAME",
                        help="with --ears: also play on this output, such as a Bluetooth speaker beside your head")
    parser.add_argument("--unattended", type=float, default=0.0, metavar="SEC",
                        help="with --ears: nobody is there; measure at the phone's spot after 10 s and after SEC")
    parser.add_argument("--one-check", action="store_true", help="with --unattended: one check, then stop")
    parser.add_argument("--lid-deg", type=float, default=110.0, help="how far the lid is open; 90 is upright")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--phone-mic", default="", metavar="NAME",
                        help="use this microphone of the Mac as the phone, such as iPhone: no page or server")
    args = parser.parse_args(argv)
    if args.phone_by_noise and args.unattended:
        parser.error("--phone-by-noise needs someone to move the phone, so it cannot run --unattended")
    _beside_unattended(parser, args)
    args.source_tones, args.add_tones, args.replace = "", "", False  # what TestNoise also reads
    if args.volume is None:  # at 40 the speakers were often at their limit at the ears
        args.volume = live_ears_run.EARS_VOLUME if args.ears else PHONE_VOLUME

    if not route_macos_output(args.speakers)["ok"]:  # the volume limit is on the Mac's current output
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)
    if args.ears:
        live_ears_run.run(args)
        return
    anti = ToneSet(SAMPLE_RATE, args.max_tones)
    anti_device = resolve_output_device(args.speakers, role="anti")[0]
    stream = open_output(anti_device, SAMPLE_RATE, anti)
    noise = TestNoise(args, anti_device) if args.source_wav else None
    phone = open_phone(args.phone_mic, args.server_url, args.server_root)
    session = Live(phone, anti, max_tones=args.max_tones)
    view = DebugView(sound=lambda: {**sound_levels(phone=phone), **session.levels})
    started = datetime.now(UTC)
    try:
        stream.start()
        if noise:
            noise.stream.start()
        print("Listening. Keep the phone by your ear.", flush=True)
        with single_keys() as read:
            live(session, args.seconds, lambda: "" if (line := read()) == TOGGLE else line)
    except KeyboardInterrupt:
        pass
    finally:
        session.silence()
        folder = APP_ROOT / "runs" / "live" / started.strftime("%Y%m%d-%H%M%S")
        folder.mkdir(parents=True, exist_ok=True)
        report = {"volume": args.volume, "frequencies_hz": session.frequencies,
                  "source_wav": str(args.source_wav or ""), "history": session.history}
        (folder / "report.json").write_text(json.dumps(report))  # before closing, which can hang
        print("saved", folder / "report.json", flush=True)
        sounds = [stream, *([noise.stream] if noise else [])]
        close_or_exit(*[close for sound in sounds for close in (sound.stop, sound.close)], view.close)

if __name__ == "__main__":
    main()
