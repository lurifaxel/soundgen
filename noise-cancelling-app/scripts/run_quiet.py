"""Listen for steady tones at the phone, cancel them all, and check the result in raw audio.

The controller is not told what the noise is: it records a few seconds, picks out the
tones and cancels those. For testing, a noise can be played on a second speaker with
--source-tones or --source-wav. Without either, whatever is in the room is the noise.
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_phone_quiet_spot_search import sd
from src.multi_tone import LoopSource, ToneSet, bank_measurements, find_tones
from src.path_model import PathModel, calibration_frequencies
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
    margin_sec: float = 0.5,
    spacing_sec: float = 0.2,
    poll_sec: float = 0.03,
    stop: Callable[[], bool] = lambda: False,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Like run_phone_solve.control_loop, for several tones measured from one window.

    Each tone keeps its own timing: after its command changes it waits until that is
    audible in a whole window, while a tone still being listened to takes every new one.
    """
    count = len(controllers)

    def read():
        return bank_measurements(read_telemetry(), count)

    history: list[dict] = []
    began = clock()
    first = read()
    # Commands from an earlier call may not have taken effect yet.
    due = [first[2] + margin_sec if first else 0.0] * count
    clock_ids = [first[0][0].clock_id if first else None] * count
    latest: list[dict] = [{"reason": "waiting", "tone_dbfs": None, "reduction_db": None, "amplitude": 0.0,
                           "frequency_offset_hz": 0.0} for _ in range(count)]
    while clock() - began < duration_sec and not stop():
        sleep(poll_sec)
        current = read()
        if current is None:
            history.append({"t": clock() - began, "reason": "no_telemetry"})
            sleep(poll_sec * 5)
            continue
        readings, start, _ = current
        ready = [i for i in range(count) if readings[i].clock_id != clock_ids[i] or start >= due[i]]
        if not ready:
            continue
        changed = []
        for i in ready:
            controller, measurement = controllers[i], readings[i]
            tracking, source_level = controller.state == "track", controller.source_level
            before = controller.command()
            command = controller.update(measurement)
            apply_command(i, command)
            if command != before:
                changed.append(i)
            clock_ids[i] = measurement.clock_id
            due[i] = start + spacing_sec
            level = max(abs(measurement.phasor), 1e-9)
            latest[i] = {
                "reason": controller.reason,
                "tone_dbfs": 20.0 * math.log10(level),
                "reduction_db": 20.0 * math.log10(source_level / level) if tracking else None,
                "amplitude": command.amplitude,
                "frequency_offset_hz": command.frequency_offset_hz,
            }
        if changed:
            after = read() or current
            for i in changed:
                due[i] = after[2] + margin_sec
        history.append({"t": clock() - began, "tones": [dict(tone) for tone in latest]})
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
        with urllib.request.urlopen(f"{self.server_url}/api/tone-bank", timeout=2) as response:
            return json.load(response).get("telemetry")

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        capture_id = f"quiet{int(time.time() * 1000)}"
        post_phone_command(self.server_url, build_mic_meter_command(
            True,
            target_tone_frequencies_hz=self.frequencies,
            raw_capture={"enabled": True, "capture_id": capture_id, "label": label,
                         "sample_rate": 48000, "target_duration_sec": seconds},
        ))
        with urllib.request.urlopen(f"{self.server_url}/api/state", timeout=5) as response:
            captures = self.server_root / json.load(response)["run_dir_path"] / "phone_raw_audio"
        # Watch for the file itself: the phone's status only arrives once a second.
        # The server writes the .json after the audio, so it marks a complete recording.
        done = captures / f"{capture_id}_{label}.json"
        deadline = time.time() + seconds + 30
        while not done.exists():
            if time.time() > deadline:
                raise RuntimeError(f"raw capture {label} was not uploaded to {captures}")
            time.sleep(0.05)
        rate, audio = wavfile.read(captures / f"{capture_id}_{label}.wav")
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


def locked_after(history: list[dict], count: int, reduction_db: float = 15.0) -> float | None:
    """Seconds until every tone first read at least `reduction_db` down."""
    for entry in history:
        tones = entry.get("tones") or []
        if count and len(tones) == count and all((t["reduction_db"] or 0.0) >= reduction_db for t in tones):
            return entry["t"]
    return None


def is_gone(controller: PhasorController) -> bool:
    """The tone this controller cancelled has stopped: its anti-tone has faded away."""
    return controller.state == "track" and abs(controller.knob) < 0.15 * controller.solved_amplitude


def watch(phone, controllers, frequencies, new_controller, apply_command, args, started, expected) -> dict:
    """Keep cancelling while listening, in the background, for tones that appear.

    `expected` are test tones switched on at `started`, so their lock time can be reported.
    """

    def listen() -> list[dict]:
        return find_tones(*phone.record("watch", args.listen_sec), max_tones=args.max_tones,
                          min_prominence_db=args.min_prominence_db)

    result: dict = {"steps": [], "added": [], "locked_after_sec": {}}
    with ThreadPoolExecutor(max_workers=1) as pool:
        job = None
        while time.monotonic() - started < args.watch_sec:
            job = job or pool.submit(listen)
            offset = time.monotonic() - started
            steps = control_tones(controllers, phone.tone_bank, apply_command, margin_sec=args.margin_sec,
                                  duration_sec=args.watch_sec - offset, stop=job.done)
            if not controllers:
                time.sleep(0.5)
            for entry in steps:
                entry["t"] += offset
                for f, tone in zip(frequencies, entry.get("tones") or []):
                    for wanted in expected:
                        if abs(f - wanted) < 2.0 and (tone["reduction_db"] or 0.0) >= 15.0 \
                                and wanted not in result["locked_after_sec"]:
                            result["locked_after_sec"][wanted] = entry["t"]
                            print(f"{wanted:.0f} Hz 15 dB down {entry['t']:.1f} s after it started", flush=True)
            result["steps"] += steps
            if not job.done():
                continue
            found, job = job.result(), None
            # A tone that has a controller is never new, even if it had stopped: if it
            # returns, that controller still knows the speaker path and picks it up.
            fresh = new_tones(found, frequencies, args.max_tones + sum(map(is_gone, controllers)))
            gone = [i for i, c in enumerate(controllers) if is_gone(c)]
            for f in fresh:
                print(f"new tone at {f:.2f} Hz, {time.monotonic() - started:.1f} s in", flush=True)
                if gone and len(frequencies) >= args.max_tones:
                    i = gone.pop(0)
                    frequencies[i], controllers[i] = f, new_controller(f)
                else:
                    frequencies.append(f)
                    controllers.append(new_controller(f))
                result["added"].append(f)
            if fresh:
                phone.listen_for(frequencies)
    return result


def calibrate(phone, anti: ToneSet, *, amplitude: float = 0.01, settle_sec: float = 0.8,
              readings_per_side: int = 3) -> PathModel:
    """Measure the anti speaker's path at many frequencies, eight at a time.

    Each is played in both phases, so a steady noise already in the room cancels out.
    """
    grid = calibration_frequencies()
    batches = [grid[i::len(grid) // 8 + 1] for i in range(len(grid) // 8 + 1)]

    def reading(frequencies, after_sec=None):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            bank = phone.tone_bank()
            if bank and [t["target_frequency_hz"] for t in bank["tones"]] == frequencies:
                start = bank["window_start_sample"] / bank["window_sample_rate_hz"]
                if after_sec is None or start >= after_sec:
                    return bank, start
            time.sleep(0.03)
        raise RuntimeError("no calibration reading from the phone")

    def measure(frequencies):
        phone.listen_for(frequencies)
        for i in range(anti.count):
            anti.set(i, 0.0, 0.0)
        sides = []
        for i, f in enumerate(frequencies):
            anti.align(i, f)
        for sign_phase in (0.0, math.pi):
            for i, f in enumerate(frequencies):
                anti.set(i, f, amplitude, sign_phase)
            bank, start = reading(frequencies)
            start = reading(frequencies, start + bank["window_sec"] + settle_sec)[1]
            seen = []
            for _ in range(readings_per_side):
                bank, start = reading(frequencies, start + 0.1 if seen else start)
                seen.append([10 ** (t["magnitude_dbfs"] / 20) * cmath.exp(1j * math.radians(t["reference_phase_deg"]))
                             for t in bank["tones"]])
            sides.append((np.mean(seen, axis=0), start + bank["window_sec"] / 2, bank["sample_clock_id"]))
        (plus, t1, clock), (minus, t2, clock2) = sides
        if clock != clock2:
            raise RuntimeError("the phone microphone restarted during calibration")
        return (plus - minus) / (2 * amplitude), (t1 + t2) / 2, clock

    # Line the player's clock up with the phone's, to within the audio delay.
    phone.listen_for(batches[0])
    bank, start = reading(batches[0])
    anti.origin_sec += start + bank["window_sec"] - anti.clock_sec()
    frequencies, paths, times, clocks = [], [], [], set()
    for batch in batches:
        values, at, clock = measure(batch)
        frequencies += batch
        paths += list(values)
        times += [at] * len(batch)
        clocks.add(clock)
    again, later, clock = measure(batches[0])
    clocks.add(clock)
    if len(clocks) != 1:
        raise RuntimeError("the phone microphone restarted during calibration")
    # How far the first batch has turned since tells how fast the two clocks drift apart.
    f = np.array(batches[0])
    turned = np.angle(again * np.conj(paths[: len(f)]))
    weight = np.abs(again) * f
    drift = float(np.sum(weight * turned / f) / np.sum(weight) / (2 * math.pi * (later - times[0])))
    for i in range(anti.count):
        anti.set(i, 0.0, 0.0)
    return PathModel(frequencies, paths, times, drift, clocks.pop())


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
    parser.add_argument("--mode", choices=("probe", "reuse"), default="probe",
                        help="probe: test each tone as it is found. reuse: measure the speaker path once "
                             "at the start, then cancel new tones without probing (nothing may move)")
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
    parser.add_argument("--replace", action="store_true", help="stop the first test tones when --add-tones start")
    parser.add_argument("--no-check", action="store_true", help="skip the anti-noise on/off/on recordings")
    parser.add_argument("--add-tones", default="", help="test tones that start during --watch-sec, as freq:amplitude")
    parser.add_argument("--margin-sec", type=float, default=0.5, help="reading age plus output delay")
    parser.add_argument("--listen-sec", type=float, default=2.0, help="recording used to find the tones")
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
    anti = ToneSet(48_000, max(args.max_tones, 8))
    model = None
    anti_stream = sd.OutputStream(device=anti_index, channels=2, samplerate=48_000, dtype="float32", callback=anti)
    try:
        anti_stream.start()
        if args.mode == "reuse":
            print("measuring the speaker path...", flush=True)
            started = time.monotonic()
            model = calibrate(phone, anti)
            report["calibration"] = {"sec": time.monotonic() - started, "coherence": model.coherence,
                                     "clock_drift": model.drift, "delay_sec": model.delay_sec,
                                     "frequencies": model.frequencies.tolist(),
                                     "paths": [[z.real, z.imag] for z in model.flat]}
            print("measured in {sec:.0f} s: fit {coherence:.2f}, clock drift {0:.1f} ppm".format(
                model.drift * 1e6, **report["calibration"]), flush=True)
        if source_stream:
            source_stream.start()
        phone.listen_for([])
        time.sleep(0.5)
        began = time.monotonic()
        audio, rate = phone.record("listen", args.listen_sec)
        found = find_tones(audio, rate, max_tones=args.max_tones, min_prominence_db=args.min_prominence_db)
        report["found"] = found
        for tone in found:
            print("found {frequency_hz:8.2f} Hz  {magnitude_dbfs:6.1f} dBFS  {prominence_db:4.0f} dB above surroundings".format(**tone))
        if not found and args.watch_sec <= 0:
            raise SystemExit("no steady tone to cancel")
        frequencies = [tone["frequency_hz"] for tone in found]
        timing = {"margin_sec": args.margin_sec}
        phone.listen_for(frequencies)

        def new_controller(frequency_hz: float) -> PhasorController:
            config = PhasorConfig(probe_amplitude=args.probe_amplitude, max_amplitude=args.max_anti_amplitude,
                                  baseline_windows=3 if model else 6, recalibrate_after=6)
            return PhasorController(config, model.for_tone(frequency_hz) if model else None)

        controllers = [new_controller(f) for f in frequencies]

        def apply_command(i: int, command) -> None:
            frequency = frequencies[i] + command.frequency_offset_hz
            if model and command.amplitude > 0 and anti.tones[i][1] == 0:
                anti.align(i, frequency)
            anti.set(i, frequency, command.amplitude, command.phase_rad)

        listened = time.monotonic() - began
        report["solve"] = control_tones(controllers, phone.tone_bank, apply_command, duration_sec=args.solve_sec, **timing)
        report["listen_sec"] = listened
        report["quiet_after_sec"] = locked_after(report["solve"], len(frequencies))
        if report["quiet_after_sec"] is None:
            print("not every tone reached 15 dB")
        else:
            report["quiet_after_sec"] += listened
            print(f"listened {listened:.1f} s, every tone 15 dB down after {report['quiet_after_sec']:.1f} s")
        held = list(anti.tones)[: len(frequencies)]
        checks = {}
        off = None
        if not args.no_check and frequencies:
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
            if off:
                drops = [o - c for o, c in zip(off["tone_dbfs"], report["after_hold"]["tone_dbfs"])]
                print("after hold: " + ", ".join(f"{f:.0f} Hz {d:.1f} dB" for f, d in zip(frequencies, drops))
                      + f" | 50-2000 Hz {off['band_dbfs'] - report['after_hold']['band_dbfs']:.1f} dB")
        if args.change_gain is not None and source_stream:
            change_source(player, args.change_gain, args.change_shift_ms / 1000.0)
            report["recover"] = control_tones(
                controllers, phone.tone_bank, apply_command, duration_sec=args.recover_sec, **timing)
        if args.watch_sec > 0:
            added = parse_tones(args.add_tones)
            started = time.monotonic()
            if added and isinstance(player, ToneSet):
                offset = len(parse_tones(args.source_tones))
                if args.replace:
                    for i, (f, _) in enumerate(parse_tones(args.source_tones)):
                        player.set(i, f, 0.0, 0.0)
                for i, (f, a) in enumerate(added):
                    player.set(offset + i, f, a, i * 2.0)
            report["watch"] = watch(phone, controllers, frequencies, new_controller, apply_command,
                                    args, started, [f for f, _ in added])
    finally:
        anti_stream.stop()
        anti_stream.close()
        if source_stream:
            source_stream.stop()
            source_stream.close()
        run_dir = args.run_root / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "report.json").write_text(json.dumps(report, indent=2))
        print("report:", run_dir / "report.json")


if __name__ == "__main__":
    main()
