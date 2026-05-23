#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    PhoneNoiseLabMeasurementConfig,
    build_stop_command,
    guess_public_base_url,
    render_phone_noise_lab_summary_svg,
    summarize_phone_noise_windows,
    write_json,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run a phone-noise measurement-only benchmark")
    p.add_argument("--input-device", type=int, required=True)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument("--frequency-hz", type=float, default=120.0)
    p.add_argument("--tone-amplitude", type=float, default=0.2)
    p.add_argument("--pre-tone-sec", type=float, default=1.5)
    p.add_argument("--tone-sec", type=float, default=6.0)
    p.add_argument("--post-tone-sec", type=float, default=0.75)
    p.add_argument("--server-host", default="0.0.0.0")
    p.add_argument("--server-port", type=int, default=8765)
    p.add_argument(
        "--public-base-url",
        default=None,
        help="URL the phone app should use to reach the Mac server, e.g. http://192.168.10.154:8765 or http://127.0.0.1:8765 with adb reverse",
    )
    p.add_argument("--output-dir", default="runs/phone_noise_lab")
    return p.parse_args()


def start_server(run_dir: Path, host: str, port: int, public_base_url: str) -> subprocess.Popen[str]:
    script = Path(__file__).resolve().with_name("phone_noise_lab_server.py")
    cmd = [
        sys.executable,
        str(script),
        "--run-dir",
        str(run_dir),
        "--host",
        host,
        "--port",
        str(port),
        "--public-base-url",
        public_base_url,
    ]
    return subprocess.Popen(cmd, text=True)


def wait_for_health(server_url: str, timeout_sec: float = 15.0) -> None:
    deadline = time.time() + float(timeout_sec)
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{server_url}/api/health", timeout=2.0) as response:
                if response.status == 200:
                    return
        except Exception as exc:  # pragma: no cover - transient startup path
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"phone noise lab server did not become ready: {last_error}")


def post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10.0) as response:
        return json.loads(response.read().decode("utf-8"))


def load_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    entries: list[dict[str, object]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            raw = line.strip()
            if raw:
                entries.append(json.loads(raw))
    return entries


def main() -> int:
    args = parse_args()
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    run_dir = output_root / time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    run_dir.mkdir(parents=True, exist_ok=True)

    cfg = PhoneNoiseLabMeasurementConfig(
        sample_rate=args.sample_rate,
        input_device=args.input_device,
        frequency_hz=args.frequency_hz,
        tone_amplitude=args.tone_amplitude,
        pre_tone_sec=args.pre_tone_sec,
        tone_sec=args.tone_sec,
        post_tone_sec=args.post_tone_sec,
    )
    public_base_url = args.public_base_url or guess_public_base_url(args.server_port, args.server_host)
    server = start_server(run_dir, args.server_host, args.server_port, public_base_url)
    server_url = f"http://127.0.0.1:{args.server_port}"
    try:
        print(f"Phone URL: {public_base_url}")
        wait_for_health(server_url)
        write_json(run_dir / "config.json", asdict(cfg))

        total_sec = cfg.pre_tone_sec + cfg.tone_sec + cfg.post_tone_sec
        total_samples = max(1, int(round(total_sec * cfg.sample_rate)))
        pre_samples = max(1, int(round(cfg.pre_tone_sec * cfg.sample_rate)))
        tone_samples = max(1, int(round(cfg.tone_sec * cfg.sample_rate)))
        post_samples = max(1, total_samples - pre_samples - tone_samples)

        mic = sd.rec(
            total_samples,
            samplerate=cfg.sample_rate,
            channels=1,
            dtype="float32",
            device=cfg.input_device,
        ).reshape(-1)

        time.sleep(max(0.0, float(cfg.pre_tone_sec)))
        play_response = post_json(
            f"{server_url}/api/command",
            {
                "kind": "play_tone",
                "frequency_hz": cfg.frequency_hz,
                "amplitude": cfg.tone_amplitude,
                "duration_sec": cfg.tone_sec,
                "sample_rate": cfg.sample_rate,
            },
        )
        phone_command = play_response["command"]
        time.sleep(max(0.0, float(cfg.tone_sec)))
        stop_response = post_json(f"{server_url}/api/command", build_stop_command())
        sd.wait()

        wavfile.write(run_dir / "mic_recording.wav", cfg.sample_rate, mic.astype(np.float32))

        summary = summarize_phone_noise_windows(
            mic,
            sample_rate=cfg.sample_rate,
            frequency_hz=cfg.frequency_hz,
            pre_samples=pre_samples,
            tone_samples=tone_samples,
            post_samples=post_samples,
        )

        command_log_file = run_dir / "phone_command_log.jsonl"
        command_log_entries = load_jsonl(command_log_file)
        report = {
            "config": asdict(cfg),
            "timing": {
                "pre_tone_sec": float(cfg.pre_tone_sec),
                "tone_sec": float(cfg.tone_sec),
                "post_tone_sec": float(cfg.post_tone_sec),
                "pre_tone_samples": int(pre_samples),
                "tone_samples": int(tone_samples),
                "post_tone_samples": int(post_samples),
                "total_samples": int(total_samples),
            },
            "server_url": server_url,
            "public_base_url": public_base_url,
            "phone_command": phone_command,
            "stop_command": stop_response["command"],
            "phone_command_log_file": command_log_file.name,
            "phone_command_log_entries": len(command_log_entries),
            "mic_recording_file": "mic_recording.wav",
            "tone_audio_file": phone_command.get("audio_file"),
            "tone_audio_url": phone_command.get("audio_url"),
            "summary": summary,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "report_file": "report.json",
            "summary_svg": "phone_noise_lab_summary.svg",
            "config_file": "config.json",
        }
        svg_path = render_phone_noise_lab_summary_svg(report, run_dir)
        if svg_path is not None:
            report["summary_svg"] = svg_path.name
        manifest = {
            "created_utc": report["created_utc"],
            "run_dir": str(run_dir),
            "server_url": server_url,
            "public_base_url": public_base_url,
            "commands": {
                "play_tone": phone_command,
                "stop": stop_response["command"],
            },
            "artifacts": {
                "config": "config.json",
                "phone_command_log": command_log_file.name,
                "mic_recording": "mic_recording.wav",
                "report": "report.json",
                "summary_svg": report["summary_svg"],
            },
        }
        write_json(run_dir / "run_manifest.json", manifest)
        report["manifest_file"] = "run_manifest.json"
        write_json(run_dir / "report.json", report)
        print(json.dumps(report, indent=2))
        print(f"saved artifacts in {run_dir}")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    raise SystemExit(main())
