"""The command line of a cancelling session."""

from __future__ import annotations

import argparse
from pathlib import Path

from noise_cancelling.paths import APP_ROOT

DESCRIPTION = "Listen for steady tones at the phone, cancel them all, and check the result in raw audio."


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    _add_cancelling_options(parser)
    _add_devices_and_server(parser)
    _add_test_noise(parser)
    _add_checks(parser)
    return parser.parse_args(argv)


def _add_cancelling_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mode", choices=("probe", "reuse"), default="probe",
                        help="probe: test each tone as it is found. reuse: measure the speaker path once "
                             "at the start, then cancel new tones without probing (nothing may move)")
    parser.add_argument("--max-tones", type=int, default=5)
    parser.add_argument("--min-prominence-db", type=float, default=20.0)
    parser.add_argument("--probe-amplitude", type=float, default=0.02)
    parser.add_argument("--max-anti-amplitude", type=float, default=0.12)
    parser.add_argument("--solve-sec", type=float, default=90.0, help="time to solve and settle")
    parser.add_argument("--watch-sec", type=float, default=0.0,
                        help="after the check, keep cancelling this long and add tones that appear")
    parser.add_argument("--margin-sec", type=float, default=0.5, help="reading age plus output delay")
    parser.add_argument("--listen-sec", type=float, default=2.0, help="recording used to find the tones")


def _add_devices_and_server(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--source-output-device", default="Huset JBL Flip 6")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT, help="checkout running the phone server")
    parser.add_argument("--run-root", type=Path, default=APP_ROOT / "runs" / "quiet")


def _add_test_noise(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--source-tones", default="", help="test noise, as freq:amplitude,freq:amplitude")
    parser.add_argument("--source-wav", type=Path, help="test noise, a WAV file played on a loop")
    parser.add_argument("--source-peak", type=float, default=0.15, help="peak amplitude for --source-wav")
    parser.add_argument("--add-tones", default="",
                        help="test tones that start during --watch-sec, as freq:amplitude")
    parser.add_argument("--replace", action="store_true",
                        help="stop the first test tones when --add-tones start")


def _add_checks(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--no-check", action="store_true", help="skip the anti-noise on/off/on recordings")
    parser.add_argument("--capture-sec", type=float, default=10.0)
    parser.add_argument("--hold-sec", type=float, default=0.0, help="keep tracking after the check")
    parser.add_argument("--change-gain", type=float,
                        help="after the hold, change the test noise's level by this factor")
    parser.add_argument("--change-shift-ms", type=float, default=1.3,
                        help="and jump it in time, as a moved source would")
    parser.add_argument("--recover-sec", type=float, default=60.0)
