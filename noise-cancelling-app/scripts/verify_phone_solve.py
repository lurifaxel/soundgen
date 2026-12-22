"""Solve for the anti-tone, hold it, and check the reduction in raw phone audio.

Raw audio is recorded with the anti-tone on, off and on again while the source keeps playing.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_phone_quiet_spot_search import SineCallback, ToneState, sd
from run_phone_solve import control_loop, resolve_output_devices
from src.phasor_control import PhasorConfig, PhasorController
from src.phone_noise_lab import build_mic_meter_command, fetch_phone_heartbeat, post_phone_command


def record(server_url: str, server_root: Path, label: str, seconds: float, frequency_hz: float) -> Path:
    capture_id = f"verify{int(time.time() * 1000)}"
    post_phone_command(server_url, build_mic_meter_command(
        True,
        target_tone_frequency_hz=frequency_hz,
        raw_capture={"enabled": True, "capture_id": capture_id, "label": label,
                     "sample_rate": 48000, "target_duration_sec": seconds},
    ))
    deadline = time.time() + seconds + 30
    while time.time() < deadline:
        status = (fetch_phone_heartbeat(server_url).get("mic_meter") or {}).get("raw_audio_capture") or {}
        if status.get("capture_id") == capture_id and status.get("uploaded"):
            break
        time.sleep(0.5)
    else:
        raise RuntimeError(f"raw capture {label} was not uploaded")
    import urllib.request
    with urllib.request.urlopen(f"{server_url}/api/state", timeout=5) as response:
        run_dir = server_root / json.load(response)["run_dir_path"]
    return run_dir / "phone_raw_audio" / f"{capture_id}_{label}.wav"


def levels(path: Path, frequency_hz: float) -> dict:
    """Tone level per one-second window, and overall level."""
    rate, audio = wavfile.read(path)
    audio = audio.astype(float)
    if np.abs(audio).max() > 2:
        audio /= 32768
    window = np.hanning(rate)
    carrier = np.exp(-2j * math.pi * frequency_hz * np.arange(rate) / rate)
    tones = [20 * math.log10(abs(2 * np.sum(audio[i:i + rate] * window * carrier) / window.sum()) + 1e-12)
             for i in range(0, audio.size - rate + 1, rate // 2)]
    return {"file": str(path), "seconds": audio.size / rate, "tone_dbfs": tones,
            "tone_median_dbfs": float(np.median(tones)), "tone_worst_dbfs": max(tones),
            "rms_dbfs": float(20 * math.log10(np.sqrt(np.mean(audio**2)) + 1e-12))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-output-device", default="Huset JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=ROOT)
    parser.add_argument("--frequency-hz", type=float, default=180.0)
    parser.add_argument("--capture-sec", type=float, default=12.0)
    parser.add_argument("--source-amplitude", type=float, default=0.04)
    parser.add_argument("--probe-amplitude", type=float, default=0.02)
    parser.add_argument("--max-anti-amplitude", type=float, default=0.06)
    args = parser.parse_args()

    controller = PhasorController(PhasorConfig(probe_amplitude=args.probe_amplitude, max_amplitude=args.max_anti_amplitude))
    source = ToneState(args.frequency_hz, 0.0, 0.0)
    anti = ToneState(args.frequency_hz, 0.0, 0.0)
    source_index, anti_index = resolve_output_devices(args.source_output_device, args.anti_output_device)

    def stream(device: int, state: ToneState, rate: int) -> sd.OutputStream:
        return sd.OutputStream(device=device, channels=2, samplerate=rate, dtype="float32",
                               callback=SineCallback(state, rate))

    def read_telemetry():
        return (fetch_phone_heartbeat(args.server_url).get("mic_meter") or {}).get("target_tone_telemetry")

    def apply_command(command) -> None:
        anti.set(args.frequency_hz + command.frequency_offset_hz, command.amplitude,
                 math.degrees(command.phase_rad))

    post_phone_command(args.server_url, build_mic_meter_command(True, target_tone_frequency_hz=args.frequency_hz))
    results = {}
    with stream(source_index, source, 44_100), stream(anti_index, anti, 48_000):
        source.set(args.frequency_hz, args.source_amplitude, 0.0)
        control_loop(controller, read_telemetry, apply_command, steps=20, settle_sec=1.8)
        if controller.state != "track":
            raise RuntimeError(f"solver did not reach tracking: {controller.reason}")
        held = anti.snapshot()
        for label, amplitude in (("on_1", held.amplitude), ("off", 0.0), ("on_2", held.amplitude)):
            anti.set(held.frequency_hz, amplitude, held.phase_deg)
            time.sleep(3)
            results[label] = levels(record(args.server_url, args.server_root, label, args.capture_sec, args.frequency_hz),
                                    args.frequency_hz)
            print(label, {k: round(v, 1) for k, v in results[label].items()
                          if k in ("seconds", "tone_median_dbfs", "tone_worst_dbfs", "rms_dbfs")}, flush=True)

    off = results["off"]["tone_median_dbfs"]
    for label in ("on_1", "on_2"):
        print(f"{label}: median reduction {off - results[label]['tone_median_dbfs']:.1f} dB, "
              f"worst second {off - results[label]['tone_worst_dbfs']:.1f} dB")
    run_dir = ROOT / "runs" / "phone_solve_verify" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    (run_dir / "report.json").write_text(json.dumps(results, indent=2))
    print("report:", run_dir / "report.json")


if __name__ == "__main__":
    main()
