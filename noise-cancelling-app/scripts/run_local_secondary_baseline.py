"""Run one bounded steady/glide comparison with a measured local secondary tone.

Use ``--dry-run`` to validate cleanup planning without touching audio or the network.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import sounddevice as sd

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, get_macos_output_volume  # noqa: E402

SETTINGS = APP / "runs" / "always-on" / "settings.json"
RATE = 48_000
LOCAL_VOLUME = 40
SOURCE_VOLUME = 30
TEST_AMPLITUDE = 0.001
MAX_AMPLITUDE = 0.005
TARGET_MIC_PEAK = 0.000175
AUXILIARY_LIMIT_SEC = 48.0
CONTROLLER_ONSET_SEC = 13.0
SETUP_LEAD_SEC = 6.0


def demodulate(samples: np.ndarray, hz: float) -> float:
    """Estimate a sine peak from microphone samples."""
    t = np.arange(samples.size) / RATE
    return float(2 * abs(np.mean(samples * np.exp(-2j * np.pi * hz * t))))


def tone(hz: float, amplitude: float, seconds: float) -> np.ndarray:
    """Make a short diagnostic tone for local path calibration."""
    count = int(seconds * RATE)
    t = np.arange(count) / RATE
    return (amplitude * np.sin(2 * np.pi * hz * t)).astype(np.float32)


def calibrate_auxiliary(hz: float, microphone: str, speakers: str) -> dict:
    """Measure the local path and choose a safe amplitude near the target mic peak."""
    devices = (resolve_input_device(microphone), resolve_output_device(speakers, role="auxiliary")[0])
    probe = tone(hz, TEST_AMPLITUDE, 3.0)
    heard = sd.playrec(probe[:, None], samplerate=RATE, channels=1, device=devices,
                       dtype="float32", blocking=True)[:, 0]
    measured = demodulate(heard[RATE:], hz)
    if not np.isfinite(measured) or measured <= 1e-8:
        raise RuntimeError(f"auxiliary path was not measurable: {measured!r}")
    amplitude = TEST_AMPLITUDE * TARGET_MIC_PEAK / measured
    if not np.isfinite(amplitude) or amplitude > MAX_AMPLITUDE:
        raise RuntimeError(f"target auxiliary path needs unsafe digital peak: {amplitude!r}")
    return {"hz": hz, "probe_peak": TEST_AMPLITUDE, "measured_mic_peak": measured,
            "target_mic_peak": TARGET_MIC_PEAK, "selected_peak": amplitude,
            "max_peak": MAX_AMPLITUDE, "microphone": microphone, "speakers": speakers}


class AuxiliaryTone:
    """Play the calibrated tone after a relative onset, with a hard duration limit."""

    def __init__(self, hz: float, amplitude: float, onset: float) -> None:
        self.hz, self.amplitude, self.onset = hz, amplitude, onset
        self.started = time.monotonic()
        self.samples = 0

    def __call__(self, outdata: np.ndarray, frames: int, _time, _status) -> None:
        t = (self.samples + np.arange(frames)) / RATE
        active = (t >= self.onset) & (t < AUXILIARY_LIMIT_SEC)
        outdata.fill(0)
        outdata[active, :] = (self.amplitude * np.sin(2 * np.pi * self.hz * t[active]))[:, None]
        self.samples += frames


def dry_run() -> None:
    """Exercise the bounded tone state without opening devices or processes."""
    player = AuxiliaryTone(93.0, TARGET_MIC_PEAK, CONTROLLER_ONSET_SEC + SETUP_LEAD_SEC)
    block = np.zeros((480, 2), dtype=np.float32)
    player(block, len(block), None, None)
    assert np.max(np.abs(block)) == 0
    assert player.onset == 19.0
    print("dry-run: cleanup bounds and 19.0 s relative onset validated", flush=True)


def comparison(args: argparse.Namespace, result: dict, folder: Path) -> tuple[subprocess.Popen, object]:
    """Run the existing paired comparison and start the auxiliary for its glide case."""
    result["command"] = [sys.executable, "runs/two_mac_glide.py", args.player,
                         "--source-volume", str(SOURCE_VOLUME), "--local-volume", str(LOCAL_VOLUME)]
    process = subprocess.Popen(result["command"], cwd=APP, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, bufsize=1,
                               env={**os.environ, "PYTHONUNBUFFERED": "1"})
    result["_process"] = process
    stream = None
    with (folder / "comparison.log").open("w", encoding="utf-8") as log:
        for line in process.stdout or ():
            log.write(line)
            log.flush()
            print(line, end="", flush=True)
            if line.strip() == "Running glide" and stream is None:
                onset = CONTROLLER_ONSET_SEC + SETUP_LEAD_SEC
                player = AuxiliaryTone(args.secondary_hz, result["auxiliary"]["selected_peak"], onset)
                device = resolve_output_device(args.speakers, role="auxiliary")[0]
                stream = sd.OutputStream(device=device, channels=2, samplerate=RATE,
                                         dtype="float32", callback=player)
                stream.start()
                result["_stream"] = stream
                result["auxiliary_relative_onset_sec"] = onset
                result["auxiliary_started_utc"] = datetime.now(UTC).isoformat()
    process.wait(timeout=220)
    result["comparison_exit"] = process.returncode
    if process.returncode:
        raise RuntimeError(f"comparison failed with exit {process.returncode}")
    return process, stream


def restore(args: argparse.Namespace, folder: Path, result: dict, process, stream,
            settings_before: bytes | None, before_volume: int | None) -> None:
    """Stop both playback paths and restore the saved settings."""
    if stream is not None:
        stream.stop()
        stream.close()
    if process is not None and process.poll() is None:
        process.send_signal(signal.SIGTERM)
        process.wait(timeout=10)
    try:
        import urllib.request
        request = urllib.request.Request(
            f"{args.player.rstrip('/')}/command",
            data=b'{"play":null,"volume":0}',
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=5)
    except Exception as problem:
        result["remote_stop_error"] = str(problem)
    if settings_before is None:
        SETTINGS.unlink(missing_ok=True)
    else:
        SETTINGS.write_bytes(settings_before)
    if before_volume is not None:
        ensure_macos_output_volume(before_volume)
    (folder / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"saved {folder}", flush=True)


def run(args: argparse.Namespace) -> Path:
    """Calibrate, run the paired comparison, and restore changed settings."""
    folder = APP / "runs" / "local-secondary-hardware" / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    before_volume = get_macos_output_volume().get("volume")
    settings_before = SETTINGS.read_bytes() if SETTINGS.exists() else None
    result: dict = {"source_volume": SOURCE_VOLUME, "local_volume": LOCAL_VOLUME,
                    "secondary_hz": args.secondary_hz, "auxiliary_limit_sec": AUXILIARY_LIMIT_SEC}
    process = stream = None
    try:
        if before_volume is None or not ensure_macos_output_volume(LOCAL_VOLUME)["ok"]:
            raise RuntimeError("could not set or read local volume 40")
        result["initial_volume"] = before_volume
        result["auxiliary"] = calibrate_auxiliary(args.secondary_hz, args.microphone, args.speakers)
        process, stream = comparison(args, result, folder)
    finally:
        process = result.pop("_process", process)
        stream = result.pop("_stream", stream)
        restore(args, folder, result, process, stream, settings_before, before_volume)
    return folder


def main() -> None:
    """Parse bounded-run arguments."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("player", nargs="?")
    parser.add_argument("--secondary-hz", type=float, choices=(93, 107), default=93)
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        dry_run()
    elif not args.player:
        parser.error("player URL is required unless --dry-run is used")
    else:
        run(args)


if __name__ == "__main__":
    main()
