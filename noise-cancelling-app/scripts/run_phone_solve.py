"""Run the phasor controller on the rig: solve for the anti-tone, then track it.

Start the phone server and the phone app first (see docs/runbook.md). The phone app
must be built from a version that reports `reference_phase_deg`.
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

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_phone_quiet_spot_search import SineCallback, ToneState, sd
from src.phasor_control import (
    AntiToneCommand,
    Measurement,
    PhasorConfig,
    PhasorController,
    measurement_from_telemetry,
)
from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
)


class WindowReader:
    """Return readings recorded entirely after the last command."""

    def __init__(
        self,
        read_telemetry: Callable[[], dict | None],
        *,
        margin_sec: float,
        poll_sec: float = 0.25,
        max_polls: int = 20,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.read_telemetry = read_telemetry
        self.margin_sec = margin_sec
        self.poll_sec = poll_sec
        self.max_polls = max_polls
        self.sleep = sleep
        self.mark: Measurement | None = None
        self.newest_end = 0.0

    def _read(self) -> tuple[Measurement | None, float, float, dict | None]:
        telemetry = self.read_telemetry()
        measurement = measurement_from_telemetry(telemetry)
        if measurement is None:
            return None, 0.0, 0.0, telemetry
        half = float(telemetry["window_sec"]) / 2.0
        return measurement, measurement.time_sec - half, measurement.time_sec + half, telemetry

    def mark_command(self) -> None:
        self.mark, _, self.newest_end, _ = self._read()

    def _too_early(self, measurement: Measurement, start: float) -> bool:
        return (
            self.mark is not None
            and measurement.clock_id == self.mark.clock_id
            and start < self.newest_end + self.margin_sec
        )

    def next_window(self) -> tuple[str | None, dict | None]:
        """Return (None, telemetry), or (reason, None) if there is no usable reading."""
        measurement, start, _, telemetry = self._read()
        polls = 0
        while measurement is not None and self._too_early(measurement, start) and polls < self.max_polls:
            self.sleep(self.poll_sec)
            polls += 1
            measurement, start, _, telemetry = self._read()
        if measurement is None:
            return "no_shared_clock_telemetry", None
        if self._too_early(measurement, start):
            return "stale", None
        return None, telemetry


def control_loop(
    controller: PhasorController,
    read_telemetry: Callable[[], dict | None],
    apply_command: Callable[[AntiToneCommand], None],
    *,
    steps: int,
    settle_sec: float,
    margin_sec: float = 2.0,
    poll_sec: float = 0.25,
    max_polls: int = 20,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Run the controller on readings recorded entirely after its last command.

    A reading may already be old when it arrives, so after each command the loop notes
    where the newest window ends and only accepts one that starts `margin_sec` later.
    That margin must cover the age of a reading plus the speaker's output delay.
    """

    history: list[dict] = []
    reader = WindowReader(read_telemetry, margin_sec=margin_sec, poll_sec=poll_sec, max_polls=max_polls, sleep=sleep)
    reader.mark_command()
    for step in range(steps):
        sleep(settle_sec)
        reason, telemetry = reader.next_window()
        if reason:
            history.append({"step": step, "reason": reason})
            continue
        measurement = measurement_from_telemetry(telemetry)
        source_level = controller.source_level
        tracking = controller.state == "track"
        command = controller.update(measurement)
        apply_command(command)
        reader.mark_command()
        level = abs(measurement.phasor)
        history.append(
            {
                "step": step,
                "state": controller.state,
                "reason": controller.reason,
                "tone_dbfs": 20.0 * math.log10(max(level, 1e-9)),
                # Only meaningful when the measured window already had the anti-tone.
                "reduction_db": 20.0 * math.log10(source_level / max(level, 1e-9)) if tracking else None,
                "amplitude": command.amplitude,
                "phase_deg": math.degrees(command.phase_rad) % 360.0,
                "frequency_offset_hz": command.frequency_offset_hz,
            }
        )
    return history


def resolve_output_devices(source_spec: str, anti_spec: str) -> tuple[int, int]:
    source_index, source_name = resolve_sounddevice_output_device_spec(source_spec, role="source")
    anti_index, anti_name = resolve_sounddevice_output_device_spec(anti_spec, role="anti")
    if source_index == anti_index:
        raise RuntimeError(
            "source and anti output devices resolve to the same physical output: "
            f"{source_spec!r} and {anti_spec!r} are both {source_index}:{source_name or anti_name}"
        )
    return source_index, anti_index


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--frequency-hz", type=float, default=180.0)
    parser.add_argument("--source-amplitude", type=float, default=0.04)
    parser.add_argument("--probe-amplitude", type=float, default=0.02)
    parser.add_argument("--max-anti-amplitude", type=float, default=0.06)
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--settle-sec", type=float, default=1.8)
    parser.add_argument("--margin-sec", type=float, default=2.0, help="reading age plus output delay")
    parser.add_argument("--run-root", default=str(ROOT / "runs" / "phone_solve"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    controller = PhasorController(
        PhasorConfig(probe_amplitude=args.probe_amplitude, max_amplitude=args.max_anti_amplitude)
    )
    source = ToneState(args.frequency_hz, 0.0, 0.0)
    anti = ToneState(args.frequency_hz, 0.0, 0.0)

    source_index, anti_index = resolve_output_devices(args.source_output_device, args.anti_output_device)

    def stream(device_index: int, state: ToneState, sample_rate: int) -> sd.OutputStream:
        return sd.OutputStream(
            device=device_index,
            channels=2,
            samplerate=sample_rate,
            dtype="float32",
            callback=SineCallback(state, sample_rate),
        )

    def read_telemetry() -> dict | None:
        mic_meter = fetch_phone_heartbeat(args.server_url).get("mic_meter")
        return mic_meter.get("target_tone_telemetry") if isinstance(mic_meter, dict) else None

    def apply_command(command: AntiToneCommand) -> None:
        anti.set(
            args.frequency_hz + command.frequency_offset_hz,
            command.amplitude,
            math.degrees(command.phase_rad),
        )

    post_phone_command(
        args.server_url, build_mic_meter_command(True, target_tone_frequency_hz=args.frequency_hz)
    )
    with stream(source_index, source, 44_100), stream(anti_index, anti, 48_000):
        source.set(args.frequency_hz, args.source_amplitude, 0.0)
        history = control_loop(
            controller,
            read_telemetry,
            apply_command,
            steps=args.steps,
            settle_sec=args.settle_sec,
            margin_sec=args.margin_sec,
        )

    run_dir = Path(args.run_root) / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    report = run_dir / "report.json"
    report.write_text(json.dumps({"config": vars(args), "history": history}, indent=2), encoding="utf-8")
    reductions = sorted(h["reduction_db"] for h in history if h.get("reduction_db") is not None)
    median = f"{reductions[len(reductions) // 2]:.1f} dB" if reductions else "never tracked"
    print(f"median tone reduction while tracking: {median}\nreport: {report}")


if __name__ == "__main__":
    main()
