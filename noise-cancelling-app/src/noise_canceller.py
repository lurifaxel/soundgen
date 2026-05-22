#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io import wavfile

from anc_profiles import choose_controller_profile


@dataclass
class RunConfig:
    sample_rate: int = 48000
    block_size: int = 256
    duration_sec: float = 8.0
    frequency_hz: float = 120.0
    tone_amplitude: float = 0.15
    anti_amplitude: float = 0.12
    anti_phase_deg: float = 180.0
    input_device: int | None = None
    output_device: int | None = None
    settle_seconds: float = 1.5
    lms_enabled: bool = True
    lms_mu: float = 0.0008
    lms_secondary_delay_samples: int = 22
    realtime_filter_len: int = 256
    realtime_leak: float = 1e-5
    realtime_output_limit: float = 0.4
    realtime_profile_analysis_sec: float = 0.5


def list_devices() -> None:
    devices = sd.query_devices()
    for i, device in enumerate(devices):
        print(
            f"[{i:02d}] {device['name']} "
            f"(in={device['max_input_channels']}, out={device['max_output_channels']}, "
            f"default_sr={int(device['default_samplerate'])})"
        )


def measure_roundtrip_latency(cfg: RunConfig) -> dict[str, float]:
    n = int(cfg.sample_rate * 1.2)
    out = np.zeros(n, dtype=np.float32)
    pulse_len = max(10, int(cfg.sample_rate * 0.002))
    pulse_start = int(cfg.sample_rate * 0.2)
    out[pulse_start : pulse_start + pulse_len] = 0.8

    rec = sd.playrec(
        out,
        samplerate=cfg.sample_rate,
        channels=1,
        dtype="float32",
        input_mapping=[1],
        output_mapping=[1],
        device=(cfg.input_device, cfg.output_device),
    ).reshape(-1)
    sd.wait()

    abs_rec = np.abs(rec)
    threshold = max(0.05, float(abs_rec.max()) * 0.35)
    hit_indices = np.where(abs_rec > threshold)[0]
    if hit_indices.size == 0:
        return {"samples": -1, "ms": -1.0, "detected": 0.0}

    arrival = int(hit_indices[0])
    latency_samples = max(0, arrival - pulse_start)
    return {
        "samples": float(latency_samples),
        "ms": 1000.0 * latency_samples / cfg.sample_rate,
        "detected": float(abs_rec[arrival]),
    }


def rms_db(signal: np.ndarray) -> float:
    rms = np.sqrt(np.mean(np.square(signal), dtype=np.float64) + 1e-12)
    return float(20.0 * np.log10(rms + 1e-12))


def analyze_band(signal: np.ndarray, sr: int, f0: float) -> dict[str, float]:
    window = np.hanning(len(signal))
    spectrum = np.fft.rfft(signal * window)
    freqs = np.fft.rfftfreq(len(signal), d=1.0 / sr)
    idx = int(np.argmin(np.abs(freqs - f0)))
    mag = np.abs(spectrum[idx])
    db = 20.0 * np.log10(mag + 1e-12)
    return {"tone_bin_hz": float(freqs[idx]), "tone_mag_db": float(db), "wideband_rms_db": rms_db(signal)}


def run_cancellation(cfg: RunConfig, run_dir: Path) -> dict:
    total_samples = int(cfg.duration_sec * cfg.sample_rate)
    rec = np.zeros(total_samples, dtype=np.float32)
    out = np.zeros(total_samples, dtype=np.float32)
    t = np.arange(total_samples, dtype=np.float64) / cfg.sample_rate
    primary_tone = (cfg.tone_amplitude * np.sin(2 * np.pi * cfg.frequency_hz * t)).astype(np.float32)

    phase_rad = math.radians(cfg.anti_phase_deg)
    tone_sin = np.sin(2 * np.pi * cfg.frequency_hz * t + phase_rad).astype(np.float32)
    tone_cos = np.cos(2 * np.pi * cfg.frequency_hz * t + phase_rad).astype(np.float32)

    w_sin = cfg.anti_amplitude
    w_cos = 0.0

    state = {"idx": 0}

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal w_sin, w_cos
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = i0 + frames
        if i1 > total_samples:
            frames = total_samples - i0
            i1 = total_samples

        y = primary_tone[i0:i1] + (w_sin * tone_sin[i0:i1] + w_cos * tone_cos[i0:i1])
        out[i0:i1] = y
        outdata[:frames, 0] = y
        if frames < len(outdata):
            outdata[frames:, 0] = 0.0

        x = indata[:frames, 0].copy()
        rec[i0:i1] = x

        if cfg.lms_enabled and i0 > int(cfg.settle_seconds * cfg.sample_rate):
            xs = tone_sin[i0:i1]
            xc = tone_cos[i0:i1]
            pwr = float(np.dot(xs, xs) + np.dot(xc, xc) + 1e-9)
            grad_s = float(np.dot(x, xs))
            grad_c = float(np.dot(x, xc))
            step = cfg.lms_mu / pwr
            w_sin -= step * grad_s
            w_cos -= step * grad_c

        state["idx"] += frames
        if state["idx"] >= total_samples:
            raise sd.CallbackStop

    with sd.Stream(
        samplerate=cfg.sample_rate,
        blocksize=cfg.block_size,
        dtype="float32",
        channels=(1, 1),
        device=(cfg.input_device, cfg.output_device),
        callback=callback,
    ):
        while state["idx"] < total_samples:
            time.sleep(0.05)

    settle_n = int(cfg.settle_seconds * cfg.sample_rate)
    before = rec[:settle_n]
    after = rec[settle_n:]
    before_stats = analyze_band(before, cfg.sample_rate, cfg.frequency_hz)
    after_stats = analyze_band(after, cfg.sample_rate, cfg.frequency_hz)
    reduction_db = before_stats["tone_mag_db"] - after_stats["tone_mag_db"]

    wavfile.write(run_dir / "mic_recording.wav", cfg.sample_rate, rec)
    wavfile.write(run_dir / "speaker_output.wav", cfg.sample_rate, out)

    return {
        "before": before_stats,
        "after": after_stats,
        "estimated_reduction_db": float(reduction_db),
        "final_weights": {"sin": float(w_sin), "cos": float(w_cos)},
    }


def run_realtime_cancellation(cfg: RunConfig, run_dir: Path) -> dict:
    """Broadband realtime cancellation attempt (single mic + single speaker).

    This uses a simple adaptive FIR (NLMS) that maps recent mic samples into
    anti-noise output. It is a POC helper, not production-grade ANC.
    """
    total_samples = int(cfg.duration_sec * cfg.sample_rate)
    analysis_samples = max(int(cfg.realtime_profile_analysis_sec * cfg.sample_rate), cfg.block_size * 4)

    analysis = sd.rec(
        analysis_samples,
        samplerate=cfg.sample_rate,
        channels=1,
        dtype="float32",
        device=cfg.input_device,
    ).reshape(-1)
    sd.wait()
    features, profile = choose_controller_profile(analysis, cfg.sample_rate)

    filter_len = int(max(cfg.realtime_filter_len, profile.filter_len))
    mu = float(profile.step_size)
    leak = float(profile.leak)
    out_limit = float(profile.output_limit if profile.output_limit > 0 else cfg.realtime_output_limit)

    mic_log = np.zeros(total_samples, dtype=np.float32)
    out_log = np.zeros(total_samples, dtype=np.float32)
    weights = np.zeros(filter_len, dtype=np.float32)
    x_hist = np.zeros(filter_len - 1, dtype=np.float32)
    state = {"idx": 0}

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal x_hist, weights
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = min(i0 + frames, total_samples)
        n = i1 - i0
        if n <= 0:
            raise sd.CallbackStop

        x = indata[:n, 0].astype(np.float32)
        mic_log[i0:i1] = x

        x_full = np.concatenate([x_hist, x]).astype(np.float32)
        y = np.zeros(n, dtype=np.float32)
        e = np.zeros(n, dtype=np.float32)
        eps = 1e-8

        for k in range(n):
            x_vec = x_full[k : k + filter_len][::-1]
            yk = float(np.dot(weights, x_vec))
            yk = float(np.clip(yk, -out_limit, out_limit))
            ek = x[k] + yk
            norm = float(np.dot(x_vec, x_vec) + eps)
            weights = (1.0 - leak) * weights - (mu / norm) * ek * x_vec
            y[k] = yk
            e[k] = ek

        out_log[i0:i1] = y
        outdata[:n, 0] = y
        if n < len(outdata):
            outdata[n:, 0] = 0.0

        x_hist = x_full[-(filter_len - 1) :].copy()
        state["idx"] += n
        if state["idx"] >= total_samples:
            raise sd.CallbackStop

    with sd.Stream(
        samplerate=cfg.sample_rate,
        blocksize=cfg.block_size,
        dtype="float32",
        channels=(1, 1),
        device=(cfg.input_device, cfg.output_device),
        callback=callback,
    ):
        while state["idx"] < total_samples:
            time.sleep(0.05)

    before_n = max(cfg.block_size * 8, int(cfg.settle_seconds * cfg.sample_rate))
    before_n = min(before_n, total_samples // 2)
    before = mic_log[:before_n]
    after = mic_log[before_n:]

    before_db = rms_db(before)
    after_db = rms_db(after)
    wavfile.write(run_dir / "realtime_mic.wav", cfg.sample_rate, mic_log)
    wavfile.write(run_dir / "realtime_speaker.wav", cfg.sample_rate, out_log)

    return {
        "mode": "realtime_broadband_nlms",
        "detected_regime": profile.regime,
        "signal_features": {
            "spectral_flatness": features.spectral_flatness,
            "low_band_ratio": features.low_band_ratio,
            "crest_factor": features.crest_factor,
            "zero_crossing_rate": features.zero_crossing_rate,
            "energy_cv": features.energy_cv,
        },
        "before_rms_db": float(before_db),
        "after_rms_db": float(after_db),
        "estimated_reduction_db": float(before_db - after_db),
        "filter_len": filter_len,
        "final_weight_rms": float(np.sqrt(np.mean(np.square(weights)) + 1e-12)),
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Noise cancellation POC CLI")
    p.add_argument("--list-devices", action="store_true")
    p.add_argument("--input-device", type=int)
    p.add_argument("--output-device", type=int)
    p.add_argument("--duration", type=float, default=8.0)
    p.add_argument("--freq", type=float, default=120.0)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument("--anti-phase", type=float, default=180.0)
    p.add_argument("--anti-amp", type=float, default=0.12)
    p.add_argument("--tone-amp", type=float, default=0.15)
    p.add_argument("--disable-lms", action="store_true")
    p.add_argument("--output-dir", default="runs")
    p.add_argument("--mode", choices=("tone", "realtime"), default="tone")
    p.add_argument("--realtime-filter-len", type=int, default=256)
    p.add_argument("--realtime-leak", type=float, default=1e-5)
    p.add_argument("--realtime-output-limit", type=float, default=0.4)
    p.add_argument("--realtime-profile-analysis-sec", type=float, default=0.5)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.list_devices:
        list_devices()
        return

    cfg = RunConfig(
        sample_rate=args.sample_rate,
        duration_sec=args.duration,
        frequency_hz=args.freq,
        anti_phase_deg=args.anti_phase,
        anti_amplitude=args.anti_amp,
        tone_amplitude=args.tone_amp,
        input_device=args.input_device,
        output_device=args.output_device,
        lms_enabled=not args.disable_lms,
        realtime_filter_len=args.realtime_filter_len,
        realtime_leak=args.realtime_leak,
        realtime_output_limit=args.realtime_output_limit,
        realtime_profile_analysis_sec=args.realtime_profile_analysis_sec,
    )

    run_dir = Path(args.output_dir) / time.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)

    latency = measure_roundtrip_latency(cfg)
    result = run_cancellation(cfg, run_dir) if args.mode == "tone" else run_realtime_cancellation(cfg, run_dir)
    report = {
        "config": asdict(cfg),
        "latency": latency,
        "report": result,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    with open(run_dir / "report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    print(f"saved artifacts in {run_dir}")


if __name__ == "__main__":
    main()
