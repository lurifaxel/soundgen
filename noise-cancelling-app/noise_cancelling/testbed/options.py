"""The command line of the testbed setup. Everything is on by default."""

from __future__ import annotations

import argparse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare the Mac and phone testbed.")
    parser.add_argument("--wifi-phone", action="store_true", help="check the already-running browser microphone")
    _add_server_options(parser)
    _add_mac_options(parser)
    _add_phone_options(parser)
    args = parser.parse_args()
    if args.mac_output_volume is None:
        args.mac_output_volume = 40 if args.wifi_phone else 100
    return args


def _add_server_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-host", default="0.0.0.0")
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--run-dir", default="runs/phone_testbed_setup")
    parser.add_argument("--start-phone-server", action="store_true", default=True)
    parser.add_argument("--no-start-phone-server", dest="start_phone_server", action="store_false")
    parser.add_argument("--restart-phone-server", action="store_true", default=False)
    parser.add_argument("--wait-sec", type=float, default=30.0)


def _add_mac_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, choices=range(101), metavar="0-100")
    parser.add_argument("--route-mac-output", action="store_true", default=True)
    parser.add_argument("--no-route-mac-output", dest="route_mac_output", action="store_false")


def _add_phone_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--adb-reverse-port", type=int, default=8765)
    parser.add_argument("--metro-port", type=int, default=8081)
    parser.add_argument("--start-phone-metro", action="store_true", default=True)
    parser.add_argument("--no-start-phone-metro", dest="start_phone_metro", action="store_false")
    parser.add_argument("--clear-phone-metro-cache", action="store_true", default=False)
    parser.add_argument("--launch-phone-app", action="store_true", default=True)
    parser.add_argument("--no-launch-phone-app", dest="launch_phone_app", action="store_false")
    parser.add_argument("--enable-mic-meter", action="store_true", default=True)
    parser.add_argument("--no-enable-mic-meter", dest="enable_mic_meter", action="store_false")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
