"""Listen for steady tones at the phone, cancel them all, and check the result in raw audio.

The controller is not told what the noise is: it records a few seconds, picks out the
tones and cancels those. For testing, a noise can be played on a second speaker with
--source-tones or --source-wav. Without either, whatever is in the room is the noise.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_phone_quiet_spot_search import sd
from src.multi_tone import LoopSource, ToneSet, bank_measurements, find_tones
from src.phasor_control import PhasorConfig, PhasorController
from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
)


def control_tones(
    controllers: list[PhasorController],
    read_telemetry: Callable[[], dict | None],
    apply_command: Callable[[int, object], None],
    *,
    duration_sec: float,
    settle_sec: float = 1.8,
    margin_sec: float = 2.0,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Like run_phone_solve.control_loop, for several tones measured from one window."""
    count = len(controllers)

    def read():
        return bank_measurements(read_telemetry(), count)

    history: list[dict] = []
    began = clock()
    mark = read()
    while clock() - began < duration_sec:
        sleep(settle_sec)
        current = read()
        for _ in range(20):
            if current is None or mark is None or current[0][0].clock_id != mark[0][0].clock_id:
                break
            if current[1] >= mark[2] + margin_sec:
                break
            sleep(0.25)
            current = read()
        if current is None:
            history.append({"t": clock() - began, "reason": "no_telemetry"})
            continue
        if mark is not None and current[0][0].clock_id == mark[0][0].clock_id and current[1] < mark[2] + margin_sec:
            history.append({"t": clock() - began, "reason": "stale"})
            continue
        tones = []
        for index, (controller, measurement) in enumerate(zip(controllers, current[0])):
            tracking, source_level = controller.state == "track", controller.source_level
            command = controller.update(measurement)
            apply_command(index, command)
            level = max(abs(measurement.phasor), 1e-9)
            tones.append(
                {
                    "reason": controller.reason,
                    "tone_dbfs": 20.0 * math.log10(level),
                    "reduction_db": 20.0 * math.log10(source_level / level) if tracking else None,
                    "amplitude": command.amplitude,
                    "frequency_offset_hz": command.frequency_offset_hz,
                }
            )
        history.append({"t": clock() - began, "tones": tones})
        mark = read() or current
    return history


class Phone:
    """The phone's microphone, reached through the phone server."""

    def __init__(self, server_url: str, server_root: Path) -> None:
        self.server_url = server_url
        self.server_root = server_root
        self.frequencies: list[float] = []

    def listen_for(self, frequencies: list[float]) -> None:
        self.frequencies = frequencies
        post_phone_command(self.server_url, build_mic_meter_command(True, target_tone_frequencies_hz=frequencies))

    def mic_meter(self) -> dict:
        return fetch_phone_heartbeat(self.server_url).get("mic_meter") or {}

    def tone_bank(self) -> dict | None:
        return self.mic_meter().get("tone_bank_telemetry")

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        capture_id = f"quiet{int(time.time() * 1000)}"
        post_phone_command(self.server_url, build_mic_meter_command(
            True,
            target_tone_frequencies_hz=self.frequencies,
            raw_capture={"enabled": True, "capture_id": capture_id, "label": label,
                         "sample_rate": 48000, "target_duration_sec": seconds},
        ))
        deadline = time.time() + seconds + 30
        while time.time() < deadline:
            status = self.mic_meter().get("raw_audio_capture") or {}
            if status.get("capture_id") == capture_id and status.get("uploaded"):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError(f"raw capture {label} was not uploaded")
        with urllib.request.urlopen(f"{self.server_url}/api/state", timeout=5) as response:
            run_dir = self.server_root / json.load(response)["run_dir_path"]
        rate, audio = wavfile.read(run_dir / "phone_raw_audio" / f"{capture_id}_{label}.wav")
        audio = audio.astype(float)
        if np.abs(audio).max() > 2:
            audio /= 32768
        return audio, rate


def analyse(audio: np.ndarray, rate: int, frequencies: list[float]) -> dict:
    """Level of each tone, and of everything from 50 to 2000 Hz, as medians over 1 s windows."""
    window = np.hanning(rate)
    n = np.arange(rate)
    starts = range(0, audio.size - rate + 1, rate // 2)
    tones = []
    for f in frequencies:
        carrier = np.exp(-2j * math.pi * f * n / rate) * window
        tones.append(float(np.median(
            [20 * math.log10(abs(2 * np.dot(audio[i:i + rate], carrier)) / window.sum() + 1e-12) for i in starts])))
    band = []
    for i in starts:
        power = np.abs(np.fft.rfft(audio[i:i + rate] * window)) ** 2
        band.append(10 * math.log10(2 * power[50:2001].sum() / (window**2).sum() / rate + 1e-20))
    return {"tone_dbfs": tones, "band_dbfs": float(np.median(band))}


def change_source(player, gain: float, shift_sec: float) -> None:
    """Make the test noise louder or quieter and jump it in time."""
    if isinstance(player, LoopSource):
        player.gain *= gain
        player.position += int(shift_sec * player.sample_rate)
        return
    for i, (frequency_hz, amplitude, phase_rad) in enumerate(list(player.tones)):
        player.set(i, frequency_hz, amplitude * gain, phase_rad + 2.0 * math.pi * frequency_hz * shift_sec)


def new_tones(found: list[dict], frequencies: list[float], limit: int, min_spacing_hz: float = 8.0) -> list[float]:
    """Frequencies in `found` that no controller covers yet, as many as there is room for."""
    fresh = [t["frequency_hz"] for t in found
             if all(abs(t["frequency_hz"] - f) >= min_spacing_hz for f in frequencies)]
    return fresh[: max(0, limit - len(frequencies))]


def parse_tones(text: str) -> list[tuple[float, float]]:
    return [(float(f), float(a)) for f, a in (part.split(":") for part in text.split(",") if part)]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--source-output-device", default="Huset JBL Flip 6")
    parser.add_argument("--source-tones", default="", help="test noise, as freq:amplitude,freq:amplitude")
    parser.add_argument("--source-wav", type=Path, help="test noise, a WAV file played on a loop")
    parser.add_argument("--source-peak", type=float, default=0.15, help="peak amplitude for --source-wav")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=ROOT, help="checkout running the phone server")
    parser.add_argument("--max-tones", type=int, default=5)
    parser.add_argument("--min-prominence-db", type=float, default=20.0)
    parser.add_argument("--probe-amplitude", type=float, default=0.02)
    parser.add_argument("--max-anti-amplitude", type=float, default=0.12)
    parser.add_argument("--solve-sec", type=float, default=90.0, help="time to solve and settle")
    parser.add_argument("--hold-sec", type=float, default=0.0, help="keep tracking after the check")
    parser.add_argument("--change-gain", type=float, help="after the hold, change the test noise's level by this factor")
    parser.add_argument("--change-shift-ms", type=float, default=1.3, help="and jump it in time, as a moved source would")
    parser.add_argument("--recover-sec", type=float, default=60.0)
    parser.add_argument("--watch-sec", type=float, default=0.0,
                        help="after the check, keep cancelling this long and add tones that appear")
    parser.add_argument("--watch-every-sec", type=float, default=30.0)
    parser.add_argument("--add-tones", default="", help="test tones that start during --watch-sec, as freq:amplitude")
    parser.add_argument("--settle-sec", type=float, default=0.6, help="wait between a command and the next reading")
    parser.add_argument("--margin-sec", type=float, default=1.0, help="reading age plus output delay")
    parser.add_argument("--capture-sec", type=float, default=10.0)
    parser.add_argument("--run-root", type=Path, default=ROOT / "runs" / "quiet")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    phone = Phone(args.server_url, args.server_root)
    anti_index, _ = resolve_sounddevice_output_device_spec(args.anti_output_device, role="anti")

    source_stream = None
    if args.source_tones or args.source_wav:
        index, _ = resolve_sounddevice_output_device_spec(args.source_output_device, role="source")
        if index == anti_index:
            raise RuntimeError("source and anti output are the same device")
        if args.source_wav:
            rate, noise = wavfile.read(args.source_wav)
            noise = noise.astype(float) if noise.ndim == 1 else noise.astype(float).mean(axis=1)
            noise *= args.source_peak / np.abs(noise).max()
            player = LoopSource(noise, rate)
        else:
            rate = 44_100
            tones = parse_tones(args.source_tones)
            player = ToneSet(rate, len(tones) + len(parse_tones(args.add_tones)))
            for i, (f, a) in enumerate(tones):
                player.set(i, f, a, i * 2.0)  # spread phases so the peaks do not add up
        source_stream = sd.OutputStream(device=index, channels=2, samplerate=rate, dtype="float32", callback=player)

    report: dict = {"config": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}}
    try:
        if source_stream:
            source_stream.start()
        phone.listen_for([])
        time.sleep(3)
        audio, rate = phone.record("listen", 8.0)
        found = find_tones(audio, rate, max_tones=args.max_tones, min_prominence_db=args.min_prominence_db)
        report["found"] = found
        for tone in found:
            print("found {frequency_hz:8.2f} Hz  {magnitude_dbfs:6.1f} dBFS  {prominence_db:4.0f} dB above surroundings".format(**tone))
        if not found:
            raise SystemExit("no steady tone to cancel")
        frequencies = [tone["frequency_hz"] for tone in found]
        timing = {"settle_sec": args.settle_sec, "margin_sec": args.margin_sec}
        phone.listen_for(frequencies)

        anti = ToneSet(48_000, args.max_tones)

        def new_controller() -> PhasorController:
            return PhasorController(
                PhasorConfig(probe_amplitude=args.probe_amplitude, max_amplitude=args.max_anti_amplitude,
                             # Readings come about every 3 s here; give a correction time to show.
                             recalibrate_after=5))

        controllers = [new_controller() for _ in frequencies]

        def apply_command(i: int, command) -> None:
            anti.set(i, frequencies[i] + command.frequency_offset_hz, command.amplitude, command.phase_rad)

        with sd.OutputStream(device=anti_index, channels=2, samplerate=48_000, dtype="float32", callback=anti):
            report["solve"] = control_tones(controllers, phone.tone_bank, apply_command, duration_sec=args.solve_sec, **timing)
            held = list(anti.tones)[: len(frequencies)]
            checks = {}
            for label, on in (("on_1", True), ("off", False), ("on_2", True)):
                for i, (f, a, p) in enumerate(held):
                    anti.set(i, f, a if on else 0.0, p)
                time.sleep(3)
                checks[label] = analyse(*phone.record(label, args.capture_sec), frequencies)
            report["check"] = checks
            off = checks["off"]
            for label in ("on_1", "on_2"):
                drops = [o - c for o, c in zip(off["tone_dbfs"], checks[label]["tone_dbfs"])]
                print(f"{label}: " + ", ".join(f"{f:.0f} Hz {d:.1f} dB" for f, d in zip(frequencies, drops))
                      + f" | 50-2000 Hz {off['band_dbfs'] - checks[label]['band_dbfs']:.1f} dB")
            if args.hold_sec > 0:
                report["hold"] = control_tones(
                    controllers, phone.tone_bank, apply_command, duration_sec=args.hold_sec, **timing)
                report["after_hold"] = analyse(*phone.record("after_hold", args.capture_sec), frequencies)
                drops = [o - c for o, c in zip(off["tone_dbfs"], report["after_hold"]["tone_dbfs"])]
                print("after hold: " + ", ".join(f"{f:.0f} Hz {d:.1f} dB" for f, d in zip(frequencies, drops))
                      + f" | 50-2000 Hz {off['band_dbfs'] - report['after_hold']['band_dbfs']:.1f} dB")
            if args.change_gain is not None and source_stream:
                change_source(player, args.change_gain, args.change_shift_ms / 1000.0)
                report["recover"] = control_tones(
                    controllers, phone.tone_bank, apply_command, duration_sec=args.recover_sec, **timing)
            if args.watch_sec > 0:
                added = parse_tones(args.add_tones)
                if added and isinstance(player, ToneSet):
                    offset = len(parse_tones(args.source_tones))
                    for i, (f, a) in enumerate(added):
                        player.set(offset + i, f, a, i * 2.0)
                report["watch"] = []
                ends = time.monotonic() + args.watch_sec
                while time.monotonic() < ends:
                    steps = control_tones(controllers, phone.tone_bank, apply_command,
                                          duration_sec=args.watch_every_sec, **timing)
                    residual = phone.record("watch", 6.0)
                    fresh = new_tones(find_tones(*residual, max_tones=args.max_tones,
                                                 min_prominence_db=args.min_prominence_db),
                                      frequencies, args.max_tones)
                    for f in fresh:
                        print(f"new tone at {f:.2f} Hz", flush=True)
                        frequencies.append(f)
                        controllers.append(new_controller())
                    if fresh:
                        phone.listen_for(frequencies)
                    report["watch"].append({"steps": steps, "added": fresh,
                                            "residual": analyse(*residual, frequencies)})
                    print(f"watching: 50-2000 Hz {report['watch'][-1]['residual']['band_dbfs']:.1f} dBFS "
                          f"(noise alone was {off['band_dbfs']:.1f})", flush=True)
    finally:
        if source_stream:
            source_stream.stop()
            source_stream.close()
        run_dir = args.run_root / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "report.json").write_text(json.dumps(report, indent=2))
        print("report:", run_dir / "report.json")


if __name__ == "__main__":
    main()
