#!/usr/bin/env python3
"""How short can one ear be measured? Play short turns of the test tone and record the phone's raw sound.

    python scripts/web_phone.py                    # in one terminal
    python scripts/raw_hold.py --volume 55         # in another, the noise on and the phone lying still by an ear

The speakers take turns, silent, silent, left, right, a third of a second each, while the phone records. The whole
recording is solved, then every slice of one, two and three rounds of turns (about 1.5, 3 and 4 s), and each is
scored against the whole: how much quieter it predicts the ear would get. Leaves `runs/raw-hold/<time>/`.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.ear_rig import Rig  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.phone.client import STEADY_MIC, Phone  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.solve.raw_hold import DELAY_STEP_SEC, demodulate, predicted_db, solve_hold  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)

TURN_SEC, AMPLITUDE, CAP = 0.33, 0.06, 0.06  # the test tone and ceiling of ear mode
TURNS = ((0, 0), (0, 0), (1, 0), (0, 1))  # silent twice, so that a delay a turn out cannot fit as well
ROUND_SEC = TURN_SEC * len(TURNS)
RECORD_SEC = 6.0
DELAYS = np.arange(-4.0, 1.0, DELAY_STEP_SEC)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=40, choices=range(0, 76), metavar="0-75")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=APP_ROOT)
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)
    ensure_macos_output_volume(args.volume)
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    stream = mac.open(resolve_input_device(args.microphone), resolve_output_device(args.speakers, role="anti")[0])
    phone = Phone(args.server_url, args.server_root, STEADY_MIC)
    try:
        stream.start()
        phone.prepare()
        rig = Rig(mac, phone)
        frequency = rig.find_tones(3.0, 1)[0]
        audio, rate, switches, commands = record(rig, phone)
    finally:
        mac.player.set(0, 100.0, 0.0)
        close_or_exit(stream.stop, stream.close)
    report = solve(audio, rate, frequency, switches, commands)
    folder = APP_ROOT / "runs" / "raw-hold" / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / "raw.npz", audio=audio, rate=rate, frequency=frequency, switches=switches,
                        commands=commands)
    (folder / "report.json").write_text(json.dumps({"volume": args.volume, "frequency_hz": frequency, **report}))
    print("saved", folder, flush=True)


def record(rig, phone) -> tuple[np.ndarray, int, np.ndarray, np.ndarray]:
    """The phone's recording, and when the Mac switched to what, on a clock starting at the request."""
    got: list = []
    began = time.monotonic()
    recording = threading.Thread(target=lambda: got.append(phone.record("hold", RECORD_SEC)), daemon=True)
    recording.start()
    switches, commands, turn = [], [], 0
    while recording.is_alive():
        command = AMPLITUDE * np.array(TURNS[turn % len(TURNS)], dtype=complex)
        rig.play(command[None, :])
        switches.append(time.monotonic() - began)
        commands.append(command)
        turn += 1
        time.sleep(max(0.0, began + turn * TURN_SEC - time.monotonic()))
    if not got:
        raise SystemExit("the phone sent no recording: open its page, tap Start and try again")
    audio, rate = got[0]
    return np.asarray(audio), rate, np.array(switches), np.array(commands)


def solve(audio: np.ndarray, rate: int, frequency: float, switches: np.ndarray, commands: np.ndarray) -> dict:
    times, heard = demodulate(audio, rate, frequency)
    whole = solve_hold(times, heard, switches, commands, DELAYS)
    if whole is None:
        raise SystemExit("the recording could not be solved")
    print(f"the whole {times[-1]:.1f} s: {whole.misfit:.0%} unexplained, delay {whole.delay_sec:.2f} s", flush=True)
    slices = {}
    for rounds in (1, 2, 3):
        length, db = rounds * ROUND_SEC + 0.15, []
        for start in np.arange(0.0, times[-1] - length, 0.11):
            take = (times >= start) & (times < start + length)
            part = solve_hold(times[take], heard[take], switches, commands, DELAYS)
            if part is not None:
                db.append(predicted_db(part, whole, CAP))
        if db:
            slices[rounds] = {"seconds": length, "median_db": float(np.median(db)),
                              "worst_tenth_db": float(np.percentile(db, 10)), "slices": len(db)}
            print(f"{length:.1f} s of it: {slices[rounds]['median_db']:.0f} dB quieter predicted, worst tenth "
                  f"{slices[rounds]['worst_tenth_db']:.0f} dB", flush=True)
    return {"misfit": whole.misfit, "delay_sec": whole.delay_sec, "slices": slices}


if __name__ == "__main__":
    main()
