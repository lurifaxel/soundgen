"""Quiet one steady tone at both ears. Start reading at `cancel_at_ears`.

The phone is held at each ear once while the noise plays. After that the MacBook microphone
follows the noise and the phone can be put away. See docs/adrs/0007-aim-with-the-mac-microphone.md.
Not yet tried on hardware.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from noise_cancelling.ear_rig import SETTLE_SEC, Rig
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import Phone
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.ear_aim import EarResponse, Readings, Reference, aim, measure_ear, measure_reference
from noise_cancelling.solve.ear_follow import EarFollower

TURNS = ((0, 0), (1, 0), (0, 1), (0, 0))  # which speakers play in each window of a measurement
FOLLOW_WINDOW_SEC = 0.5
SILENT = np.zeros(2, dtype=complex)


def cancel_at_ears(args, rig, report: dict, ask: Callable[[str], object] = input) -> None:
    frequency = rig.find_tone(args.listen_sec)
    report["frequency_hz"] = frequency
    print(f"the MacBook hears a tone at {frequency:.2f} Hz", flush=True)
    ask("Sit as you will sit, keep still and press Enter: the speakers play two short test tones.")
    reference = learn_speakers(args, rig)

    ears = []
    for side in ("LEFT", "RIGHT"):
        ask(f"Hold the phone at your {side} ear, microphone by the ear, and press Enter.")
        ears.append(learn_ear(args, rig, reference))

    ask("Put the phone down, sit as before and press Enter to start cancelling.")
    follower = start_following(args, rig, reference, ears)
    follow(rig, follower, args.hold_sec)
    if not args.no_check:
        report["ears"] = [check_ear(rig, follower, side, ask) for side in ("left", "right")]
        follow(rig, follower, args.hold_sec)


def learn_speakers(args, rig) -> Reference:
    """How the MacBook microphone hears each speaker."""
    times, heard, commands = [], [], []
    for turn in TURNS:
        command = args.probe_amplitude * np.array(turn, dtype=complex)
        rig.play(command)
        rig.sleep(SETTLE_SEC + args.window_sec)
        phasor, at = rig.mac_tone(args.window_sec)
        times.append(at)
        heard.append(phasor)
        commands.append(command)
    rig.play(SILENT)
    return measure_reference(Readings(np.array(times), np.array(heard), np.array(commands)))


def learn_ear(args, rig, reference: Reference) -> EarResponse:
    """How the noise and each speaker sound at the ear the phone is held at."""
    times, at_phone, at_mac, commands = [], [], [], []
    for turn in TURNS:
        command = args.probe_amplitude * np.array(turn, dtype=complex)
        rig.play(command)
        rig.sleep(SETTLE_SEC)
        phasor, at, seconds = rig.phone_tone()
        times.append(at)
        at_phone.append(phasor)
        at_mac.append(rig.mac_tone(seconds)[0])  # the same moment, on the Mac
        commands.append(command)
    rig.play(SILENT)
    readings = Readings(np.array(times), np.array(at_phone), np.array(commands))
    return measure_ear(readings, np.array(at_mac), reference)


def start_following(args, rig, reference: Reference, ears: list[EarResponse]) -> EarFollower:
    rig.sleep(SETTLE_SEC + FOLLOW_WINDOW_SEC)
    noise, _ = rig.mac_tone(FOLLOW_WINDOW_SEC)
    limit = args.max_anti_amplitude
    return EarFollower(reference, aim(ears, noise, limit), limit)


def follow(rig, follower: EarFollower, seconds: float) -> None:
    """Correct the anti-tones from what the MacBook hears."""
    _resume(rig, follower)
    for _ in range(max(1, int(seconds / (SETTLE_SEC + FOLLOW_WINDOW_SEC)))):
        rig.sleep(SETTLE_SEC + FOLLOW_WINDOW_SEC)
        heard, at = rig.mac_tone(FOLLOW_WINDOW_SEC)
        follower.update(at, heard)
        _resume(rig, follower)


def check_ear(rig, follower: EarFollower, side: str, ask: Callable[[str], object]) -> dict:
    """Compare the level at one ear with the anti-tones on and off."""
    ask(f"Hold the phone at your {side.upper()} ear again and press Enter.")
    follow(rig, follower, 3.0)
    on = abs(rig.phone_tone()[0])
    rig.play(SILENT)
    rig.sleep(SETTLE_SEC)
    off = abs(rig.phone_tone()[0])
    _resume(rig, follower)
    reduction = 20.0 * math.log10(max(off, 1e-9) / max(on, 1e-9))
    print(f"{side} ear: {reduction:.1f} dB quieter with the anti-tone on", flush=True)
    return {"side": side, "reduction_db": reduction}


def _resume(rig, follower: EarFollower) -> None:
    rig.play(follower.commands(0.0), follower.drift)  # at time 0: the held level, within the limit


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--probe-amplitude", type=float, default=0.02, help="level of the two test tones")
    parser.add_argument("--max-anti-amplitude", type=float, default=0.12)
    parser.add_argument("--window-sec", type=float, default=1.0, help="length of each MacBook test reading")
    parser.add_argument("--listen-sec", type=float, default=3.0, help="used to find the tone")
    parser.add_argument("--hold-sec", type=float, default=30.0, help="how long to cancel, before and after the check")
    parser.add_argument("--no-check", action="store_true", help="skip measuring the result at each ear")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT, help="checkout running the phone server")
    parser.add_argument("--run-root", type=Path, default=APP_ROOT / "runs" / "ears")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Set up the audio, run the steps, and always leave a report."""
    args = parse_args(argv)
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    report: dict = {"config": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}}
    try:
        stream.start()
        cancel_at_ears(args, Rig(mac, Phone(args.server_url, args.server_root)), report)
    finally:
        stream.stop()
        stream.close()
        run_dir = args.run_root / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "report.json").write_text(json.dumps(report, indent=2))
        print("report:", run_dir / "report.json")
