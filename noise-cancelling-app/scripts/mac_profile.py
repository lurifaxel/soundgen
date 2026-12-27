#!/usr/bin/env python3
"""Measure what this Mac can measure of itself for a profile: under a minute of soft test sounds. Start at `main`.

    python scripts/mac_profile.py                       # says the setup, waits for Enter, then plays
    python scripts/mac_profile.py compare a.json b.json # two Macs side by side

The built-in speakers and microphone only, at Mac volume 40, which is put back afterwards. The result is saved in
runs/mac_profile/<model>-<time>.json. What is measured: `noise_cancelling/solve/mac_measure.py`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.solve import mac_measure
from noise_cancelling.solve.start_guess import mac_model

VOLUME = 40
SETUP = ("Set up: the Mac on the desk it is used on, lid fully open, nothing in front of the speakers, the room "
         "quiet, headphones and other speakers unplugged. Soft test tones will play for under a minute.")


def record(mic: str, speakers: str):
    """`mac_measure.signal()` played on the built-in speakers, and what the microphone heard meanwhile."""
    import sounddevice as sd

    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device

    out, _ = mac_measure.signal()
    devices = (resolve_input_device(mic), resolve_output_device(speakers, role="test")[0])
    heard = sd.playrec(out, samplerate=mac_measure.RATE, channels=1, device=devices, blocking=True)
    names = [sd.query_devices(device)["name"] for device in devices]
    return heard[:, 0].astype(float), names


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("compare", nargs="*", help="compare A.json B.json")
    parser.add_argument("--speakers", default="MacBook")
    parser.add_argument("--mic", default="MacBook")
    parser.add_argument("--yes", action="store_true", help="the person at the Mac has confirmed the setup")
    args = parser.parse_args(argv)
    if args.compare:
        if len(args.compare) != 3 or args.compare[0] != "compare":
            parser.error("give: compare A.json B.json")
        a, b = (json.loads(Path(path).read_text(encoding="utf-8")) for path in args.compare[1:])
        print(f"{a['model']} -> {b['model']}")
        print("\n".join(mac_measure.compare(a, b)))
        return
    print(SETUP, flush=True)
    if not args.yes:
        input("Press Enter to play.")

    from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, get_macos_output_volume

    before = get_macos_output_volume().get("volume")
    if not ensure_macos_output_volume(VOLUME)["ok"]:
        raise SystemExit("could not set the Mac's volume")
    try:
        heard, names = record(args.mic, args.speakers)
    finally:
        if before is not None:
            ensure_macos_output_volume(before)
    model = mac_model()
    result = {"model": model, "volume": VOLUME, "microphone": names[0], "speakers": names[1],
              **mac_measure.analyse(heard)}
    saved = APP_ROOT / "runs" / "mac_profile" / f"{model or 'unknown'}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for name in mac_measure.SPEAKERS:
        one = result[name]
        print(f"{name}: delay {one['delay_ms']:.1f} ms, level {[round(v) for v in one['level_db']]} dB, "
              f"sweeps apart at most {max(one['sweeps_apart']):.0%}, distortion at most {max(one['distortion']):.0%}")
    print(f"saved in {saved}")


if __name__ == "__main__":
    main()
