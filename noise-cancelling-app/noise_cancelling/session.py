"""One cancelling session, from listening to the report. Start reading here.

The noise is not described to the program: it records a few seconds, picks out the tones
and cancels those. For testing, a noise can be played on a second speaker with
--source-tones or --source-wav. Without either, whatever is in the room is the noise.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from noise_cancelling.check.levels import analyse, locked_after
from noise_cancelling.check.on_off import print_reduction, record_on_off_on
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.options import parse_args
from noise_cancelling.phone.client import Phone
from noise_cancelling.play.devices import open_output, resolve_output_device
from noise_cancelling.play.players import ToneSet
from noise_cancelling.play.test_noise import TestNoise, change_source
from noise_cancelling.solve.calibrate import calibrate
from noise_cancelling.solve.path_model import PathModel
from noise_cancelling.track.anti_tones import AntiTones
from noise_cancelling.track.follow import control_tones
from noise_cancelling.track.watch import watch

ANTI_SAMPLE_RATE = 48_000


def cancel_noise(args, phone: Phone, anti: ToneSet, noise: TestNoise | None, report: dict) -> None:
    model = measure_speaker_path(phone, anti, report) if args.mode == "reuse" else None
    if noise:
        noise.stream.start()
    anti_tones = AntiTones(anti, model, probe_amplitude=args.probe_amplitude, max_amplitude=args.max_anti_amplitude)

    listened = listen_for_tones(args, phone, anti_tones, report)
    cancel_the_tones(args, phone, anti_tones, listened, report)
    off = prove_the_reduction(args, phone, anti_tones, report)
    hold(args, phone, anti_tones, off, report)
    if args.change_gain is not None and noise:
        recover_from_a_change(args, phone, anti_tones, noise, report)
    if args.watch_sec > 0:
        keep_watching(args, phone, anti_tones, noise, report)


def measure_speaker_path(phone: Phone, anti: ToneSet, report: dict) -> PathModel:
    print("measuring the speaker path...", flush=True)
    started = time.monotonic()
    model = calibrate(phone, anti)
    report["calibration"] = {"sec": time.monotonic() - started, "coherence": model.coherence,
                             "clock_drift": model.drift, "delay_sec": model.delay_sec,
                             "frequencies": model.frequencies.tolist(),
                             "paths": [[z.real, z.imag] for z in model.flat]}
    print("measured in {sec:.0f} s: fit {coherence:.2f}, clock drift {0:.1f} ppm".format(
        model.drift * 1e6, **report["calibration"]), flush=True)
    return model


def listen_for_tones(args, phone: Phone, anti_tones: AntiTones, report: dict) -> float:
    """Find the tones and give each a controller. Return the seconds it took."""
    phone.listen_for([])
    time.sleep(0.5)
    began = time.monotonic()
    audio, rate = phone.record("listen", args.listen_sec)
    found = find_tones(audio, rate, max_tones=args.max_tones, min_prominence_db=args.min_prominence_db)
    report["found"] = found
    for tone in found:
        print("found {frequency_hz:8.2f} Hz  {magnitude_dbfs:6.1f} dBFS  {prominence_db:4.0f} dB above "
              "surroundings".format(**tone))
    if not found and args.watch_sec <= 0:
        raise SystemExit("no steady tone to cancel")
    for tone in found:
        anti_tones.add(tone["frequency_hz"])
    phone.listen_for(anti_tones.frequencies)
    return time.monotonic() - began


def cancel_the_tones(args, phone: Phone, anti_tones: AntiTones, listened: float, report: dict) -> None:
    report["solve"] = _follow(args, phone, anti_tones, args.solve_sec)
    report["listen_sec"] = listened
    quiet_after = locked_after(report["solve"], len(anti_tones.frequencies))
    if quiet_after is None:
        report["quiet_after_sec"] = None
        print("not every tone reached 15 dB")
        return
    report["quiet_after_sec"] = quiet_after + listened
    print(f"listened {listened:.1f} s, every tone 15 dB down after {report['quiet_after_sec']:.1f} s")


def prove_the_reduction(args, phone: Phone, anti_tones: AntiTones, report: dict) -> dict | None:
    """Return the reading with the anti-tones off, to compare later readings with."""
    if args.no_check or not anti_tones.frequencies:
        return None
    report["check"] = record_on_off_on(phone, anti_tones, args.capture_sec)
    return report["check"]["off"]


def hold(args, phone: Phone, anti_tones: AntiTones, off: dict | None, report: dict) -> None:
    if args.hold_sec <= 0:
        return
    report["hold"] = _follow(args, phone, anti_tones, args.hold_sec)
    report["after_hold"] = analyse(*phone.record("after_hold", args.capture_sec), anti_tones.frequencies)
    if off:
        print_reduction("after hold", off, report["after_hold"], anti_tones.frequencies)


def recover_from_a_change(args, phone: Phone, anti_tones: AntiTones, noise: TestNoise, report: dict) -> None:
    change_source(noise.player, args.change_gain, args.change_shift_ms / 1000.0)
    report["recover"] = _follow(args, phone, anti_tones, args.recover_sec)


def keep_watching(args, phone: Phone, anti_tones: AntiTones, noise: TestNoise | None, report: dict) -> None:
    started = time.monotonic()
    expected = noise.add_later_tones() if noise else []
    report["watch"] = watch(phone, anti_tones, args, started, expected)


def main(argv: list[str] | None = None) -> None:
    """Set up the speakers, run a session, and always leave a report."""
    args = parse_args(argv)
    phone = Phone(args.server_url, args.server_root)
    anti_device, _ = resolve_output_device(args.anti_output_device, role="anti")
    noise = TestNoise(args, anti_device) if args.source_tones or args.source_wav else None
    anti = ToneSet(ANTI_SAMPLE_RATE, max(args.max_tones, 8))
    anti_stream = open_output(anti_device, ANTI_SAMPLE_RATE, anti)

    report: dict = {"config": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}}
    try:
        anti_stream.start()
        cancel_noise(args, phone, anti, noise, report)
    finally:
        for stream in [anti_stream, *([noise.stream] if noise else [])]:
            stream.stop()
            stream.close()
        _write_report(args.run_root, report)


def _follow(args, phone: Phone, anti_tones: AntiTones, duration_sec: float) -> list[dict]:
    return control_tones(anti_tones.controllers, phone.tone_bank, anti_tones.apply,
                         duration_sec=duration_sec, margin_sec=args.margin_sec)


def _write_report(run_root: Path, report: dict) -> None:
    run_dir = run_root / datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "report.json").write_text(json.dumps(report, indent=2))
    print("report:", run_dir / "report.json")
