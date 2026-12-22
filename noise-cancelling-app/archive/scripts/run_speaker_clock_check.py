"""Play each speaker alone and measure its tone against the phone's sample clock.

Start the phone server and the phone app first (scripts/prepare_phone_testbed.py).
"""

from __future__ import annotations

import argparse
import cmath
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
from src.phasor_control import measurement_from_telemetry
from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
)


def capture_peak(server_url: str, server_root: Path, label: str, seconds: float = 4.0) -> dict:
    """Record raw phone audio and return the strongest frequency and its margin."""
    capture_id = f"clock{int(time.time())}"
    state = post_phone_command(
        server_url,
        build_mic_meter_command(
            True,
            raw_capture={"enabled": True, "capture_id": capture_id, "label": label,
                         "sample_rate": 48000, "target_duration_sec": seconds},
        ),
    )
    del state
    deadline = time.time() + seconds + 30
    while time.time() < deadline:
        status = (fetch_phone_heartbeat(server_url).get("mic_meter") or {}).get("raw_audio_capture") or {}
        if status.get("capture_id") == capture_id and status.get("uploaded"):
            break
        time.sleep(0.5)
    else:
        raise RuntimeError(f"raw capture {label} was not uploaded")
    # The server may run from another checkout, and reports its run directory relative to that.
    import urllib.request
    with urllib.request.urlopen(f"{server_url}/api/state", timeout=5) as response:
        run_dir = server_root / json.load(response)["run_dir_path"]
    rate, audio = wavfile.read(run_dir / "phone_raw_audio" / f"{capture_id}_{label}.wav")
    audio = audio.astype(float)
    if np.abs(audio).max() > 2:
        audio /= 32768
    spectrum = 2 * np.abs(np.fft.rfft(audio * np.hanning(audio.size), 8 * audio.size)) / np.hanning(audio.size).sum()
    freqs = np.fft.rfftfreq(8 * audio.size, 1 / rate)
    band = (freqs >= 40) & (freqs <= 1000)
    peak = np.argmax(np.where(band, spectrum, 0))
    others = band & (np.abs(freqs - freqs[peak]) > 3)
    return {
        "peak_hz": float(freqs[peak]),
        "peak_dbfs": float(20 * math.log10(spectrum[peak] + 1e-12)),
        "margin_db": float(20 * math.log10(spectrum[peak] / (spectrum[others].max() + 1e-12))),
    }


def track_phase(server_url: str, seconds: float) -> list:
    readings, seen = [], None
    end = time.time() + seconds
    while time.time() < end:
        meter = fetch_phone_heartbeat(server_url).get("mic_meter") or {}
        reading = measurement_from_telemetry(meter.get("target_tone_telemetry"))
        if reading and (reading.clock_id, reading.time_sec) != seen:
            seen = (reading.clock_id, reading.time_sec)
            readings.append(reading)
        time.sleep(0.25)
    return readings


def fit(readings: list) -> dict:
    if len(readings) < 10 or len({r.clock_id for r in readings}) != 1:
        raise RuntimeError(f"too few readings on one clock: {len(readings)}")
    times = np.array([r.time_sec for r in readings])
    phases = np.unwrap([cmath.phase(r.phasor) for r in readings])
    slope, start = np.polyfit(times, phases, 1)
    residual = phases - (slope * times + start)
    return {
        "readings": len(readings),
        "span_sec": float(times[-1] - times[0]),
        "offset_hz": float(slope / (2 * math.pi)),
        "residual_rms_deg": float(math.degrees(np.sqrt(np.mean(residual**2)))),
        "largest_step_deg": float(math.degrees(np.abs(np.diff(phases)).max())),
        "level_dbfs": float(20 * math.log10(np.median([abs(r.phasor) for r in readings]))),
        "times": times.tolist(),
        "phases_rad": phases.tolist(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-output-device", default="JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--server-root", type=Path, default=ROOT, help="checkout the phone server runs from")
    parser.add_argument("--frequency-hz", type=float, default=180.0)
    parser.add_argument("--amplitude", type=float, default=0.04)
    parser.add_argument("--track-sec", type=float, default=60.0)
    parser.add_argument("--rounds", type=int, default=2)
    args = parser.parse_args()

    speakers = {
        "source": (resolve_sounddevice_output_device_spec(args.source_output_device, role="source")[0], 44_100),
        "anti": (resolve_sounddevice_output_device_spec(args.anti_output_device, role="anti")[0], 48_000),
    }
    run_dir = ROOT / "runs" / "speaker_clock_check" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    results: list[dict] = []
    for round_index in range(args.rounds):
        for name, (device, rate) in speakers.items():
            tone = ToneState(args.frequency_hz, args.amplitude, 0.0)
            with sd.OutputStream(device=device, channels=2, samplerate=rate, dtype="float32",
                                 callback=SineCallback(tone, rate)):
                time.sleep(3)
                result = {"speaker": name, "round": round_index + 1}
                if round_index == 0:
                    result["raw"] = capture_peak(args.server_url, args.server_root, name)
                post_phone_command(
                    args.server_url,
                    build_mic_meter_command(True, target_tone_frequency_hz=args.frequency_hz),
                )
                time.sleep(4)
                result["fit"] = fit(track_phase(args.server_url, args.track_sec))
            results.append(result)
            summary = {k: round(v, 4) for k, v in result["fit"].items() if not isinstance(v, list)}
            print(name, round_index + 1, result.get("raw", ""), summary, flush=True)
            (run_dir / "report.json").write_text(json.dumps({"config": vars(args), "results": results}, indent=2, default=str))
            time.sleep(3)
    offsets = {name: [r["fit"]["offset_hz"] for r in results if r["speaker"] == name] for name in speakers}
    differences = [s - a for s, a in zip(offsets["source"], offsets["anti"])]
    print("source minus anti (Hz):", [round(d, 4) for d in differences])
    print("report:", run_dir / "report.json")


if __name__ == "__main__":
    main()
