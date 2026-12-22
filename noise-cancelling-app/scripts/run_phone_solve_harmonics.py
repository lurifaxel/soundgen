"""Cancel a hum with overtones on the rig: one solver per tone.

Plays the hum itself, solves and tracks every tone, then optionally holds the result
and compares raw phone audio with the anti-tone on, off and on again.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_phone_quiet_spot_search import SineCallback, ToneState, sd
from run_phone_solve import WindowReader, resolve_output_devices
from src.phasor_control import AntiToneCommand, HarmonicController, PhasorConfig, tone_measurements
from src.phone_noise_lab import build_mic_meter_command, fetch_phone_heartbeat, post_phone_command
from verify_phone_solve import levels, record


class MixedCallback:
    """Play several continuous tones through one output stream."""

    def __init__(self, states: list[ToneState], sample_rate: int) -> None:
        self.voices = [SineCallback(state, sample_rate) for state in states]

    def __call__(self, outdata: np.ndarray, frames: int, time_info, status) -> None:
        outdata.fill(0.0)
        voice = np.zeros_like(outdata)
        for callback in self.voices:
            callback(voice, frames, time_info, status)
            outdata += voice


def harmonic_loop(
    controller: HarmonicController,
    read_telemetry: Callable[[], dict | None],
    apply_commands: Callable[[list[AntiToneCommand]], None],
    *,
    steps: int,
    settle_sec: float,
    margin_sec: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    reader = WindowReader(read_telemetry, margin_sec=margin_sec, sleep=sleep)
    reader.mark_command()
    history: list[dict] = []
    for step in range(steps):
        sleep(settle_sec)
        reason, telemetry = reader.next_window()
        readings = None if reason else tone_measurements(telemetry, len(controller.tones))
        if readings is None:
            history.append({"step": step, "reason": reason or "phone_did_not_report_every_tone"})
            continue
        apply_commands(controller.update(readings))
        reader.mark_command()
        history.append(
            {
                "step": step,
                "states": [tone.state for tone in controller.tones],
                "tone_dbfs": [20.0 * math.log10(max(abs(m.phasor), 1e-9)) for m in readings],
            }
        )
    return history


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--frequencies-hz", default="180,360,540", help="comma separated, first is the main tone")
    parser.add_argument("--source-amplitude", type=float, default=0.04, help="of the main tone; tone k gets 1/k")
    parser.add_argument("--max-anti-amplitude", type=float, default=0.12, help="shared between the tones")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--settle-sec", type=float, default=1.8)
    parser.add_argument("--margin-sec", type=float, default=2.0)
    parser.add_argument("--verify", action="store_true", help="record raw audio with the anti-tone on, off and on")
    parser.add_argument("--server-root", type=Path, default=ROOT)
    parser.add_argument("--run-root", default=str(ROOT / "runs" / "phone_solve_harmonics"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    frequencies = [float(value) for value in args.frequencies_hz.split(",")]
    source_index, anti_index = resolve_output_devices(args.source_output_device, args.anti_output_device)
    sources = [ToneState(f, 0.0, 0.0) for f in frequencies]
    antis = [ToneState(f, 0.0, 0.0) for f in frequencies]
    controller = HarmonicController(
        len(frequencies),
        PhasorConfig(max_amplitude=args.max_anti_amplitude, min_source_level=10 ** (-70 / 20)),
    )
    meter = build_mic_meter_command(
        True, target_tone_frequency_hz=frequencies[0], extra_tone_frequencies_hz=frequencies[1:]
    )

    def stream(device: int, states: list[ToneState], rate: int) -> sd.OutputStream:
        return sd.OutputStream(
            device=device, channels=2, samplerate=rate, dtype="float32", callback=MixedCallback(states, rate)
        )

    def read_telemetry() -> dict | None:
        return (fetch_phone_heartbeat(args.server_url).get("mic_meter") or {}).get("target_tone_telemetry")

    def apply_commands(commands: list[AntiToneCommand]) -> None:
        for frequency, anti, command in zip(frequencies, antis, commands, strict=True):
            anti.set(frequency + command.frequency_offset_hz, command.amplitude, math.degrees(command.phase_rad))

    post_phone_command(args.server_url, meter)
    verification: dict[str, dict] = {}
    with stream(source_index, sources, 44_100), stream(anti_index, antis, 48_000):
        for k, (frequency, source) in enumerate(zip(frequencies, sources, strict=True), start=1):
            source.set(frequency, args.source_amplitude / k, 0.0)
        history = harmonic_loop(
            controller,
            read_telemetry,
            apply_commands,
            steps=args.steps,
            settle_sec=args.settle_sec,
            margin_sec=args.margin_sec,
        )
        if args.verify:
            held = [anti.snapshot() for anti in antis]
            for label, gain in (("on_1", 1.0), ("off", 0.0), ("on_2", 1.0)):
                for anti, tone in zip(antis, held, strict=True):
                    anti.set(tone.frequency_hz, tone.amplitude * gain, tone.phase_deg)
                time.sleep(3)
                # record() asks the phone for raw audio; the tone telemetry is not needed here.
                path = record(args.server_url, args.server_root, label, 12.0)
                verification[label] = {f"{f:.0f}": levels(path, f) for f in frequencies}

    run_dir = Path(args.run_root) / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    report = run_dir / "report.json"
    report.write_text(
        json.dumps(
            {"config": {k: str(v) for k, v in vars(args).items()}, "history": history, "verification": verification},
            indent=2,
        ),
        encoding="utf-8",
    )
    for frequency, tone in zip(frequencies, controller.tones, strict=True):
        line = f"{frequency:.0f} Hz: {tone.state} ({tone.reason})"
        if verification:
            key = f"{frequency:.0f}"
            off = verification["off"][key]["tone_median_dbfs"]
            on = [off - verification[label][key]["tone_median_dbfs"] for label in ("on_1", "on_2")]
            line += f", raw audio reduction {on[0]:.1f} and {on[1]:.1f} dB"
        print(line)
    print(f"report: {report}")


if __name__ == "__main__":
    main()
