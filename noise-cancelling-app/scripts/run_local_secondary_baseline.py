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
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from queue import Empty, Queue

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
CALIBRATION_SEC = 6.0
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


def measure_path(devices: tuple[int, int], hz: float, amplitude: float) -> tuple[float, float]:
    """Measure quiet floor and sine magnitude in separate captures."""
    silence = sd.playrec(np.zeros((int(CALIBRATION_SEC * RATE), 1), dtype=np.float32),
                         samplerate=RATE, channels=1, device=devices, dtype="float32", blocking=True)[:, 0]
    floor = demodulate(silence[RATE:], hz)
    heard = sd.playrec(tone(hz, amplitude, CALIBRATION_SEC)[:, None], samplerate=RATE,
                       channels=1, device=devices, dtype="float32", blocking=True)[:, 0]
    return floor, demodulate(heard[RATE:], hz)


def repeat_target(devices: tuple[int, int], hz: float, amplitude: float) -> tuple[float, float]:
    """Measure a selected level and require a confident target-range result."""
    floor, measured = measure_path(devices, hz, amplitude)
    if measured <= max(1e-8, 3 * floor) or not 0.5 * TARGET_MIC_PEAK <= measured <= 2 * TARGET_MIC_PEAK:
        raise RuntimeError(f"auxiliary repeat missed target: {measured!r}")
    return floor, measured


def calibrate_auxiliary(hz: float, microphone: str, speakers: str) -> dict:
    """Measure the local path and choose a safe amplitude near the target mic peak."""
    devices = (resolve_input_device(microphone), resolve_output_device(speakers, role="auxiliary")[0])
    floor, measured = measure_path(devices, hz, TEST_AMPLITUDE)
    probe_peak = TEST_AMPLITUDE
    attempts = [{"peak": probe_peak, "measured_mic_peak": measured}]
    if not np.isfinite(measured) or measured <= max(1e-8, 3 * floor):
        probe_peak *= 2
        retry_floor, measured = measure_path(devices, hz, probe_peak)
        floor = max(floor, retry_floor)
        attempts.append({"peak": probe_peak, "measured_mic_peak": measured})
        if not np.isfinite(measured) or measured <= max(1e-8, 3 * floor):
            raise RuntimeError(
                f"auxiliary path was not measurable after bounded retry: floor={floor!r}, attempts={attempts!r}"
            )
    amplitude = probe_peak * TARGET_MIC_PEAK / measured
    if not np.isfinite(amplitude) or amplitude > MAX_AMPLITUDE:
        raise RuntimeError(f"target auxiliary path needs unsafe digital peak: {amplitude!r}")
    repeat_floor, repeated = repeat_target(devices, hz, amplitude)
    recalculated = None
    repeated_after = None
    if abs(repeated - TARGET_MIC_PEAK) > 0.05 * TARGET_MIC_PEAK:
        recalculated = amplitude * TARGET_MIC_PEAK / repeated
        if not np.isfinite(recalculated) or recalculated > MAX_AMPLITUDE:
            raise RuntimeError(f"auxiliary recalculation needs unsafe digital peak: {recalculated!r}")
        repeat_floor, repeated_after = repeat_target(devices, hz, recalculated)
        amplitude = recalculated
    return {"hz": hz, "floor_mic_peak": floor, "probe_attempts": attempts, "probe_peak": probe_peak,
            "measured_mic_peak": measured, "repeat_floor_mic_peak": repeat_floor,
            "repeat_mic_peak": repeated, "recalculated_peak": recalculated,
            "repeat_after_recalculation_mic_peak": repeated_after,
            "target_mic_peak": TARGET_MIC_PEAK, "selected_peak": amplitude,
            "max_peak": MAX_AMPLITUDE, "microphone": microphone, "speakers": speakers}


class AuxiliaryTone:
    """Play the calibrated tone after a relative onset, with a hard duration limit."""

    def __init__(self, hz: float, amplitude: float, onset: float) -> None:
        self.hz, self.amplitude, self.onset = hz, amplitude, onset
        self.started = time.monotonic()
        self.first_nonzero_callback_monotonic_sec = None
        self.samples = 0
        self.callback_errors = []

    def __call__(self, outdata: np.ndarray, frames: int, _time, status) -> None:
        if status:
            self.callback_errors.append(str(status))
        t = (self.samples + np.arange(frames)) / RATE
        active = (t >= self.onset) & (t < AUXILIARY_LIMIT_SEC)
        if np.any(active) and self.first_nonzero_callback_monotonic_sec is None:
            self.first_nonzero_callback_monotonic_sec = time.monotonic()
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


def start_auxiliary(args: argparse.Namespace, result: dict) -> tuple[object, AuxiliaryTone]:
    """Start the auxiliary output stream at the controller-relative onset estimate."""
    onset = CONTROLLER_ONSET_SEC + SETUP_LEAD_SEC
    player = AuxiliaryTone(args.secondary_hz, result["auxiliary"]["selected_peak"], onset)
    device = resolve_output_device(args.speakers, role="auxiliary")[0]
    stream = sd.OutputStream(device=device, channels=2, samplerate=RATE,
                             dtype="float32", callback=player)
    stream.start()
    result["_stream"] = stream
    result["auxiliary_relative_onset_sec"] = onset
    result["auxiliary_started_utc"] = datetime.now(UTC).isoformat()
    result["auxiliary_started_monotonic_sec"] = player.started
    return stream, player


def maybe_start_auxiliary(line: str, args: argparse.Namespace, result: dict,
                          stream, with_secondary: bool):
    """Start once when the child announces the glide case."""
    if with_secondary and line.strip() == "Running glide" and stream is None:
        stream, player = start_auxiliary(args, result)
        result["auxiliary_player"] = player
        return stream, True
    return stream, False


def record_output_line(line: str, arrival: float, result: dict, timing) -> None:
    """Record one child line on the parent's monotonic clock."""
    text = line.rstrip("\n")
    timing.write(json.dumps({"event": "stdout", "arrival_monotonic_sec": arrival,
                             "line": text}) + "\n")
    timing.flush()
    result.setdefault("stdout_events", []).append({"arrival_monotonic_sec": arrival,
                                                    "line": text})
    result.setdefault("stdout_first_arrival_monotonic_sec", arrival)
    if line.lower().startswith("saved "):
        result["child_saved_folder"] = line[6:].strip()
    if any(token in text.lower() for token in ("silent", "hush", "seemed to grow")):
        result.setdefault("hush_events", []).append({"arrival_monotonic_sec": arrival,
                                                       "line": text})


def stop_process(process) -> None:
    """Stop the runner child, escalating within its own process group if needed."""
    if process is None or process.poll() is not None:
        return
    process.send_signal(signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def comparison_command(args: argparse.Namespace) -> list[str]:
    """Select the legacy paired driver or the tracked single-drift driver."""
    driver = "runs/two_mac_glide.py" if args.source_mode == "paired" else "scripts/run_single_drift_case.py"
    return [sys.executable, driver, args.player,
            "--source-volume", str(SOURCE_VOLUME), "--local-volume", str(LOCAL_VOLUME)]


def consume_output(process, args: argparse.Namespace, result: dict, folder: Path,
                   with_secondary: bool) -> tuple[object, bool]:
    """Drain child output under a watchdog and optionally start the auxiliary."""
    lines: Queue[tuple[str | None, float]] = Queue()

    def read_output() -> None:
        for line in process.stdout or ():
            lines.put((line, time.monotonic()))
        lines.put((None, time.monotonic()))

    threading.Thread(target=read_output, daemon=True).start()
    deadline, marker, stream = time.monotonic() + 220, False, None
    with (folder / "comparison.log").open("w", encoding="utf-8") as log:
        timing = (folder / "comparison_timing.jsonl").open("w", encoding="utf-8")
        result["timing_log"] = str(timing.name)
        while time.monotonic() < deadline:
            try:
                line, arrival = lines.get(timeout=0.2)
            except Empty:
                if process.poll() is not None:
                    break
                continue
            if line is None:
                break
            record_output_line(line, arrival, result, timing)
            log.write(line)
            log.flush()
            print(line, end="", flush=True)
            started, matched = maybe_start_auxiliary(line, args, result, stream, with_secondary)
            if matched:
                stream, marker = started, True
                result["glide_marker_arrival_monotonic_sec"] = arrival
        timing.close()
    return stream, marker


def child_timing(result: dict) -> dict:
    """Extract child controller and phone-window clocks from its saved summary."""
    folder = result.get("child_saved_folder")
    if not folder:
        return {}
    path = Path(folder) / "summary.json"
    if not path.exists():
        return {}
    summary = json.loads(path.read_text(encoding="utf-8"))
    cases = []
    for case in summary.get("cases", []):
        windows = {name: {key: value.get(key) for key in ("started_monotonic_sec",
                                                           "completed_since_controller_sec")}
                   for name, value in case.get("windows", {}).items()}
        cases.append({"source": case.get("source"),
                      "controller_started_monotonic_sec": case.get("controller_started_monotonic_sec"),
                      "windows": windows})
    return {"summary": str(path), "controller_cases": cases}


def comparison(args: argparse.Namespace, result: dict, folder: Path,
               with_secondary: bool) -> tuple[subprocess.Popen, object]:
    """Run the comparison with a watchdog and optionally start the auxiliary on glide."""
    result["command"] = comparison_command(args)
    process = subprocess.Popen(result["command"], cwd=APP, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, bufsize=1,
                               env={**os.environ, "PYTHONUNBUFFERED": "1"}, start_new_session=True)
    result["_process"] = process
    result["process_created_monotonic_sec"] = time.monotonic()
    stream, marker = consume_output(process, args, result, folder, with_secondary)
    if process.poll() is None:
        stop_process(process)
        raise TimeoutError("paired comparison exceeded 220 seconds")
    result["comparison_exit"] = process.returncode
    if process.returncode:
        raise RuntimeError(f"comparison failed with exit {process.returncode}")
    result["child_timing"] = child_timing(result)
    if with_secondary:
        if not marker or stream is None:
            raise RuntimeError("glide marker or auxiliary stream was missing")
        player = result.pop("auxiliary_player")
        result["auxiliary_first_nonzero_callback_monotonic_sec"] = (
            player.first_nonzero_callback_monotonic_sec
        )
        result["auxiliary_callback_errors"] = player.callback_errors
        result["auxiliary_callback_samples"] = player.samples
        if player.callback_errors or not player.samples:
            raise RuntimeError("auxiliary callback was unhealthy")
    return process, stream


def restore(args: argparse.Namespace, folder: Path, result: dict, process, stream,
            settings_before: bytes | None, before_volume: int | None) -> None:
    """Stop both playback paths and restore the saved settings."""
    result.pop("auxiliary_player", None)
    if stream is not None:
        try:
            stream.stop()
            stream.close()
        except Exception as problem:
            result["auxiliary_close_error"] = str(problem)
    if process is not None and process.poll() is None:
        try:
            stop_process(process)
        except Exception as problem:
            result["comparison_close_error"] = str(problem)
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
    try:
        if settings_before is None:
            SETTINGS.unlink(missing_ok=True)
        else:
            SETTINGS.write_bytes(settings_before)
    except Exception as problem:
        result["settings_restore_error"] = str(problem)
    if before_volume is not None:
        try:
            result["volume_restore"] = ensure_macos_output_volume(before_volume)
        except Exception as problem:
            result["volume_restore_error"] = str(problem)
    (folder / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"saved {folder}", flush=True)


def run(args: argparse.Namespace) -> Path:
    """Calibrate, run the paired comparison, and restore changed settings."""
    folder = APP / "runs" / "local-secondary-hardware" / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    before_volume = get_macos_output_volume().get("volume")
    settings_before = SETTINGS.read_bytes() if SETTINGS.exists() else None
    result: dict = {"source_volume": SOURCE_VOLUME, "local_volume": LOCAL_VOLUME,
                    "secondary_hz": args.secondary_hz, "source_mode": args.source_mode,
                    "auxiliary_limit_sec": AUXILIARY_LIMIT_SEC}
    process = stream = None
    try:
        if before_volume is None or not ensure_macos_output_volume(LOCAL_VOLUME)["ok"]:
            raise RuntimeError("could not set or read local volume 40")
        result["initial_volume"] = before_volume
        result["auxiliary"] = calibrate_auxiliary(args.secondary_hz, args.microphone, args.speakers)
        control = {}
        result["glide_control"] = control
        control_folder = folder / "glide-control"
        control_folder.mkdir()
        process, stream = comparison(args, control, control_folder, False)
        control.pop("_process", None)
        control.pop("_stream", None)
        secondary_folder = folder / "glide-secondary"
        secondary_folder.mkdir()
        process, stream = comparison(args, result, secondary_folder, True)
    except BaseException as problem:
        result["error"] = str(problem) or type(problem).__name__
        raise
    finally:
        process = result.pop("_process", process)
        stream = result.pop("_stream", stream)
        control = result.get("glide_control", {})
        process = control.pop("_process", process)
        stream = control.pop("_stream", stream)
        restore(args, folder, result, process, stream, settings_before, before_volume)
    return folder


def main() -> None:
    """Parse bounded-run arguments."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("player", nargs="?")
    parser.add_argument("--secondary-hz", type=float, choices=(93, 107), default=93)
    parser.add_argument(
        "--source-mode", choices=("paired", "drift"), default="paired",
        help="paired keeps the legacy steady-plus-drift driver; drift uses the same asset in both branches",
    )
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
