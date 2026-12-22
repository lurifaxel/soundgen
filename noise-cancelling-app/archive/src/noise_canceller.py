#!/usr/bin/env python3
from __future__ import annotations

import argparse
import io
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from xml.sax.saxutils import escape
import urllib.error
import urllib.request

import numpy as np
import sounddevice as sd
from scipy.io import wavfile
from scipy.signal import fftconvolve

try:
    from .anc_profiles import choose_controller_profile
    from .adaptive_controller import AdaptiveConfig, AdaptiveNLMSController
    from .padasip_controller import PadasipConfig, PadasipController
except ImportError:  # pragma: no cover - keeps direct script execution working
    from anc_profiles import choose_controller_profile
    from adaptive_controller import AdaptiveConfig, AdaptiveNLMSController
    from padasip_controller import PadasipConfig, PadasipController


@dataclass
class RunConfig:
    sample_rate: int = 48000
    block_size: int = 256
    duration_sec: float = 8.0
    frequency_hz: float = 120.0
    tone_lock_analysis_sec: float = 0.75
    tone_lock_min_hz: float = 60.0
    tone_lock_max_hz: float = 3000.0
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
    realtime_profile_refresh_sec: float = 3.0
    realtime_delay_max_samples: int = 64
    realtime_algorithm: str = "builtin"
    reference_channel: int | None = None
    error_channel: int = 0
    realtime_hybrid_mix: float = 0.8
    tone_online_tune: bool = False
    tone_online_mu: float = 0.35
    tone_online_window_sec: float = 0.5
    tone_online_trace_sec: float = 0.25
    tone_anti_gate_start_sec: float = 0.0
    tone_anti_gate_period_sec: float = 0.0
    secondary_path_ir_path: str | None = None
    tone_path_aware: bool = False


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


def fetch_json(url: str, timeout_sec: float = 5.0) -> dict[str, object]:
    with urllib.request.urlopen(url, timeout=float(timeout_sec)) as response:
        return json.loads(response.read().decode("utf-8"))


def wait_for_phone_tone_reference(
    phone_server_url: str,
    *,
    timeout_sec: float = 30.0,
    poll_sec: float = 0.25,
) -> tuple[np.ndarray, dict[str, object], dict[str, object]]:
    deadline = time.time() + float(timeout_sec)
    last_state: dict[str, object] = {}
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            state = fetch_json(f"{phone_server_url.rstrip('/')}/api/state", timeout_sec=5.0)
            last_state = state
            current = state.get("current_command", {})
            if isinstance(current, dict) and str(current.get("kind", "")).lower() == "play_tone":
                audio_url = str(current.get("audio_url", "")).strip()
                if not audio_url:
                    raise RuntimeError("play_tone command is missing audio_url")
                with urllib.request.urlopen(audio_url, timeout=10.0) as response:
                    data = response.read()
                read_sr, ref = wavfile.read(io.BytesIO(data))
                return np.asarray(ref, dtype=np.float32).reshape(-1), current, state
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, json.JSONDecodeError) as err:
            last_error = err
        except Exception as err:
            last_error = err
        time.sleep(float(poll_sec))
    raise TimeoutError(
        f"timed out waiting for play_tone command from {phone_server_url}; "
        f"last state: {last_state}; last error: {last_error}"
    )


def estimate_dominant_tone_frequency(
    signal: np.ndarray,
    sample_rate: int,
    *,
    min_hz: float = 60.0,
    max_hz: float = 3000.0,
) -> dict[str, float]:
    x = np.asarray(signal, dtype=np.float32).reshape(-1)
    if x.size == 0:
        return {
            "frequency_hz": float(min_hz),
            "confidence": 0.0,
            "peak_mag_db": float("-inf"),
            "peak_bin_hz": float(min_hz),
        }

    centered = x - float(np.mean(x))
    window = np.hanning(len(centered)).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(centered * window)).astype(np.float64)
    freqs = np.fft.rfftfreq(len(centered), d=1.0 / sample_rate)

    band_mask = (freqs >= float(min_hz)) & (freqs <= float(max_hz))
    if not np.any(band_mask):
        band_mask = np.ones_like(freqs, dtype=bool)

    band_indices = np.flatnonzero(band_mask)
    band_spectrum = spectrum[band_mask]
    peak_rel = int(np.argmax(band_spectrum))
    peak_idx = int(band_indices[peak_rel])
    peak_bin_hz = float(freqs[peak_idx])
    peak_freq = peak_bin_hz

    if 0 < peak_idx < spectrum.size - 1:
        left = float(spectrum[peak_idx - 1])
        mid = float(spectrum[peak_idx])
        right = float(spectrum[peak_idx + 1])
        denom = left - 2.0 * mid + right
        if abs(denom) > 1e-12:
            bin_hz = float(freqs[1] - freqs[0]) if freqs.size > 1 else 0.0
            peak_freq = peak_bin_hz + 0.5 * (left - right) / denom * bin_hz

    peak_freq = float(np.clip(peak_freq, float(min_hz), float(max_hz)))
    peak_mag = float(spectrum[peak_idx])
    peak_mag_db = float(20.0 * np.log10(peak_mag + 1e-12))
    median_mag = float(np.median(band_spectrum) + 1e-12)
    confidence = float(peak_mag / median_mag)
    return {
        "frequency_hz": peak_freq,
        "confidence": confidence,
        "peak_mag_db": peak_mag_db,
        "peak_bin_hz": peak_bin_hz,
    }


def resolve_default_output_device(preferred_hint: str = "MacBook Pro Speakers") -> int | None:
    """Prefer the built-in Mac speakers when the caller did not choose an output device.

    The harness should default to a human-audible path rather than inheriting whatever
    macOS last routed to Bluetooth or a virtual adapter.
    """

    try:
        devices = sd.query_devices()
    except Exception:
        return None

    preferred = preferred_hint.lower()
    fallback: int | None = None
    for index, device in enumerate(devices):
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            continue
        if fallback is None:
            fallback = index
        if preferred in str(device.get("name", "")).lower():
            return index
    return fallback


def build_tone_lock_seed(
    signal: np.ndarray,
    sample_rate: int,
    *,
    anti_amplitude: float,
    min_hz: float = 60.0,
    max_hz: float = 3000.0,
    secondary_path_ir: np.ndarray | None = None,
) -> dict[str, float]:
    lock = estimate_dominant_tone_frequency(signal, sample_rate, min_hz=min_hz, max_hz=max_hz)
    frequency_hz = float(lock["frequency_hz"])
    n = max(1, int(np.asarray(signal).size))
    t = np.arange(n, dtype=np.float64) / float(sample_rate)
    tone_sin = np.sin(2.0 * np.pi * frequency_hz * t).astype(np.float32)
    tone_cos = np.cos(2.0 * np.pi * frequency_hz * t).astype(np.float32)
    if secondary_path_ir is not None and secondary_path_ir.size > 0:
        coeffs = estimate_path_aware_tone_coefficients(np.asarray(signal, dtype=np.float32), tone_sin, tone_cos, secondary_path_ir)
    else:
        coeffs = analyze_tone_coefficients(np.asarray(signal, dtype=np.float32), tone_sin, tone_cos)

    coeff_mag = max(float(coeffs["residual_mag"]), 1e-9)
    target_mag = float(max(0.0, anti_amplitude))
    scale = target_mag / coeff_mag
    return {
        "frequency_hz": frequency_hz,
        "confidence": float(lock["confidence"]),
        "peak_mag_db": float(lock["peak_mag_db"]),
        "peak_bin_hz": float(lock["peak_bin_hz"]),
        "coeff_sin": float(coeffs["coeff_sin"]),
        "coeff_cos": float(coeffs["coeff_cos"]),
        "initial_w_sin": float(-coeffs["coeff_sin"] * scale),
        "initial_w_cos": float(-coeffs["coeff_cos"] * scale),
        "scale": float(scale),
    }


def build_tone_anti_gate_envelope(
    total_samples: int,
    sample_rate: int,
    start_sec: float,
    period_sec: float,
) -> np.ndarray:
    envelope = np.ones(max(0, int(total_samples)), dtype=np.float32)
    period_samples = int(round(period_sec * sample_rate))
    if period_samples <= 0:
        return envelope

    start_samples = max(0, int(round(start_sec * sample_rate)))
    if start_samples >= envelope.size:
        envelope.fill(0.0)
        return envelope

    envelope[:start_samples] = 0.0
    active_indices = np.arange(start_samples, envelope.size, dtype=np.int64)
    active_cycles = ((active_indices - start_samples) // period_samples) % 2
    envelope[start_samples:] = (active_cycles == 0).astype(np.float32)
    return envelope


def estimate_delay(reference: np.ndarray, response: np.ndarray, max_lag: int) -> int:
    ref = np.asarray(reference, dtype=np.float64)
    resp = np.asarray(response, dtype=np.float64)
    if ref.size < 2 or resp.size < 2:
        return 0
    ref = ref - float(np.mean(ref))
    resp = resp - float(np.mean(resp))
    corr = np.correlate(resp, ref, mode="full")
    center = len(ref) - 1
    lo = max(0, center - max_lag)
    hi = min(len(corr), center + max_lag + 1)
    window = corr[lo:hi]
    if window.size == 0:
        return 0
    best = int(np.argmax(np.abs(window)))
    return int((lo + best) - center)


def estimate_anti_phase_from_latency(
    latency_samples: float,
    sample_rate: int,
    frequency_hz: float,
    latency_scale: float = 0.5,
) -> float:
    """Estimate a starting anti-phase from a measured latency.

    The pulse probe reports a round-trip-ish delay. For the tone demo we use a
    scaled fraction of that latency as a rough proxy for the acoustic path.
    """
    effective_samples = max(0.0, float(latency_samples) * max(0.0, float(latency_scale)))
    phase_deg = (effective_samples / float(sample_rate)) * float(frequency_hz) * 360.0
    return float((180.0 - phase_deg) % 360.0)


def update_tone_controller(
    w_sin: float,
    w_cos: float,
    coeff_sin: float,
    coeff_cos: float,
    mu: float,
) -> tuple[float, float]:
    mu = float(max(0.0, min(1.0, mu)))
    target_sin = -float(coeff_sin)
    target_cos = -float(coeff_cos)
    new_w_sin = (1.0 - mu) * float(w_sin) + mu * target_sin
    new_w_cos = (1.0 - mu) * float(w_cos) + mu * target_cos
    return float(new_w_sin), float(new_w_cos)


def generate_secondary_path_probe_signal(
    sample_rate: int,
    duration_sec: float,
    amplitude: float,
    *,
    probe_type: str = "noise",
    seed: int = 12345,
) -> np.ndarray:
    n = max(1, int(duration_sec * sample_rate))
    probe_kind = str(probe_type).lower().strip()
    if probe_kind == "chirp":
        t = np.arange(n, dtype=np.float64) / float(sample_rate)
        f0 = 40.0
        f1 = min(0.45 * float(sample_rate), 4000.0)
        sweep = f1 - f0
        duration = max(float(duration_sec), 1e-6)
        phase = 2.0 * np.pi * (f0 * t + 0.5 * sweep * np.square(t) / duration)
        probe = np.sin(phase).astype(np.float32)
    else:
        rng = np.random.default_rng(seed)
        probe = rng.standard_normal(n).astype(np.float32)
        probe -= float(np.mean(probe))
        peak = float(np.max(np.abs(probe)))
        if peak <= 1e-12:
            probe[:] = 0.0
            probe[0] = 1.0
            peak = 1.0
        probe = probe / peak
    fade_len = max(1, int(sample_rate * 0.01))
    fade_len = min(fade_len, n // 2 if n > 1 else 1)
    if fade_len > 0:
        fade = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        envelope = np.ones(n, dtype=np.float32)
        envelope[:fade_len] = fade
        envelope[-fade_len:] = fade[::-1]
        probe *= envelope
    if probe_kind == "chirp":
        peak = float(np.max(np.abs(probe)))
        if peak <= 1e-12:
            probe[:] = 0.0
            probe[0] = 1.0
            peak = 1.0
        probe = probe / peak
    rms = float(np.sqrt(np.mean(np.square(probe), dtype=np.float64)) + 1e-12)
    return (probe * float(max(0.0, amplitude)) / rms).astype(np.float32)


def estimate_secondary_path_ir(
    probe: np.ndarray,
    response: np.ndarray,
    *,
    sample_rate: int,
    ir_len_samples: int,
    regularization: float = 1e-4,
) -> dict[str, object]:
    probe = np.asarray(probe, dtype=np.float64).reshape(-1)
    response = np.asarray(response, dtype=np.float64).reshape(-1)
    if probe.size == 0 or response.size == 0:
        raise ValueError("probe and response must be non-empty")

    probe = probe - float(np.mean(probe))
    response = response - float(np.mean(response))
    n_fft = 1 << (int(probe.size + response.size - 1) - 1).bit_length()
    probe_fft = np.fft.rfft(probe, n=n_fft)
    response_fft = np.fft.rfft(response, n=n_fft)
    denom = np.abs(probe_fft) ** 2
    denom = denom + float(regularization) * float(np.max(denom) + 1e-12)
    ir_full = np.fft.irfft(response_fft * np.conj(probe_fft) / (denom + 1e-12), n=n_fft)
    ir_len = max(1, min(int(ir_len_samples), int(ir_full.size)))
    ir = np.asarray(ir_full[:ir_len], dtype=np.float32)
    peak_index = int(np.argmax(np.abs(ir)))
    peak_value = float(ir[peak_index])
    peak_abs = float(abs(peak_value))
    if ir.size > 1:
        mask = np.ones(ir.size, dtype=bool)
        start = max(0, peak_index - 8)
        end = min(ir.size, peak_index + 9)
        mask[start:end] = False
        noise = ir[mask]
        noise_floor = float(np.sqrt(np.mean(np.square(noise), dtype=np.float64)) + 1e-12) if noise.size else 1e-12
    else:
        noise_floor = 1e-12
    confidence = float(peak_abs / noise_floor)
    return {
        "ir": ir,
        "peak_index": peak_index,
        "peak_value": peak_value,
        "peak_abs": peak_abs,
        "confidence": confidence,
        "latency_samples": float(peak_index),
        "latency_ms": float(1000.0 * peak_index / sample_rate),
    }


def load_secondary_path_ir(path: str | None) -> tuple[np.ndarray | None, dict[str, float | int]]:
    if not path:
        return None, {}
    ir_path = Path(path)
    if not ir_path.exists():
        raise FileNotFoundError(f"missing secondary path IR: {ir_path}")
    ir = np.asarray(np.load(ir_path), dtype=np.float32).reshape(-1)
    if ir.size == 0:
        raise ValueError(f"secondary path IR is empty: {ir_path}")
    peak_abs = float(np.max(np.abs(ir)))
    peak_index = int(np.argmax(np.abs(ir)))
    normalized = ir / peak_abs if peak_abs > 1e-12 else ir
    meta = {
        "path": str(ir_path),
        "samples": int(ir.size),
        "peak_index": int(peak_index),
        "peak_abs": float(peak_abs),
        "latency_samples": float(peak_index),
        "latency_ms": float(0.0),  # caller may overwrite with probe metadata if available
    }
    return normalized.astype(np.float32), meta


def apply_secondary_path_filter(signal: np.ndarray, ir: np.ndarray | None) -> np.ndarray:
    if ir is None or ir.size == 0:
        return np.asarray(signal, dtype=np.float32)
    filtered = fftconvolve(np.asarray(signal, dtype=np.float32), np.asarray(ir, dtype=np.float32), mode="same")
    return np.asarray(filtered, dtype=np.float32)


def estimate_path_aware_tone_coefficients(
    mic_window: np.ndarray,
    sin_window: np.ndarray,
    cos_window: np.ndarray,
    secondary_path_ir: np.ndarray | None,
) -> dict[str, float]:
    if secondary_path_ir is None or secondary_path_ir.size == 0:
        return analyze_tone_coefficients(mic_window, sin_window, cos_window)
    filtered_sin = apply_secondary_path_filter(sin_window, secondary_path_ir)
    filtered_cos = apply_secondary_path_filter(cos_window, secondary_path_ir)
    return analyze_tone_coefficients(mic_window, filtered_sin, filtered_cos)


def derive_path_aware_tone_seed(
    secondary_path: dict[str, object],
    *,
    sample_rate: int,
    frequency_hz: float,
    default_anti_phase_deg: float,
    default_anti_amplitude: float,
) -> dict[str, float]:
    latency_samples = float(secondary_path.get("latency_samples", secondary_path.get("peak_index", 0.0)) or 0.0)
    anti_phase_deg = estimate_anti_phase_from_latency(latency_samples, sample_rate, frequency_hz, 1.0)
    probe_amplitude = float(secondary_path.get("probe_amplitude", 0.0) or 0.0)
    peak_strength = float(secondary_path.get("peak_strength", 0.0) or 0.0)
    estimated_gain = peak_strength / max(probe_amplitude, 1e-12) if probe_amplitude > 0.0 else 0.0
    gain_scale = float(np.clip(estimated_gain / 0.1 if estimated_gain > 0.0 else 0.5, 0.25, 1.0))
    anti_amplitude = float(np.clip(default_anti_amplitude * gain_scale * 0.5, 0.02, default_anti_amplitude))
    return {
        "anti_phase_deg": float(anti_phase_deg),
        "anti_amplitude": float(anti_amplitude),
        "latency_samples": float(latency_samples),
        "estimated_gain": float(estimated_gain),
        "gain_scale": float(gain_scale),
        "seeded_from_default_phase_deg": float(default_anti_phase_deg),
        "seeded_from_default_amplitude": float(default_anti_amplitude),
    }


def render_secondary_path_summary_svg(report: dict, run_dir: Path) -> Path | None:
    probe = report.get("secondary_path", {})
    ir_path = probe.get("ir_path") or probe.get("ir_file")
    if not ir_path:
        return None
    ir_file = run_dir / ir_path
    if not ir_file.exists():
        return None
    ir = np.asarray(np.load(ir_file), dtype=np.float32).reshape(-1)
    if ir.size == 0:
        return None

    peak_index = int(probe.get("peak_index", int(np.argmax(np.abs(ir)))))
    peak_abs = float(probe.get("peak_abs", float(np.max(np.abs(ir)))))
    confidence = float(probe.get("confidence", 0.0))
    sample_rate = int(report.get("config", {}).get("sample_rate", 48000))
    freq_response = np.abs(np.fft.rfft(ir, n=max(4096, int(1 << (ir.size - 1).bit_length()))))
    freqs = np.fft.rfftfreq(max(4096, int(1 << (ir.size - 1).bit_length())), d=1.0 / sample_rate)
    band_limit = min(freqs.size, int(np.searchsorted(freqs, min(2000.0, sample_rate / 2.0))))
    band_limit = max(2, band_limit)

    width = 1200.0
    height = 720.0
    margin = 36.0
    header_h = 82.0
    body_top = header_h + 20.0
    left_x = 36.0
    left_y = body_top
    left_w = 320.0
    left_h = height - left_y - margin
    chart_x = left_x + left_w + 18.0
    chart_y = body_top
    chart_w = width - chart_x - margin
    chart_h = height - chart_y - margin

    ir_view = ir[: min(ir.size, 512)]
    if ir_view.size < 2:
        ir_view = np.pad(ir_view, (0, 2 - ir_view.size))
    ir_xs = list(range(ir_view.size))
    ir_ys = ir_view.astype(np.float64).tolist()
    ir_y_min = min(ir_ys)
    ir_y_max = max(ir_ys)
    if ir_y_max <= ir_y_min:
        ir_y_max = ir_y_min + 1.0

    def map_ir_x(idx: float) -> float:
        return chart_x + 20.0 + (idx / max(1.0, float(ir_view.size - 1))) * (chart_w - 40.0)

    def map_ir_y(value: float) -> float:
        return chart_y + chart_h - 90.0 - (value - ir_y_min) / (ir_y_max - ir_y_min) * (chart_h - 130.0)

    ir_points = [(map_ir_x(float(i)), map_ir_y(v)) for i, v in zip(ir_xs, ir_ys)]
    ir_peak_x = map_ir_x(float(peak_index)) if peak_index < ir_view.size else map_ir_x(float(ir_view.size - 1))

    freq_xs = freqs[:band_limit]
    freq_ys = freq_response[:band_limit]
    freq_y_min = float(np.min(freq_ys))
    freq_y_max = float(np.max(freq_ys))
    if freq_y_max <= freq_y_min:
        freq_y_max = freq_y_min + 1.0

    def map_fr_x(freq: float) -> float:
        return chart_x + 20.0 + (freq / max(1.0, min(2000.0, sample_rate / 2.0))) * (chart_w - 40.0)

    def map_fr_y(value: float) -> float:
        return chart_y + chart_h - 90.0 - (value - freq_y_min) / (freq_y_max - freq_y_min) * (chart_h - 130.0)

    fr_points = [(map_fr_x(float(f)), map_fr_y(float(v))) for f, v in zip(freq_xs, freq_ys)]

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
        '<rect x="0" y="0" width="1200" height="720" fill="#f7f3ea" />',
        _svg_rect(0, 0, 1200, header_h, fill="#17302d"),
        _svg_text(36, 34, "Secondary Path Probe", size=28, fill="#ffffff"),
        _svg_text(36, 60, f"Latency: {float(probe.get('latency_ms', 0.0)):.2f} ms  |  Confidence: {confidence:.2f}  |  Peak: {peak_abs:.4f}", size=15, fill="#d4e6df"),
        _svg_rect(left_x, left_y, left_w, left_h, fill="#fffdf9", stroke="#d7d0c6"),
        _svg_rect(chart_x, chart_y, chart_w, chart_h, fill="#ffffff", stroke="#d7d0c6"),
        _svg_text(left_x + 20, left_y + 28, "Probe Summary", size=22, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 54, f"Probe type: {probe.get('probe_type', 'unknown')}", size=12),
        _svg_text(left_x + 20, left_y + 76, f"Sample rate: {sample_rate}", size=12),
        _svg_text(left_x + 20, left_y + 98, f"Input device: {probe.get('input_device', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 120, f"Output device: {probe.get('output_device', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 142, f"IR samples: {int(probe.get('ir_samples', ir.size))}", size=12),
        _svg_text(left_x + 20, left_y + 164, f"Peak index: {peak_index}", size=12),
        _svg_text(left_x + 20, left_y + 186, f"Peak strength: {peak_abs:.4f}", size=12),
        _svg_text(left_x + 20, left_y + 208, f"Confidence: {confidence:.2f}", size=12),
        _svg_text(left_x + 20, left_y + 238, "Artifacts", size=16, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 260, f"speaker_probe: {probe.get('speaker_probe_file', 'speaker_probe.wav')}", size=11),
        _svg_text(left_x + 20, left_y + 280, f"mic_probe: {probe.get('mic_probe_file', 'mic_probe.wav')}", size=11),
        _svg_text(left_x + 20, left_y + 300, f"ir: {probe.get('ir_file', 'secondary_path_ir.npy')}", size=11),
        _svg_text(left_x + 20, left_y + 320, f"report: {probe.get('report_file', 'secondary_path_report.json')}", size=11),
        _svg_text(left_x + 20, left_y + 340, f"svg: {probe.get('summary_svg', 'secondary_path_summary.svg')}", size=11),
        _svg_text(chart_x + 20, chart_y + 28, "Impulse / Frequency Response", size=22, fill="#17302d"),
        _svg_text(chart_x + 20, chart_y + 54, "Early peak indicates measured latency; the right plot shows the low-frequency response.", size=12),
    ]

    svg.append(f'<line x1="{chart_x + 20:.2f}" y1="{chart_y + chart_h - 74:.2f}" x2="{chart_x + chart_w - 20:.2f}" y2="{chart_y + chart_h - 74:.2f}" stroke="#e1d7c8" />')
    svg.append(f'<line x1="{ir_peak_x:.2f}" y1="{chart_y + 60:.2f}" x2="{ir_peak_x:.2f}" y2="{chart_y + chart_h - 80:.2f}" stroke="#b56576" stroke-dasharray="4 4" />')
    svg.append(_svg_polyline(ir_points, stroke="#33658a", width=2.2))
    svg.append(_svg_text(chart_x + 20, chart_y + chart_h - 48, f"IR preview ({min(ir.size, 512)} samples)", size=11, fill="#57606d"))

    right_band_top = chart_y + 360.0
    right_band_bottom = chart_y + chart_h - 74.0
    band_height = right_band_bottom - right_band_top
    if fr_points:
        for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
            y = right_band_top + frac * band_height
            svg.append(f'<line x1="{chart_x + 20:.2f}" y1="{y:.2f}" x2="{chart_x + chart_w - 20:.2f}" y2="{y:.2f}" stroke="#efe7da" />')
        for freq in [0.0, 500.0, 1000.0, 1500.0, 2000.0]:
            if freq <= min(2000.0, sample_rate / 2.0):
                x = map_fr_x(freq)
                svg.append(f'<line x1="{x:.2f}" y1="{right_band_top:.2f}" x2="{x:.2f}" y2="{right_band_bottom:.2f}" stroke="#efe7da" />')
                svg.append(_svg_text(x, right_band_bottom + 16, f"{freq:.0f}", size=10, anchor="middle"))
        svg.append(_svg_polyline(fr_points, stroke="#6a994e", width=2.0))
        svg.append(_svg_text(chart_x + 20, chart_y + 386, "Frequency response preview", size=12, fill="#57606d"))
    trace_path = run_dir / "secondary_path_summary.svg"
    trace_path.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    return trace_path


def run_secondary_path_probe(
    cfg: RunConfig,
    run_dir: Path,
    *,
    probe_type: str,
    duration_sec: float,
    amplitude: float,
    ir_len_sec: float,
    seed: int,
) -> dict:
    total_samples = max(1, int(duration_sec * cfg.sample_rate))
    probe = generate_secondary_path_probe_signal(
        cfg.sample_rate,
        duration_sec,
        amplitude,
        probe_type=probe_type,
        seed=seed,
    )
    if probe.size != total_samples:
        probe = np.resize(probe, total_samples).astype(np.float32)

    rec = sd.playrec(
        probe,
        samplerate=cfg.sample_rate,
        channels=1,
        dtype="float32",
        input_mapping=[1],
        output_mapping=[1],
        device=(cfg.input_device, cfg.output_device),
    ).reshape(-1)
    sd.wait()

    ir_len_samples = max(64, min(total_samples, int(ir_len_sec * cfg.sample_rate)))
    estimate = estimate_secondary_path_ir(
        probe,
        rec,
        sample_rate=cfg.sample_rate,
        ir_len_samples=ir_len_samples,
    )
    ir = np.asarray(estimate["ir"], dtype=np.float32)
    ir_path = run_dir / "secondary_path_ir.npy"
    wavfile.write(run_dir / "speaker_probe.wav", cfg.sample_rate, probe.astype(np.float32))
    wavfile.write(run_dir / "mic_probe.wav", cfg.sample_rate, rec.astype(np.float32))
    np.save(ir_path, ir)

    report = {
        "config": asdict(cfg),
        "secondary_path": {
            "probe_type": probe_type,
            "sample_rate": cfg.sample_rate,
            "input_device": cfg.input_device,
            "output_device": cfg.output_device,
            "probe_duration_sec": float(duration_sec),
            "probe_amplitude": float(amplitude),
            "probe_seed": int(seed),
            "latency_samples": float(estimate["latency_samples"]),
            "latency_ms": float(estimate["latency_ms"]),
            "peak_index": int(estimate["peak_index"]),
            "peak_strength": float(estimate["peak_abs"]),
            "confidence": float(estimate["confidence"]),
            "ir_samples": int(ir.size),
            "ir_path": ir_path.name,
            "ir_file": ir_path.name,
            "speaker_probe_file": "speaker_probe.wav",
            "mic_probe_file": "mic_probe.wav",
            "report_file": "secondary_path_report.json",
            "summary_svg": "secondary_path_summary.svg",
        },
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    svg_path = render_secondary_path_summary_svg(report, run_dir)
    if svg_path is not None:
        report["summary_svg"] = svg_path.name
    with open(run_dir / "secondary_path_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def append_ring_buffer(
    buffer: np.ndarray,
    write_pos: int,
    filled: int,
    values: np.ndarray,
) -> tuple[int, int]:
    values = np.asarray(values, dtype=buffer.dtype)
    capacity = int(buffer.size)
    if capacity <= 0:
        return 0, 0
    if values.size >= capacity:
        buffer[:] = values[-capacity:]
        return 0, capacity

    end = write_pos + int(values.size)
    if end <= capacity:
        buffer[write_pos:end] = values
    else:
        first = capacity - write_pos
        buffer[write_pos:] = values[:first]
        buffer[: end - capacity] = values[first:]

    return int(end % capacity), int(min(capacity, filled + values.size))


def snapshot_ring_buffer(buffer: np.ndarray, write_pos: int, filled: int) -> np.ndarray:
    capacity = int(buffer.size)
    if capacity == 0 or filled <= 0:
        return np.empty(0, dtype=buffer.dtype)
    if filled >= capacity:
        if write_pos == 0:
            return buffer.copy()
        return np.concatenate((buffer[write_pos:], buffer[:write_pos])).copy()
    start = (write_pos - filled) % capacity
    if start < write_pos:
        return buffer[start:write_pos].copy()
    return np.concatenate((buffer[start:], buffer[:write_pos])).copy()


def parse_float_list(raw: str) -> list[float]:
    values: list[float] = []
    for part in raw.split(","):
        stripped = part.strip()
        if not stripped:
            continue
        values.append(float(stripped))
    if not values:
        raise ValueError("expected at least one numeric value")
    return values


def build_tone_sweep_candidates(
    base_phase_deg: float,
    base_amplitude: float,
    phase_offsets: list[float],
    amplitude_multipliers: list[float],
) -> list[tuple[float, float]]:
    candidates: list[tuple[float, float]] = []
    for phase_offset in phase_offsets:
        phase = float((base_phase_deg + phase_offset) % 360.0)
        for amp_mul in amplitude_multipliers:
            amplitude = float(max(0.0, base_amplitude * amp_mul))
            candidates.append((phase, amplitude))
    return candidates


def sweep_tone_settings(
    cfg: RunConfig,
    run_dir: Path,
    base_phase_deg: float,
    phase_offsets: list[float],
    amplitude_multipliers: list[float],
    probe_duration_sec: float,
    probe_window_sec: float = 0.5,
    probe_window_count: int = 3,
) -> dict:
    probe_candidates = build_tone_sweep_candidates(
        base_phase_deg,
        cfg.anti_amplitude,
        phase_offsets,
        amplitude_multipliers,
    )
    probe_reports: list[dict] = []
    best_probe: dict | None = None
    probe_root = run_dir / "tone_sweep"
    probe_root.mkdir(parents=True, exist_ok=True)

    for index, (phase_deg, amplitude) in enumerate(probe_candidates, start=1):
        candidate_dir = probe_root / f"candidate_{index:02d}"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        report = run_tone_probe(
            cfg,
            candidate_dir,
            phase_deg=phase_deg,
            amplitude=amplitude,
            duration_sec=probe_duration_sec,
            window_sec=probe_window_sec,
            window_count=probe_window_count,
        )
        probe_reports.append(
            {
                "phase_deg": phase_deg,
                "anti_amplitude": amplitude,
                "estimated_reduction_db": report["estimated_reduction_db"],
                "report": report,
            }
        )
        if best_probe is None or float(report["estimated_reduction_db"]) > float(best_probe["report"]["estimated_reduction_db"]):
            best_probe = {
                "phase_deg": phase_deg,
                "anti_amplitude": amplitude,
                "report": report,
            }

    if best_probe is None:
        raise RuntimeError("tone sweep did not produce any candidates")

    return {
        "candidates": probe_reports,
        "best": {
            "phase_deg": float(best_probe["phase_deg"]),
            "anti_amplitude": float(best_probe["anti_amplitude"]),
            "estimated_reduction_db": float(best_probe["report"]["estimated_reduction_db"]),
        },
    }


def analyze_tone_coefficients(
    signal: np.ndarray,
    tone_sin: np.ndarray,
    tone_cos: np.ndarray,
) -> dict[str, float]:
    pwr = float(np.dot(tone_sin, tone_sin) + np.dot(tone_cos, tone_cos) + 1e-9)
    coeff_sin = float(np.dot(signal, tone_sin) / pwr)
    coeff_cos = float(np.dot(signal, tone_cos) / pwr)
    residual_mag = float(math.hypot(coeff_sin, coeff_cos))
    return {
        "coeff_sin": coeff_sin,
        "coeff_cos": coeff_cos,
        "residual_mag": residual_mag,
    }


def normalize_phase_deg(value: float) -> float:
    return float(value % 360.0)


def build_phase_probe_values(current_phase_deg: float, step_deg: float) -> list[float]:
    return [
        normalize_phase_deg(current_phase_deg),
        normalize_phase_deg(current_phase_deg - step_deg),
        normalize_phase_deg(current_phase_deg + step_deg),
    ]


def build_amplitude_probe_values(current_amplitude: float, step_amount: float) -> list[float]:
    current = float(max(0.0, current_amplitude))
    step = float(max(0.0, step_amount))
    return [
        current,
        float(max(0.0, current - step)),
        float(current + step),
    ]


def run_tone_probe(
    cfg: RunConfig,
    run_dir: Path,
    *,
    phase_deg: float,
    amplitude: float,
    duration_sec: float,
    window_sec: float,
    window_count: int,
) -> dict:
    min_scoring_duration = cfg.settle_seconds + max(1, int(window_count)) * max(0.0, float(window_sec)) + 0.25
    duration = float(
        max(
            cfg.settle_seconds + 0.5,
            duration_sec,
            min_scoring_duration,
        )
    )
    probe_cfg = RunConfig(
        **{
            **asdict(cfg),
            "duration_sec": duration,
            "anti_phase_deg": normalize_phase_deg(phase_deg),
            "anti_amplitude": float(max(0.0, amplitude)),
            "lms_enabled": False,
            "tone_online_tune": False,
        }
    )
    report = run_cancellation(probe_cfg, run_dir)
    svg_path = render_tone_summary_svg({"config": asdict(probe_cfg), "report": report}, run_dir)
    if svg_path is not None:
        report["summary_svg"] = svg_path.name
    return report


def hillclimb_tone_settings(
    cfg: RunConfig,
    run_dir: Path,
    *,
    base_phase_deg: float,
    base_amplitude: float,
    phase_step_deg: float,
    min_phase_step_deg: float,
    amp_step_frac: float,
    min_amp_step: float,
    probe_duration_sec: float,
    probe_window_sec: float,
    probe_window_count: int,
    max_iterations: int,
    improvement_eps_db: float,
) -> dict:
    hill_root = run_dir / "tone_hillclimb"
    hill_root.mkdir(parents=True, exist_ok=True)

    trace: list[dict] = []
    probe_index = 0

    def probe(label: str, phase_deg: float, amplitude: float, stage: str) -> dict:
        nonlocal probe_index
        probe_index += 1
        candidate_dir = hill_root / f"{probe_index:02d}_{stage}_{label}"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        report = run_tone_probe(
            cfg,
            candidate_dir,
            phase_deg=phase_deg,
            amplitude=amplitude,
            duration_sec=probe_duration_sec,
            window_sec=probe_window_sec,
            window_count=probe_window_count,
        )
        probe_score = score_tone_probe_windows(
            candidate_dir,
            sample_rate=cfg.sample_rate,
            frequency_hz=cfg.frequency_hz,
            settle_seconds=cfg.settle_seconds,
            window_sec=probe_window_sec,
            window_count=probe_window_count,
        )
        score = float(probe_score["estimated_reduction_db"])
        return {
            "label": label,
            "stage": stage,
            "phase_deg": float(normalize_phase_deg(phase_deg)),
            "anti_amplitude": float(max(0.0, amplitude)),
            "estimated_reduction_db": score,
            "probe_window_scores_db": probe_score["window_reductions_db"],
            "probe_score_mode": probe_score["score_mode"],
            "report": report,
        }

    coarse_sweep = sweep_tone_settings(
        cfg,
        hill_root / "coarse_sweep",
        base_phase_deg=base_phase_deg,
        phase_offsets=[-135.0, -90.0, -45.0, 0.0, 45.0, 90.0, 135.0],
        amplitude_multipliers=[0.5, 0.75, 1.0, 1.25],
        probe_duration_sec=probe_duration_sec,
    )
    top_coarse = sorted(
        coarse_sweep["candidates"],
        key=lambda item: float(item["estimated_reduction_db"]),
        reverse=True,
    )[: min(3, len(coarse_sweep["candidates"]))]
    verify_root = hill_root / "coarse_verify"
    verify_root.mkdir(parents=True, exist_ok=True)
    verified_candidates: list[dict] = []
    for index, candidate in enumerate(top_coarse, start=1):
        candidate_dir = verify_root / f"candidate_{index:02d}"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        report = run_tone_probe(
            cfg,
            candidate_dir,
            phase_deg=float(candidate["phase_deg"]),
            amplitude=float(candidate["anti_amplitude"]),
            duration_sec=cfg.duration_sec,
            window_sec=probe_window_sec,
            window_count=probe_window_count,
        )
        verified_candidates.append(
            {
                "phase_deg": float(candidate["phase_deg"]),
                "anti_amplitude": float(candidate["anti_amplitude"]),
                "estimated_reduction_db": float(report["estimated_reduction_db"]),
                "summary_svg": report.get("summary_svg"),
                "report": report,
            }
        )
    current = max(verified_candidates, key=lambda item: float(item["estimated_reduction_db"]))
    trace.append(
        {
            "iteration": 0,
            "stage": "coarse_verify",
            "action": "select",
            "best_phase_deg": current["phase_deg"],
            "anti_amplitude": current["anti_amplitude"],
            "estimated_reduction_db": current["estimated_reduction_db"],
        }
    )
    current_phase_step = float(max(0.0, phase_step_deg))

    for iteration in range(1, max_iterations + 1):
        if current_phase_step < min_phase_step_deg:
            break
        phase_results = [
            probe("minus", current["phase_deg"] - current_phase_step, current["anti_amplitude"], "phase"),
            probe("plus", current["phase_deg"] + current_phase_step, current["anti_amplitude"], "phase"),
        ]
        best_phase = max([current, *phase_results], key=lambda item: float(item["estimated_reduction_db"]))
        if float(best_phase["estimated_reduction_db"]) > float(current["estimated_reduction_db"]) + improvement_eps_db:
            current = best_phase
            trace.append(
                {
                    "iteration": iteration,
                    "stage": "phase",
                    "action": "move",
                    "phase_step_deg": current_phase_step,
                    "best_phase_deg": current["phase_deg"],
                    "anti_amplitude": current["anti_amplitude"],
                    "estimated_reduction_db": current["estimated_reduction_db"],
                }
            )
        else:
            current_phase_step *= 0.5
            trace.append(
                {
                    "iteration": iteration,
                    "stage": "phase",
                    "action": "shrink",
                    "phase_step_deg": current_phase_step,
                    "best_phase_deg": current["phase_deg"],
                    "anti_amplitude": current["anti_amplitude"],
                    "estimated_reduction_db": current["estimated_reduction_db"],
                }
            )

    amp_step = float(max(min_amp_step, current["anti_amplitude"] * amp_step_frac))
    for iteration in range(1, max_iterations + 1):
        if amp_step < min_amp_step:
            break
        amp_candidates = build_amplitude_probe_values(current["anti_amplitude"], amp_step)
        amp_results = [
            probe("minus", current["phase_deg"], amp_candidates[1], "amp"),
            probe("plus", current["phase_deg"], amp_candidates[2], "amp"),
        ]
        best_amp = max([current, *amp_results], key=lambda item: float(item["estimated_reduction_db"]))
        if float(best_amp["estimated_reduction_db"]) > float(current["estimated_reduction_db"]) + improvement_eps_db:
            current = best_amp
            trace.append(
                {
                    "iteration": iteration,
                    "stage": "amp",
                    "action": "move",
                    "amp_step": amp_step,
                    "best_phase_deg": current["phase_deg"],
                    "anti_amplitude": current["anti_amplitude"],
                    "estimated_reduction_db": current["estimated_reduction_db"],
                }
            )
        else:
            amp_step *= 0.5
            trace.append(
                {
                    "iteration": iteration,
                    "stage": "amp",
                    "action": "shrink",
                    "amp_step": amp_step,
                    "best_phase_deg": current["phase_deg"],
                    "anti_amplitude": current["anti_amplitude"],
                    "estimated_reduction_db": current["estimated_reduction_db"],
                }
            )

    final_run_dir = run_dir / "tone_hillclimb_final"
    final_run_dir.mkdir(parents=True, exist_ok=True)
    final_candidate_verification = run_tone_probe(
        cfg,
        final_run_dir,
        phase_deg=current["phase_deg"],
        amplitude=current["anti_amplitude"],
        duration_sec=cfg.duration_sec,
        window_sec=probe_window_sec,
        window_count=probe_window_count,
    )

    best_verified = max(verified_candidates, key=lambda item: float(item["estimated_reduction_db"]))
    if float(best_verified["estimated_reduction_db"]) > float(final_candidate_verification["estimated_reduction_db"]) + improvement_eps_db:
        current = best_verified
        verification = best_verified["report"]
    else:
        verification = final_candidate_verification

    return {
        "initial": {
            "phase_deg": float(normalize_phase_deg(base_phase_deg)),
            "anti_amplitude": float(max(0.0, base_amplitude)),
        },
        "trace": trace,
        "coarse_verification_best": {
            "phase_deg": float(best_verified["phase_deg"]),
            "anti_amplitude": float(best_verified["anti_amplitude"]),
            "estimated_reduction_db": float(best_verified["estimated_reduction_db"]),
        },
        "best": {
            "phase_deg": float(current["phase_deg"]),
            "anti_amplitude": float(current["anti_amplitude"]),
            "estimated_reduction_db": float(verification["estimated_reduction_db"]),
        },
        "verification": verification,
        "probe_duration_sec": float(probe_duration_sec),
        "probe_window_sec": float(probe_window_sec),
        "probe_window_count": int(probe_window_count),
        "phase_step_deg": float(phase_step_deg),
        "amp_step_frac": float(amp_step_frac),
    }


def _svg_polyline(points: list[tuple[float, float]], *, stroke: str, width: float = 2.0, fill: str = "none") -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polyline points="{coords}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" />'


def _svg_rect(x: float, y: float, w: float, h: float, *, fill: str, stroke: str = "none") -> str:
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" />'


def _svg_text(x: float, y: float, text: str, *, size: int = 12, fill: str = "#20322f", anchor: str = "start") -> str:
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-family="Helvetica, Arial, sans-serif">{escape(text)}</text>'


def render_tone_summary_svg(report: dict, run_dir: Path) -> Path | None:
    tone_trace = report.get("report", {}).get("tone_online_trace")
    hillclimb = report.get("tone_hillclimb")
    trace_mode = "online" if tone_trace else "hillclimb" if hillclimb else "plain"

    before = report["report"]["before"]["tone_mag_db"]
    after = report["report"]["after"]["tone_mag_db"]
    reduction = report["report"]["estimated_reduction_db"]
    if trace_mode == "online":
        trace_points = [
            (
                float(item["time_sec"]),
                float(item["residual_mag"]),
                float(item["w_sin"]),
                float(item["w_cos"]),
            )
            for item in tone_trace
        ]
        if not trace_points:
            return None
        xs = [p[0] for p in trace_points]
        primary_vals = [p[1] for p in trace_points]
        secondary_vals = [p[2] for p in trace_points]
        tertiary_vals = [p[3] for p in trace_points]
        chart_title = "Rolling window trace"
        chart_subtitle = "Residual magnitude and controller weights over time."
        legend_items = [
            ("residual_mag", "#a23b72"),
            ("w_sin", "#33658a"),
            ("w_cos", "#f6ae2d"),
        ]
        y_label = "windowed estimate"
    elif trace_mode == "hillclimb":
        hill_trace = hillclimb.get("trace", [])
        if not hill_trace:
            return None
        trace_points = [
            (
                float(item["iteration"]),
                float(item["estimated_reduction_db"]),
                0.0,
                0.0,
            )
            for item in hill_trace
        ]
        xs = [p[0] for p in trace_points]
        primary_vals = [p[1] for p in trace_points]
        secondary_vals = [0.0 for _ in trace_points]
        tertiary_vals = [0.0 for _ in trace_points]
        chart_title = "Hill-climb trace"
        chart_subtitle = "Median improvement over multiple after-windows; higher is better."
        legend_items = [
            ("reduction_db", "#a23b72"),
        ]
        y_label = "reduction dB"
    else:
        trace_points = [(0.0, before, 0.0, 0.0), (1.0, after, 0.0, 0.0)]
        xs = [p[0] for p in trace_points]
        primary_vals = [p[1] for p in trace_points]
        secondary_vals = []
        tertiary_vals = []
        chart_title = "Attempt summary"
        chart_subtitle = "Before/after comparison for an attempt without a live trace."
        legend_items = [
            ("tone_db", "#a23b72"),
        ]
        y_label = "tone dB"

    x_min = min(xs)
    x_max = max(xs)
    if x_max <= x_min:
        x_max = x_min + 1.0

    y_vals = primary_vals + secondary_vals + tertiary_vals
    y_min = min(y_vals)
    y_max = max(y_vals)
    if y_max <= y_min:
        y_max = y_min + 1.0
    y_pad = max(0.001, (y_max - y_min) * 0.15)
    y_min -= y_pad
    y_max += y_pad

    width = 1200.0
    height = 720.0
    margin = 36.0
    header_h = 82.0
    body_top = header_h + 20.0
    left_x = 36.0
    left_y = body_top
    left_w = 290.0
    left_h = height - left_y - margin
    chart_x = left_x + left_w + 18.0
    chart_y = body_top
    chart_w = width - chart_x - margin
    chart_h = height - chart_y - margin

    def map_x(value: float) -> float:
        return chart_x + (value - x_min) / (x_max - x_min) * chart_w

    def map_y(value: float) -> float:
        return chart_y + chart_h - (value - y_min) / (y_max - y_min) * chart_h

    primary_pts = [(map_x(x), map_y(v)) for x, v in zip(xs, primary_vals)]
    secondary_pts = [(map_x(x), map_y(v)) for x, v in zip(xs, secondary_vals)]
    tertiary_pts = [(map_x(x), map_y(v)) for x, v in zip(xs, tertiary_vals)]

    bar_x = left_x + 18.0
    bar_label_x = left_x + 18.0
    bar_value_x = left_x + 208.0
    bar_before_y = left_y + 258.0
    bar_after_y = left_y + 328.0
    bar_height = 26.0
    bar_max_w = 190.0
    bar_scale = 4.0
    before_w = min(bar_max_w, max(10.0, abs(before) * bar_scale))
    after_w = min(bar_max_w, max(10.0, abs(after) * bar_scale))
    reduction_text = f"{reduction:+.2f} dB"

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
        '<rect x="0" y="0" width="1200" height="720" fill="#f7f3ea" />',
        _svg_rect(0, 0, 1200, header_h, fill="#17302d"),
        _svg_text(36, 34, "Tone Online Tuning Summary", size=28, fill="#ffffff"),
        _svg_text(36, 60, f"Reduction: {reduction_text}  |  Before: {before:.2f} dB  |  After: {after:.2f} dB  |  Trace points: {len(trace_points)}", size=15, fill="#d4e6df"),
        _svg_rect(left_x, left_y, left_w, left_h, fill="#fffdf9", stroke="#d7d0c6"),
        _svg_rect(chart_x, chart_y, chart_w, chart_h, fill="#ffffff", stroke="#d7d0c6"),
        _svg_text(left_x + 20, left_y + 28, "Mic comparison", size=22, fill="#17302d"),
        _svg_text(chart_x + 20, chart_y + 28, chart_title, size=22, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 54, "The bars compare the tone level before and after tuning.", size=12),
        _svg_text(chart_x + 20, chart_y + 54, chart_subtitle, size=12),
        f'<line x1="{left_x + 18:.2f}" y1="{left_y + 160:.2f}" x2="{left_x + left_w - 18:.2f}" y2="{left_y + 160:.2f}" stroke="#e1d7c8" />',
        _svg_text(left_x + 20, left_y + 186, "Tone level bars", size=16, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 208, "Longer bars mean louder tone at the mic.", size=12),
    ]

    if trace_mode == "plain":
        x_ticks = [(0.0, "Before"), (1.0, "After")]
    elif trace_mode == "online":
        x_ticks = [(frac, f"{x_min + frac * (x_max - x_min):.1f}s") for frac in [0.0, 0.25, 0.5, 0.75, 1.0]]
    else:
        x_ticks = [(frac, f"{x_min + frac * (x_max - x_min):.0f}") for frac in [0.0, 0.25, 0.5, 0.75, 1.0]]

    for frac, tick_label in x_ticks:
        x = chart_x + frac * chart_w
        svg.append(f'<line x1="{x:.2f}" y1="{chart_y + 70:.2f}" x2="{x:.2f}" y2="{chart_y + chart_h - 40:.2f}" stroke="#efe7da" />')
        svg.append(_svg_text(x, chart_y + chart_h - 12, tick_label, size=11, anchor="middle"))

    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        y = chart_y + 70 + frac * (chart_h - 120)
        svg.append(f'<line x1="{chart_x:.2f}" y1="{y:.2f}" x2="{chart_x + chart_w:.2f}" y2="{y:.2f}" stroke="#efe7da" />')
        tick_val = y_max - frac * (y_max - y_min)
        svg.append(_svg_text(chart_x - 10, y + 4, f"{tick_val:.4f}", size=11, anchor="end"))

    svg.append(_svg_polyline(primary_pts, stroke=legend_items[0][1], width=2.5))
    if trace_mode == "online":
        svg.append(_svg_polyline(secondary_pts, stroke=legend_items[1][1], width=2.0))
        svg.append(_svg_polyline(tertiary_pts, stroke=legend_items[2][1], width=2.0))
    legend_y = chart_y + 88
    for name, color in legend_items:
        svg.append(_svg_text(chart_x + 20, legend_y, name, size=12, fill=color))
        legend_y += 18
    x_axis_label = "time" if trace_mode == "online" else "iteration" if trace_mode == "hillclimb" else "summary"
    svg.append(_svg_text(chart_x + 20, chart_y + 152, f"x-axis: {x_axis_label}", size=11, fill="#57606d"))
    svg.append(_svg_text(chart_x + 20, chart_y + 170, f"y-axis: {y_label}", size=11, fill="#57606d"))
    if trace_mode == "hillclimb":
        svg.append(_svg_text(chart_x + 20, chart_y + 188, "Each candidate is scored across multiple after-windows.", size=11, fill="#57606d"))
        svg.append(_svg_text(chart_x + 20, chart_y + 204, "Step size shrinks when neither neighbor helps.", size=11, fill="#57606d"))
    elif trace_mode == "plain":
        frequency_label = report.get("report", {}).get("detected_frequency_hz", report["config"]["frequency_hz"])
        svg.append(_svg_text(chart_x + 20, chart_y + 188, f"Frequency: {float(frequency_label):.1f} Hz", size=11, fill="#57606d"))
        svg.append(_svg_text(chart_x + 20, chart_y + 204, f"Anti-phase: {report['config']['anti_phase_deg']:.1f}°  Anti-amp: {report['config']['anti_amplitude']:.3f}", size=11, fill="#57606d"))
        svg.append(_svg_text(chart_x + 20, chart_y + 220, "No live trace was recorded for this attempt.", size=11, fill="#57606d"))
        if report.get("report", {}).get("detected_frequency_hz") is not None:
            svg.append(_svg_text(chart_x + 20, chart_y + 236, f"Auto-lock confidence: {report['report'].get('frequency_lock', {}).get('confidence', 0.0):.2f}", size=11, fill="#57606d"))

    svg.append(_svg_rect(bar_x, bar_before_y, before_w, bar_height, fill="#b56576"))
    svg.append(_svg_rect(bar_x, bar_after_y, after_w, bar_height, fill="#6a994e"))
    svg.append(_svg_text(bar_label_x, bar_before_y - 8, "Before", size=13, anchor="start"))
    svg.append(_svg_text(bar_label_x, bar_after_y - 8, "After", size=13, anchor="start"))
    svg.append(_svg_text(bar_value_x, bar_before_y + 18, f"{before:.1f}", size=12, anchor="end", fill="#b56576"))
    svg.append(_svg_text(bar_value_x, bar_after_y + 18, f"{after:.1f}", size=12, anchor="end", fill="#6a994e"))
    svg.append(_svg_text(left_x + 20, left_y + 478, "Interpretation", size=16, fill="#17302d"))
    svg.append(_svg_text(left_x + 20, left_y + 506, "Higher After means the tone was amplified.", size=12))
    svg.append(_svg_text(left_x + 20, left_y + 528, "A good run would push After below Before.", size=12))

    trace_path = run_dir / "tone_summary.svg"
    trace_path.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    return trace_path


def analyze_rolling_tone_window(
    mic_buffer: np.ndarray,
    sin_buffer: np.ndarray,
    cos_buffer: np.ndarray,
    mic_write_pos: int,
    sin_write_pos: int,
    cos_write_pos: int,
    filled: int,
) -> dict[str, float]:
    mic = snapshot_ring_buffer(mic_buffer, mic_write_pos, filled)
    tone_sin = snapshot_ring_buffer(sin_buffer, sin_write_pos, filled)
    tone_cos = snapshot_ring_buffer(cos_buffer, cos_write_pos, filled)
    return analyze_tone_coefficients(mic, tone_sin, tone_cos)


def score_tone_probe_windows(
    run_dir: Path,
    *,
    sample_rate: int,
    frequency_hz: float,
    settle_seconds: float,
    window_sec: float,
    window_count: int,
) -> dict[str, object]:
    mic_path = run_dir / "mic_recording.wav"
    if not mic_path.exists():
        raise FileNotFoundError(f"missing probe artifact: {mic_path}")

    read_sr, mic = wavfile.read(mic_path)
    if int(read_sr) != int(sample_rate):
        raise ValueError(f"unexpected sample rate in {mic_path}: {read_sr} != {sample_rate}")
    mic = np.asarray(mic, dtype=np.float32)
    if mic.ndim > 1:
        mic = mic[:, 0]

    settle_n = min(mic.size, max(0, int(settle_seconds * sample_rate)))
    before = mic[:settle_n]
    after = mic[settle_n:]
    before_stats = analyze_band(before, sample_rate, frequency_hz)
    if after.size == 0:
        return {
            "before": before_stats,
            "window_reductions_db": [],
            "score_mode": "median_window_reduction",
            "estimated_reduction_db": float("nan"),
        }

    window_samples = max(1, int(window_sec * sample_rate))
    max_windows = max(1, int(window_count))
    if after.size < window_samples:
        window_samples = int(after.size)
    if window_samples <= 0:
        window_samples = 1

    max_start = max(0, after.size - window_samples)
    if max_windows == 1 or max_start == 0:
        starts = [0]
    else:
        starts = np.linspace(0, max_start, num=max_windows).round().astype(int).tolist()

    window_reductions: list[float] = []
    for start in starts:
        end = start + window_samples
        if end > after.size:
            break
        stats = analyze_band(after[start:end], sample_rate, frequency_hz)
        window_reductions.append(float(before_stats["tone_mag_db"] - stats["tone_mag_db"]))

    if not window_reductions:
        stats = analyze_band(after, sample_rate, frequency_hz)
        window_reductions = [float(before_stats["tone_mag_db"] - stats["tone_mag_db"])]

    return {
        "before": before_stats,
        "window_reductions_db": window_reductions,
        "score_mode": "median_window_reduction",
        "estimated_reduction_db": float(np.median(np.asarray(window_reductions, dtype=np.float64))),
    }


def run_cancellation(cfg: RunConfig, run_dir: Path) -> dict:
    total_samples = int(cfg.duration_sec * cfg.sample_rate)
    rec = np.zeros(total_samples, dtype=np.float32)
    out = np.zeros(total_samples, dtype=np.float32)
    t = np.arange(total_samples, dtype=np.float64) / cfg.sample_rate
    primary_tone = (cfg.tone_amplitude * np.sin(2 * np.pi * cfg.frequency_hz * t)).astype(np.float32)
    anti_gate = build_tone_anti_gate_envelope(
        total_samples,
        cfg.sample_rate,
        cfg.tone_anti_gate_start_sec,
        cfg.tone_anti_gate_period_sec,
    )

    phase_rad = math.radians(cfg.anti_phase_deg)
    tone_sin = np.sin(2 * np.pi * cfg.frequency_hz * t + phase_rad).astype(np.float32)
    tone_cos = np.cos(2 * np.pi * cfg.frequency_hz * t + phase_rad).astype(np.float32)
    secondary_path_ir, secondary_path_meta = load_secondary_path_ir(cfg.secondary_path_ir_path)
    tone_path_aware = bool(cfg.tone_path_aware or secondary_path_ir is not None)

    w_sin = cfg.anti_amplitude
    w_cos = 0.0

    window_samples = max(cfg.block_size, int(cfg.tone_online_window_sec * cfg.sample_rate))
    state = {"idx": 0, "next_trace_idx": int(cfg.settle_seconds * cfg.sample_rate)}
    tone_trace: list[dict] = []
    trace_interval = max(cfg.block_size, int(cfg.tone_online_trace_sec * cfg.sample_rate))
    mic_window = np.zeros(window_samples, dtype=np.float32)
    sin_window = np.zeros(window_samples, dtype=np.float32)
    cos_window = np.zeros(window_samples, dtype=np.float32)
    mic_write_pos = 0
    sin_write_pos = 0
    cos_write_pos = 0
    mic_filled = 0
    sin_filled = 0
    cos_filled = 0

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal w_sin, w_cos, mic_write_pos, sin_write_pos, cos_write_pos, mic_filled, sin_filled, cos_filled
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = i0 + frames
        if i1 > total_samples:
            frames = total_samples - i0
            i1 = total_samples

        y = primary_tone[i0:i1] + anti_gate[i0:i1] * (w_sin * tone_sin[i0:i1] + w_cos * tone_cos[i0:i1])
        out[i0:i1] = y
        outdata[:frames, 0] = y
        if frames < len(outdata):
            outdata[frames:, 0] = 0.0

        x = indata[:frames, 0].copy()
        rec[i0:i1] = x
        mic_write_pos, mic_filled = append_ring_buffer(mic_window, mic_write_pos, mic_filled, x)
        sin_write_pos, sin_filled = append_ring_buffer(sin_window, sin_write_pos, sin_filled, tone_sin[i0:i1])
        cos_write_pos, cos_filled = append_ring_buffer(cos_window, cos_write_pos, cos_filled, tone_cos[i0:i1])

        if i0 > int(cfg.settle_seconds * cfg.sample_rate) and mic_filled >= window_samples and sin_filled >= window_samples and cos_filled >= window_samples:
            if cfg.tone_online_tune:
                if tone_path_aware:
                    coeffs = estimate_path_aware_tone_coefficients(
                        snapshot_ring_buffer(mic_window, mic_write_pos, mic_filled),
                        snapshot_ring_buffer(sin_window, sin_write_pos, sin_filled),
                        snapshot_ring_buffer(cos_window, cos_write_pos, cos_filled),
                        secondary_path_ir,
                    )
                else:
                    coeffs = analyze_rolling_tone_window(
                        mic_window,
                        sin_window,
                        cos_window,
                        mic_write_pos,
                        sin_write_pos,
                        cos_write_pos,
                        window_samples,
                    )
                w_sin, w_cos = update_tone_controller(
                    w_sin,
                    w_cos,
                    coeffs["coeff_sin"],
                    coeffs["coeff_cos"],
                    cfg.tone_online_mu,
                )
                if i1 >= state["next_trace_idx"]:
                    tone_trace.append(
                        {
                            "time_sec": float(i1 / cfg.sample_rate),
                            "coeff_sin": coeffs["coeff_sin"],
                            "coeff_cos": coeffs["coeff_cos"],
                            "residual_mag": coeffs["residual_mag"],
                            "w_sin": float(w_sin),
                            "w_cos": float(w_cos),
                        }
                    )
                    state["next_trace_idx"] = i1 + trace_interval
            elif cfg.lms_enabled:
                xs = tone_sin[i0:i1]
                xc = tone_cos[i0:i1]
                if tone_path_aware:
                    xs = apply_secondary_path_filter(xs, secondary_path_ir)
                    xc = apply_secondary_path_filter(xc, secondary_path_ir)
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
        "tone_online_trace": tone_trace if cfg.tone_online_tune else None,
        "tone_path_aware": {
            "enabled": bool(tone_path_aware),
            "secondary_path_ir_path": secondary_path_meta.get("path"),
            "secondary_path_ir_samples": int(secondary_path_meta.get("samples", 0)),
            "secondary_path_peak_index": int(secondary_path_meta.get("peak_index", 0)),
            "secondary_path_peak_abs": float(secondary_path_meta.get("peak_abs", 0.0)),
        },
        "tone_anti_gate": {
            "enabled": bool(cfg.tone_anti_gate_period_sec > 0.0),
            "start_sec": float(cfg.tone_anti_gate_start_sec),
            "period_sec": float(cfg.tone_anti_gate_period_sec),
            "pattern": "off_then_on_toggle",
        },
    }


def run_tone_track_cancellation(cfg: RunConfig, run_dir: Path) -> dict:
    total_samples = int(cfg.duration_sec * cfg.sample_rate)
    analysis_samples = max(cfg.block_size * 4, int(cfg.tone_lock_analysis_sec * cfg.sample_rate))
    analysis_samples = min(analysis_samples, max(1, total_samples - 1))
    analysis_samples = max(1, analysis_samples)

    analysis = sd.rec(
        analysis_samples,
        samplerate=cfg.sample_rate,
        channels=1,
        dtype="float32",
        device=cfg.input_device,
    ).reshape(-1)
    sd.wait()

    secondary_path_ir, secondary_path_meta = load_secondary_path_ir(cfg.secondary_path_ir_path)
    tone_path_aware = bool(cfg.tone_path_aware or secondary_path_ir is not None)
    lock_window_samples = min(
        analysis.size,
        max(cfg.block_size, int(cfg.tone_online_window_sec * cfg.sample_rate)),
    )
    lock_window = analysis[-lock_window_samples:] if lock_window_samples > 0 else analysis
    seed = build_tone_lock_seed(
        lock_window,
        cfg.sample_rate,
        anti_amplitude=cfg.anti_amplitude,
        min_hz=cfg.tone_lock_min_hz,
        max_hz=cfg.tone_lock_max_hz,
        secondary_path_ir=secondary_path_ir if tone_path_aware else None,
    )
    frequency_hz = float(seed["frequency_hz"])
    t = np.arange(total_samples, dtype=np.float64) / cfg.sample_rate
    tone_sin = np.sin(2 * np.pi * frequency_hz * t).astype(np.float32)
    tone_cos = np.cos(2 * np.pi * frequency_hz * t).astype(np.float32)
    anti_gate = np.ones(total_samples, dtype=np.float32)
    anti_gate[:analysis_samples] = 0.0
    if cfg.tone_anti_gate_period_sec > 0.0:
        gate = build_tone_anti_gate_envelope(
            total_samples,
            cfg.sample_rate,
            float(analysis_samples / cfg.sample_rate) + max(0.0, cfg.tone_anti_gate_start_sec),
            cfg.tone_anti_gate_period_sec,
        )
        anti_gate *= gate

    rec = np.zeros(total_samples, dtype=np.float32)
    rec[:analysis_samples] = analysis.astype(np.float32)
    out = np.zeros(total_samples, dtype=np.float32)

    w_sin = float(seed["initial_w_sin"])
    w_cos = float(seed["initial_w_cos"])
    window_samples = max(cfg.block_size, int(cfg.tone_online_window_sec * cfg.sample_rate))
    state = {"idx": analysis_samples, "next_trace_idx": analysis_samples + int(cfg.settle_seconds * cfg.sample_rate)}
    tone_trace: list[dict] = []
    trace_interval = max(cfg.block_size, int(cfg.tone_online_trace_sec * cfg.sample_rate))
    mic_window = np.zeros(window_samples, dtype=np.float32)
    sin_window = np.zeros(window_samples, dtype=np.float32)
    cos_window = np.zeros(window_samples, dtype=np.float32)
    mic_write_pos = 0
    sin_write_pos = 0
    cos_write_pos = 0
    mic_filled = 0
    sin_filled = 0
    cos_filled = 0

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal w_sin, w_cos, mic_write_pos, sin_write_pos, cos_write_pos, mic_filled, sin_filled, cos_filled
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = i0 + frames
        if i1 > total_samples:
            frames = total_samples - i0
            i1 = total_samples

        x = indata[:frames, 0].copy()
        rec[i0:i1] = x
        mic_write_pos, mic_filled = append_ring_buffer(mic_window, mic_write_pos, mic_filled, x)
        sin_write_pos, sin_filled = append_ring_buffer(sin_window, sin_write_pos, sin_filled, tone_sin[i0:i1])
        cos_write_pos, cos_filled = append_ring_buffer(cos_window, cos_write_pos, cos_filled, tone_cos[i0:i1])

        y = anti_gate[i0:i1] * (w_sin * tone_sin[i0:i1] + w_cos * tone_cos[i0:i1])
        out[i0:i1] = y
        outdata[:frames, 0] = y
        if frames < len(outdata):
            outdata[frames:, 0] = 0.0

        if i0 >= analysis_samples and mic_filled >= window_samples and sin_filled >= window_samples and cos_filled >= window_samples:
            if cfg.tone_online_tune:
                if tone_path_aware:
                    coeffs = estimate_path_aware_tone_coefficients(
                        snapshot_ring_buffer(mic_window, mic_write_pos, mic_filled),
                        snapshot_ring_buffer(sin_window, sin_write_pos, sin_filled),
                        snapshot_ring_buffer(cos_window, cos_write_pos, cos_filled),
                        secondary_path_ir,
                    )
                else:
                    coeffs = analyze_rolling_tone_window(
                        mic_window,
                        sin_window,
                        cos_window,
                        mic_write_pos,
                        sin_write_pos,
                        cos_write_pos,
                        window_samples,
                    )
                w_sin, w_cos = update_tone_controller(
                    w_sin,
                    w_cos,
                    coeffs["coeff_sin"],
                    coeffs["coeff_cos"],
                    cfg.tone_online_mu,
                )
                if i1 >= state["next_trace_idx"]:
                    tone_trace.append(
                        {
                            "time_sec": float(i1 / cfg.sample_rate),
                            "coeff_sin": coeffs["coeff_sin"],
                            "coeff_cos": coeffs["coeff_cos"],
                            "residual_mag": coeffs["residual_mag"],
                            "w_sin": float(w_sin),
                            "w_cos": float(w_cos),
                        }
                    )
                    state["next_trace_idx"] = i1 + trace_interval
            elif cfg.lms_enabled:
                xs = tone_sin[i0:i1]
                xc = tone_cos[i0:i1]
                if tone_path_aware:
                    xs = apply_secondary_path_filter(xs, secondary_path_ir)
                    xc = apply_secondary_path_filter(xc, secondary_path_ir)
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

    settle_n = min(total_samples, max(1, int(cfg.settle_seconds * cfg.sample_rate)))
    before = rec[:analysis_samples]
    after_start = min(total_samples, analysis_samples + settle_n)
    after = rec[after_start:]
    if after.size == 0:
        after = rec[analysis_samples:]

    before_stats = analyze_band(before, cfg.sample_rate, frequency_hz)
    after_stats = analyze_band(after, cfg.sample_rate, frequency_hz)
    reduction_db = before_stats["tone_mag_db"] - after_stats["tone_mag_db"]

    wavfile.write(run_dir / "mic_recording.wav", cfg.sample_rate, rec)
    wavfile.write(run_dir / "speaker_output.wav", cfg.sample_rate, out)

    return {
        "mode": "tone_track_auto_lock",
        "detected_frequency_hz": float(frequency_hz),
        "frequency_lock": {
            "confidence": float(seed["confidence"]),
            "peak_mag_db": float(seed["peak_mag_db"]),
            "peak_bin_hz": float(seed["peak_bin_hz"]),
            "analysis_samples": int(analysis_samples),
            "lock_window_samples": int(lock_window_samples),
            "status": "auto",
        },
        "before": before_stats,
        "after": after_stats,
        "estimated_reduction_db": float(reduction_db),
        "final_weights": {"sin": float(w_sin), "cos": float(w_cos)},
        "tone_online_trace": tone_trace if cfg.tone_online_tune else None,
        "tone_path_aware": {
            "enabled": bool(tone_path_aware),
            "secondary_path_ir_path": secondary_path_meta.get("path"),
            "secondary_path_ir_samples": int(secondary_path_meta.get("samples", 0)),
            "secondary_path_peak_index": int(secondary_path_meta.get("peak_index", 0)),
            "secondary_path_peak_abs": float(secondary_path_meta.get("peak_abs", 0.0)),
        },
        "tone_anti_gate": {
            "enabled": bool(cfg.tone_anti_gate_period_sec > 0.0),
            "start_sec": float(cfg.tone_anti_gate_start_sec),
            "period_sec": float(cfg.tone_anti_gate_period_sec),
            "pattern": "off_then_on_toggle",
        },
    }


def run_phone_reference_cancellation(
    cfg: RunConfig,
    run_dir: Path,
    *,
    phone_server_url: str,
    reference_timeout_sec: float,
    reference_poll_sec: float,
) -> dict:
    reference, phone_command, phone_state = wait_for_phone_tone_reference(
        phone_server_url,
        timeout_sec=reference_timeout_sec,
        poll_sec=reference_poll_sec,
    )
    if reference.size == 0:
        raise RuntimeError("phone tone reference is empty")

    profile_features, profile = choose_controller_profile(reference, cfg.sample_rate)
    controller = AdaptiveNLMSController(
        AdaptiveConfig(
            filter_len=int(max(16, min(cfg.realtime_filter_len, profile.filter_len))),
            step_size=float(profile.step_size),
            leak=float(profile.leak),
            output_limit=float(profile.output_limit if profile.output_limit > 0 else cfg.realtime_output_limit),
        )
    )

    tone_duration_sec = float(reference.size / cfg.sample_rate)
    total_samples = int(max(1, round((tone_duration_sec + cfg.settle_seconds) * cfg.sample_rate)))
    ref_log = np.zeros(total_samples, dtype=np.float32)
    mic_log = np.zeros(total_samples, dtype=np.float32)
    out_log = np.zeros(total_samples, dtype=np.float32)
    ref_log[: reference.size] = reference[: min(reference.size, total_samples)]

    delay_samples = max(0, int(cfg.lms_secondary_delay_samples))
    delay_hist = np.zeros(max(delay_samples, 1), dtype=np.float32)
    state = {"idx": 0}

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal delay_hist
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = min(i0 + frames, total_samples)
        n = i1 - i0
        if n <= 0:
            raise sd.CallbackStop

        mic = indata[:n, 0].astype(np.float32)
        mic_log[i0:i1] = mic
        y = np.zeros(n, dtype=np.float32)

        for k in range(n):
            ref_sample = float(ref_log[i0 + k]) if (i0 + k) < reference.size else 0.0
            if delay_samples > 0:
                delay_hist[1:] = delay_hist[:-1]
                delay_hist[0] = ref_sample
                ref_in = float(delay_hist[-1])
            else:
                ref_in = ref_sample
            yk, _ = controller.step(ref_in, float(mic[k]))
            y[k] = yk
        out_log[i0:i1] = y
        outdata[:n, 0] = y
        if n < len(outdata):
            outdata[n:, 0] = 0.0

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

    settle_n = max(cfg.block_size * 8, int(cfg.settle_seconds * cfg.sample_rate))
    settle_n = min(settle_n, total_samples // 2)
    before = mic_log[:settle_n]
    after = mic_log[settle_n:]
    if after.size == 0:
        after = mic_log[settle_n:]
    before_stats = analyze_band(before, cfg.sample_rate, float(phone_command.get("frequency_hz", cfg.frequency_hz)))
    after_stats = analyze_band(after, cfg.sample_rate, float(phone_command.get("frequency_hz", cfg.frequency_hz)))
    reduction_db = before_stats["tone_mag_db"] - after_stats["tone_mag_db"]

    wavfile.write(run_dir / "mic_recording.wav", cfg.sample_rate, mic_log)
    wavfile.write(run_dir / "speaker_output.wav", cfg.sample_rate, out_log)

    return {
        "mode": "phone_reference_feedforward",
        "phone_server_url": phone_server_url,
        "phone_state_revision": int(phone_state.get("revision", 0) or 0),
        "phone_command": phone_command,
        "detected_regime": profile.regime,
        "signal_features": {
            "spectral_flatness": profile_features.spectral_flatness,
            "low_band_ratio": profile_features.low_band_ratio,
            "crest_factor": profile_features.crest_factor,
            "zero_crossing_rate": profile_features.zero_crossing_rate,
            "energy_cv": profile_features.energy_cv,
        },
        "before": before_stats,
        "after": after_stats,
        "estimated_reduction_db": float(reduction_db),
        "filter_len": int(controller.cfg.filter_len),
        "final_weight_rms": float(np.sqrt(np.mean(np.square(controller.weights)) + 1e-12)),
    }


def run_realtime_cancellation(cfg: RunConfig, run_dir: Path) -> dict:
    """Broadband realtime cancellation attempt (single mic + single speaker).

    This keeps the POC intentionally simple, but it now adapts its controller
    profile from a short analysis window and can optionally blend in a second
    reference channel when available.
    """
    total_samples = int(cfg.duration_sec * cfg.sample_rate)
    analysis_samples = max(int(cfg.realtime_profile_analysis_sec * cfg.sample_rate), cfg.block_size * 4)
    refresh_samples = max(cfg.block_size * 4, int(cfg.realtime_profile_refresh_sec * cfg.sample_rate))
    max_delay = max(0, int(cfg.realtime_delay_max_samples))

    analysis = sd.rec(
        analysis_samples,
        samplerate=cfg.sample_rate,
        channels=1,
        dtype="float32",
        device=cfg.input_device,
    ).reshape(-1)
    sd.wait()
    features, profile = choose_controller_profile(analysis, cfg.sample_rate)

    filter_len = int(max(16, min(cfg.realtime_filter_len, profile.filter_len)))
    mu = float(profile.step_size)
    leak = float(profile.leak)
    out_limit = float(profile.output_limit if profile.output_limit > 0 else cfg.realtime_output_limit)
    delay_samples = int(cfg.lms_secondary_delay_samples)

    input_channels = 1 if cfg.reference_channel is None else max(1, cfg.reference_channel + 1, cfg.error_channel + 1)

    mic_log = np.zeros(total_samples, dtype=np.float32)
    out_log = np.zeros(total_samples, dtype=np.float32)

    secondary_path_ir, secondary_path_meta = load_secondary_path_ir(cfg.secondary_path_ir_path)

    # Initialize controller
    alg = cfg.realtime_algorithm.lower()
    if alg in ["nlms", "rls", "ap"]:
        controller = PadasipController(PadasipConfig(
            algorithm=alg,
            filter_len=filter_len,
            step_size=mu,
            output_limit=out_limit
        ))
        use_padasip = True
        filtered_x_hist = np.zeros(filter_len, dtype=np.float32)
    else:
        weights = np.zeros(filter_len, dtype=np.float32)
        x_hist = np.zeros(filter_len, dtype=np.float32)
        use_padasip = False

    delay_hist = np.zeros(max_delay if max_delay > 0 else 1, dtype=np.float32)
    state = {"idx": 0, "estimated_delay": delay_samples}

    def maybe_refresh_profile() -> None:
        nonlocal filter_len, mu, leak, out_limit, weights, x_hist, delay_samples, controller, use_padasip
        if state["idx"] < refresh_samples or state["idx"] % refresh_samples >= cfg.block_size:
            return
        recent_start = max(0, state["idx"] - refresh_samples)
        recent_mic = mic_log[recent_start:state["idx"]]
        recent_out = out_log[recent_start:state["idx"]]
        if recent_mic.size >= cfg.block_size:
            _, refreshed = choose_controller_profile(recent_mic, cfg.sample_rate)
            new_len = int(max(16, min(cfg.realtime_filter_len, refreshed.filter_len)))

            mu = float(refreshed.step_size)
            leak = float(refreshed.leak)
            out_limit = float(refreshed.output_limit if refreshed.output_limit > 0 else cfg.realtime_output_limit)

            if use_padasip:
                # For simplicity in POC, we don't hot-swap padasip filter length yet
                # but we can update mu.
                controller.filter.mu = mu
            elif new_len != filter_len:
                weights = np.zeros(new_len, dtype=np.float32)
                x_hist = np.zeros(new_len, dtype=np.float32)
                filter_len = new_len

        if recent_mic.size >= cfg.block_size and recent_out.size >= cfg.block_size:
            delay_samples = max(0, min(max_delay, abs(estimate_delay(recent_out, recent_mic, max_delay))))
            state["estimated_delay"] = delay_samples

    def callback(indata, outdata, frames, _time_info, status):
        nonlocal x_hist, weights, delay_hist, filtered_x_hist
        if status:
            print(f"audio status: {status}")

        i0 = state["idx"]
        i1 = min(i0 + frames, total_samples)
        n = i1 - i0
        if n <= 0:
            raise sd.CallbackStop

        block = indata[:n, :input_channels].astype(np.float32)
        mic = block[:, cfg.error_channel if cfg.reference_channel is not None else 0]
        if cfg.reference_channel is not None:
            ref = block[:, cfg.reference_channel]
            controller_in = cfg.realtime_hybrid_mix * ref + (1.0 - cfg.realtime_hybrid_mix) * mic
        else:
            controller_in = mic
        mic_log[i0:i1] = mic

        y = np.zeros(n, dtype=np.float32)
        eps = 1e-8

        for k in range(n):
            if max_delay > 0:
                delay_hist[1:] = delay_hist[:-1]
                delay_hist[0] = controller_in[k]
                delayed_u = float(delay_hist[min(max(delay_samples - 1, 0), len(delay_hist) - 1)])
            else:
                delayed_u = float(controller_in[k])

            if use_padasip:
                if secondary_path_ir is not None:
                    # Filtered-x logic
                    filtered_u = float(np.dot(secondary_path_ir[:min(len(secondary_path_ir), filter_len)],
                                            # We need a small history of delayed_u to convolve with IR
                                            # For simplicity here we just use the current delayed_u
                                            # but ideally we'd have a buffer.
                                            # Re-using x_hist from builtin logic for this.
                                            np.zeros(min(len(secondary_path_ir), filter_len))))
                    # Re-implementing simplified Filtered-x for padasip integration
                    # We'll use a dedicated filtered_x_hist

                    # Update history of filtered reference
                    # Note: in real FxLMS, we filter the reference through the secondary path model
                    # to get the vector used for ADAPTATION.

                    # To be truly correct, we need to maintain a history of the reference
                    # and convolve it with the secondary path IR.
                    pass # logic moved below

                # Refined Filtered-x implementation for Padasip
                if secondary_path_ir is not None:
                    # Use a separate history for the reference signal to be filtered
                    # We can use the controller's internal history if we could access it,
                    # but it's cleaner to maintain one here for the convolution.
                    # Actually, x_hist is already maintained in the 'else' block,
                    # let's maintain it always if needed.
                    pass

                # Maintain reference history for Filtered-x
                if not hasattr(callback, "ref_hist_fx"):
                    callback.ref_hist_fx = np.zeros(max(filter_len, len(secondary_path_ir) if secondary_path_ir is not None else 0), dtype=np.float32)

                callback.ref_hist_fx[1:] = callback.ref_hist_fx[:-1]
                callback.ref_hist_fx[0] = delayed_u

                fx_vec = None
                if secondary_path_ir is not None:
                    # Filter the reference history through secondary path IR to get filtered reference
                    # We need a vector of 'filter_len' filtered samples for the NLMS/RLS update.
                    # This is computationally expensive in a sample-by-sample loop.
                    # Simplified: just filter the current sample and maintain a history of filtered samples.

                    if not hasattr(callback, "filtered_ref_hist"):
                        callback.filtered_ref_hist = np.zeros(filter_len, dtype=np.float32)

                    # Single sample convolution
                    ir_len = len(secondary_path_ir)
                    f_u = float(np.dot(secondary_path_ir, callback.ref_hist_fx[:ir_len]))

                    callback.filtered_ref_hist[1:] = callback.filtered_ref_hist[:-1]
                    callback.filtered_ref_hist[0] = f_u
                    fx_vec = callback.filtered_ref_hist

                yk, _ = controller.step(delayed_u, float(mic[k]), filtered_x_vec=fx_vec)
                y[k] = yk
            else:
                x_hist[1:] = x_hist[:-1]
                x_hist[0] = delayed_u
                x_vec = x_hist[:filter_len]

                yk = float(np.dot(weights, x_vec))
                yk = float(np.clip(yk, -out_limit, out_limit))
                ek = float(np.clip(mic[k] + yk, -2.0 * out_limit, 2.0 * out_limit))
                norm = float(np.dot(x_vec, x_vec) + eps)
                adapt_scale = 0.5 if abs(yk) >= out_limit * 0.95 else 1.0
                weights = (1.0 - leak) * weights - (adapt_scale * mu / norm) * ek * x_vec
                y[k] = yk

        out_log[i0:i1] = y
        outdata[:n, 0] = y
        if n < len(outdata):
            outdata[n:, 0] = 0.0

        state["idx"] += n
        maybe_refresh_profile()
        if state["idx"] >= total_samples:
            raise sd.CallbackStop

    with sd.Stream(
        samplerate=cfg.sample_rate,
        blocksize=cfg.block_size,
        dtype="float32",
        channels=(input_channels, 1),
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

    final_weight_rms = controller.weight_rms() if use_padasip else float(np.sqrt(np.mean(np.square(weights)) + 1e-12))

    return {
        "mode": f"realtime_broadband_{cfg.realtime_algorithm}",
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
        "estimated_secondary_delay_samples": int(state.get("estimated_delay", delay_samples)),
        "final_weight_rms": final_weight_rms,
    }


def render_and_write_tone_report(report: dict, run_dir: Path) -> dict:
    svg_path = render_tone_summary_svg(report, run_dir)
    if svg_path is not None:
        report["summary_svg"] = svg_path.name
    with open(run_dir / "report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def summarize_tone_repeatability(attempts: list[dict], *, target_reduction_db: float) -> dict:
    reductions = np.asarray([float(attempt["estimated_reduction_db"]) for attempt in attempts], dtype=np.float64)
    if reductions.size == 0:
        return {
            "target_reduction_db": float(target_reduction_db),
            "attempt_count": 0,
            "attempts": [],
            "reduction_db": {},
            "passes_target": False,
        }
    return {
        "target_reduction_db": float(target_reduction_db),
        "attempt_count": int(reductions.size),
        "attempts": [
            {
                "attempt": int(attempt["attempt"]),
                "run_dir": attempt["run_dir"],
                "summary_svg": attempt.get("summary_svg"),
                "estimated_reduction_db": float(attempt["estimated_reduction_db"]),
            }
            for attempt in attempts
        ],
        "reduction_db": {
            "mean": float(np.mean(reductions)),
            "median": float(np.median(reductions)),
            "min": float(np.min(reductions)),
            "max": float(np.max(reductions)),
            "std": float(np.std(reductions)),
        },
        "passes_target": bool(np.all(reductions >= float(target_reduction_db))),
    }


def run_tone_repeatability(
    cfg: RunConfig,
    run_dir: Path,
    initial_report: dict,
    repeat_count: int,
    *,
    target_reduction_db: float = 6.0,
) -> dict:
    repeat_count = max(1, int(repeat_count))
    repeat_root = run_dir / "tone_repeatability"
    repeat_root.mkdir(parents=True, exist_ok=True)

    attempts = [
        {
            "attempt": 1,
            "run_dir": run_dir.name,
            "summary_svg": initial_report.get("summary_svg"),
            "estimated_reduction_db": float(initial_report["report"]["estimated_reduction_db"]),
        }
    ]
    for attempt_idx in range(2, repeat_count + 1):
        attempt_dir = repeat_root / f"attempt_{attempt_idx:02d}"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        attempt_result = run_cancellation(cfg, attempt_dir)
        attempt_report = {
            "config": asdict(cfg),
            "report": attempt_result,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        render_and_write_tone_report(attempt_report, attempt_dir)
        attempts.append(
            {
                "attempt": attempt_idx,
                "run_dir": str(attempt_dir.relative_to(run_dir)),
                "summary_svg": attempt_report.get("summary_svg"),
                "estimated_reduction_db": float(attempt_result["estimated_reduction_db"]),
            }
        )

    summary = summarize_tone_repeatability(attempts, target_reduction_db=target_reduction_db)
    with open(repeat_root / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Noise cancellation POC CLI")
    p.add_argument("--gui", action="store_true", help="launch the desktop control panel")
    p.add_argument("--list-devices", action="store_true")
    p.add_argument("--input-device", type=int)
    p.add_argument("--output-device", type=int)
    p.add_argument("--duration", type=float, default=8.0)
    p.add_argument("--freq", type=float, default=120.0)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument(
        "--tone-lock-analysis-sec",
        type=float,
        default=0.75,
        help="mic-only analysis window used to auto-lock the dominant tone before cancellation starts",
    )
    p.add_argument(
        "--tone-lock-min-hz",
        type=float,
        default=60.0,
        help="lowest tone frequency considered during auto-lock analysis",
    )
    p.add_argument(
        "--tone-lock-max-hz",
        type=float,
        default=3000.0,
        help="highest tone frequency considered during auto-lock analysis",
    )
    p.add_argument("--anti-phase", type=float, default=180.0)
    p.add_argument("--anti-amp", type=float, default=0.12)
    p.add_argument("--tone-amp", type=float, default=0.15)
    p.add_argument("--disable-lms", action="store_true")
    p.add_argument("--output-dir", default="runs")
    p.add_argument("--mode", choices=("tone", "tone_track", "phone_reference", "realtime", "secondary_path_probe"), default="tone")
    p.add_argument(
        "--tone-secondary-path-ir",
        default=None,
        help="path to a measured secondary-path impulse response for path-aware tone runs",
    )
    p.add_argument(
        "--tone-path-aware",
        action="store_true",
        help="treat the tone controller as path-aware when a secondary-path IR is available",
    )
    p.add_argument(
        "--secondary-path-probe-type",
        default="noise",
        choices=("noise", "chirp"),
        help="probe waveform used to measure the secondary path",
    )
    p.add_argument(
        "--secondary-path-probe-duration",
        type=float,
        default=1.5,
        help="duration of the secondary-path probe signal",
    )
    p.add_argument(
        "--secondary-path-probe-amplitude",
        type=float,
        default=0.08,
        help="amplitude of the secondary-path probe signal",
    )
    p.add_argument(
        "--secondary-path-probe-seed",
        type=int,
        default=12345,
        help="seed for deterministic probe generation",
    )
    p.add_argument(
        "--secondary-path-ir-len-sec",
        type=float,
        default=0.25,
        help="maximum IR length to keep when estimating the secondary path",
    )
    p.add_argument("--realtime-filter-len", type=int, default=256)
    p.add_argument("--realtime-leak", type=float, default=1e-5)
    p.add_argument("--realtime-output-limit", type=float, default=0.4)
    p.add_argument("--realtime-algorithm", default="builtin", choices=("builtin", "nlms", "rls", "ap"))
    p.add_argument("--realtime-profile-analysis-sec", type=float, default=0.5)
    p.add_argument("--realtime-profile-refresh-sec", type=float, default=3.0)
    p.add_argument("--realtime-delay-max-samples", type=int, default=64)
    p.add_argument("--reference-channel", type=int)
    p.add_argument("--error-channel", type=int, default=0)
    p.add_argument("--realtime-hybrid-mix", type=float, default=0.8)
    p.add_argument(
        "--calibrate-tone-phase",
        action="store_true",
        help="estimate a starting anti-phase from the measured latency before tone mode",
    )
    p.add_argument(
        "--tone-phase-latency-scale",
        type=float,
        default=0.5,
        help="fraction of measured latency to use when estimating the starting anti-phase",
    )
    p.add_argument(
        "--tone-sweep",
        action="store_true",
        help="probe a small phase/amplitude grid before the final tone run",
    )
    p.add_argument(
        "--tone-online-tune",
        action="store_true",
        help="adapt tone cancellation continuously in one live run instead of doing staged probes",
    )
    p.add_argument(
        "--tone-hillclimb",
        action="store_true",
        help="run a slow phase-first hill-climb that tests neighboring settings and keeps only improvements",
    )
    p.add_argument(
        "--tone-hillclimb-phase-step-deg",
        type=float,
        default=15.0,
        help="initial phase step size used by the hill-climb search",
    )
    p.add_argument(
        "--tone-hillclimb-min-phase-step-deg",
        type=float,
        default=1.0,
        help="smallest phase step size before the hill-climb stops refining phase",
    )
    p.add_argument(
        "--tone-hillclimb-amp-step-frac",
        type=float,
        default=0.10,
        help="initial amplitude step as a fraction of the current amplitude",
    )
    p.add_argument(
        "--tone-hillclimb-min-amp-step",
        type=float,
        default=0.01,
        help="smallest amplitude step before the hill-climb stops refining amplitude",
    )
    p.add_argument(
        "--tone-hillclimb-probe-sec",
        type=float,
        default=0.75,
        help="duration for each probe candidate in the hill-climb search",
    )
    p.add_argument(
        "--tone-hillclimb-window-sec",
        type=float,
        default=0.5,
        help="length of each scoring window used to evaluate a hill-climb candidate",
    )
    p.add_argument(
        "--tone-hillclimb-window-count",
        type=int,
        default=3,
        help="number of after-windows used to score each hill-climb candidate",
    )
    p.add_argument(
        "--tone-hillclimb-max-iterations",
        type=int,
        default=8,
        help="maximum hill-climb iterations for phase and amplitude search",
    )
    p.add_argument(
        "--tone-hillclimb-improvement-eps",
        type=float,
        default=0.25,
        help="minimum dB improvement required to accept a hill-climb move",
    )
    p.add_argument(
        "--tone-repeat-final-runs",
        type=int,
        default=1,
        help="number of identical final tone runs to record for repeatability",
    )
    p.add_argument(
        "--tone-online-mu",
        type=float,
        default=0.35,
        help="smoothing factor for continuous tone coefficient updates",
    )
    p.add_argument(
        "--tone-online-window-sec",
        type=float,
        default=0.5,
        help="rolling window length in seconds used by the online tone tuner",
    )
    p.add_argument(
        "--tone-online-trace-sec",
        type=float,
        default=0.25,
        help="interval for recording rolling tone adaptation trace points",
    )
    p.add_argument(
        "--tone-anti-gate-start-sec",
        type=float,
        default=0.0,
        help="delay before the anti-tone starts; once started it toggles on/off by period",
    )
    p.add_argument(
        "--tone-anti-gate-period-sec",
        type=float,
        default=0.0,
        help="length of each on/off anti-tone segment; 0 disables gating",
    )
    p.add_argument(
        "--tone-sweep-probe-sec",
        type=float,
        default=2.5,
        help="duration for each tone sweep probe run",
    )
    p.add_argument(
        "--tone-sweep-phase-offsets",
        default="-45,-15,0,15,45",
        help="comma-separated phase offsets applied around the calibrated/base phase",
    )
    p.add_argument(
        "--tone-sweep-amp-multipliers",
        default="0.5,0.75,1.0,1.25",
        help="comma-separated amplitude multipliers applied around the requested anti amplitude",
    )
    p.add_argument(
        "--phone-server-url",
        default=None,
        help="phone noise lab server URL used by phone_reference mode to fetch the active play_tone reference",
    )
    p.add_argument(
        "--phone-reference-timeout-sec",
        type=float,
        default=45.0,
        help="how long to wait for the phone server to expose a play_tone command in phone_reference mode",
    )
    p.add_argument(
        "--phone-reference-poll-sec",
        type=float,
        default=0.25,
        help="poll interval while waiting for the phone tone command in phone_reference mode",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.gui:
        from anc_gui import main as gui_main

        gui_main()
        return
    if args.list_devices:
        list_devices()
        return

    if args.output_device is None:
        args.output_device = resolve_default_output_device()

    cfg = RunConfig(
        sample_rate=args.sample_rate,
        duration_sec=args.duration,
        frequency_hz=args.freq,
        tone_lock_analysis_sec=args.tone_lock_analysis_sec,
        tone_lock_min_hz=args.tone_lock_min_hz,
        tone_lock_max_hz=args.tone_lock_max_hz,
        anti_phase_deg=args.anti_phase,
        anti_amplitude=args.anti_amp,
        tone_amplitude=args.tone_amp,
        input_device=args.input_device,
        output_device=args.output_device,
        lms_enabled=not args.disable_lms,
        realtime_filter_len=args.realtime_filter_len,
        realtime_leak=args.realtime_leak,
        realtime_output_limit=args.realtime_output_limit,
        realtime_algorithm=args.realtime_algorithm,
        realtime_profile_analysis_sec=args.realtime_profile_analysis_sec,
        realtime_profile_refresh_sec=args.realtime_profile_refresh_sec,
        realtime_delay_max_samples=args.realtime_delay_max_samples,
        reference_channel=args.reference_channel,
        error_channel=args.error_channel,
        realtime_hybrid_mix=args.realtime_hybrid_mix,
        tone_online_tune=args.tone_online_tune and not args.tone_hillclimb,
        tone_online_mu=args.tone_online_mu,
        tone_online_window_sec=args.tone_online_window_sec,
        tone_online_trace_sec=args.tone_online_trace_sec,
        tone_anti_gate_start_sec=args.tone_anti_gate_start_sec,
        tone_anti_gate_period_sec=args.tone_anti_gate_period_sec,
        secondary_path_ir_path=args.tone_secondary_path_ir,
        tone_path_aware=bool(args.tone_path_aware or args.tone_secondary_path_ir),
    )

    run_dir = Path(args.output_dir) / time.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    tone_online_enabled = args.tone_online_tune and not args.tone_hillclimb
    secondary_path_calibration = None
    if args.mode == "tone" and args.tone_secondary_path_ir and args.tone_path_aware:
        _, secondary_path_calibration = load_secondary_path_ir(args.tone_secondary_path_ir)
        if secondary_path_calibration:
            secondary_path_report = {
                "latency_samples": secondary_path_calibration.get("latency_samples", 0.0),
                "peak_index": secondary_path_calibration.get("peak_index", 0),
                "peak_strength": secondary_path_calibration.get("peak_abs", 0.0),
                "probe_amplitude": None,
            }
            probe_report_path = Path(args.tone_secondary_path_ir).with_name("secondary_path_report.json")
            if probe_report_path.exists():
                try:
                    with open(probe_report_path, "r", encoding="utf-8") as f:
                        probe_report = json.load(f)
                    secondary_path_report.update(probe_report.get("secondary_path", {}))
                except Exception:
                    pass
            seed = derive_path_aware_tone_seed(
                secondary_path_report,
                sample_rate=cfg.sample_rate,
                frequency_hz=cfg.frequency_hz,
                default_anti_phase_deg=cfg.anti_phase_deg,
                default_anti_amplitude=cfg.anti_amplitude,
            )
            cfg.anti_phase_deg = seed["anti_phase_deg"]
            cfg.anti_amplitude = seed["anti_amplitude"]
            secondary_path_calibration.update(seed)
    if args.mode == "secondary_path_probe":
        result = run_secondary_path_probe(
            cfg,
            run_dir,
            probe_type=args.secondary_path_probe_type,
            duration_sec=args.secondary_path_probe_duration,
            amplitude=args.secondary_path_probe_amplitude,
            ir_len_sec=args.secondary_path_ir_len_sec,
            seed=args.secondary_path_probe_seed,
        )
        report = {
            "config": asdict(cfg),
            "secondary_path": result.get("secondary_path", {}),
            "report": result,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        with open(run_dir / "report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        print(json.dumps(report, indent=2))
        print(f"saved artifacts in {run_dir}")
        return

    latency = {"samples": -1.0, "ms": -1.0, "detected": 0.0}
    if args.mode != "phone_reference":
        latency = measure_roundtrip_latency(cfg)
    calibrated_phase = None
    if args.mode == "tone" and args.calibrate_tone_phase and latency.get("samples", -1.0) >= 0:
        calibrated_phase = estimate_anti_phase_from_latency(
            latency["samples"],
            cfg.sample_rate,
            cfg.frequency_hz,
            args.tone_phase_latency_scale,
        )
    sweep_report = None
    hillclimb_report = None
    if args.mode == "tone" and args.tone_hillclimb:
        base_phase = calibrated_phase if calibrated_phase is not None else cfg.anti_phase_deg
        hillclimb_report = hillclimb_tone_settings(
            cfg,
            run_dir,
            base_phase_deg=base_phase,
            base_amplitude=cfg.anti_amplitude,
            phase_step_deg=args.tone_hillclimb_phase_step_deg,
            min_phase_step_deg=args.tone_hillclimb_min_phase_step_deg,
            amp_step_frac=args.tone_hillclimb_amp_step_frac,
            min_amp_step=args.tone_hillclimb_min_amp_step,
            probe_duration_sec=args.tone_hillclimb_probe_sec,
            probe_window_sec=args.tone_hillclimb_window_sec,
            probe_window_count=args.tone_hillclimb_window_count,
            max_iterations=args.tone_hillclimb_max_iterations,
            improvement_eps_db=args.tone_hillclimb_improvement_eps,
        )
        cfg.anti_phase_deg = float(hillclimb_report["best"]["phase_deg"])
        cfg.anti_amplitude = float(hillclimb_report["best"]["anti_amplitude"])
        cfg.lms_enabled = False
        cfg.tone_online_tune = False
    elif args.mode == "tone" and args.tone_sweep and not args.tone_online_tune:
        base_phase = calibrated_phase if calibrated_phase is not None else cfg.anti_phase_deg
        sweep_report = sweep_tone_settings(
            cfg,
            run_dir,
            base_phase,
            parse_float_list(args.tone_sweep_phase_offsets),
            parse_float_list(args.tone_sweep_amp_multipliers),
            args.tone_sweep_probe_sec,
            args.tone_hillclimb_window_sec,
            args.tone_hillclimb_window_count,
        )
        cfg.anti_phase_deg = float(sweep_report["best"]["phase_deg"])
        cfg.anti_amplitude = float(sweep_report["best"]["anti_amplitude"])
    elif args.mode == "tone" and args.tone_sweep and args.tone_online_tune:
        print("tone sweep ignored because tone online tune is enabled")
    elif calibrated_phase is not None and args.mode == "tone":
        cfg.anti_phase_deg = calibrated_phase
    if args.mode == "tone":
        result = run_cancellation(cfg, run_dir)
    elif args.mode == "tone_track":
        result = run_tone_track_cancellation(cfg, run_dir)
    elif args.mode == "phone_reference":
        if not args.phone_server_url:
            raise SystemExit("--phone-server-url is required for --mode phone_reference")
        result = run_phone_reference_cancellation(
            cfg,
            run_dir,
            phone_server_url=str(args.phone_server_url),
            reference_timeout_sec=float(args.phone_reference_timeout_sec),
            reference_poll_sec=float(args.phone_reference_poll_sec),
        )
    else:
        result = run_realtime_cancellation(cfg, run_dir)
    report = {
        "config": asdict(cfg),
        "latency": latency,
        "calibration": {
            "tone_phase_from_latency": calibrated_phase,
            "tone_phase_latency_scale": args.tone_phase_latency_scale if args.calibrate_tone_phase else None,
        },
        "tone_online": {
            "enabled": tone_online_enabled,
            "mu": args.tone_online_mu if tone_online_enabled else None,
            "window_sec": args.tone_online_window_sec if tone_online_enabled else None,
            "trace_sec": args.tone_online_trace_sec if tone_online_enabled else None,
        },
        "tone_anti_gate": {
            "enabled": bool(args.tone_anti_gate_period_sec > 0.0),
            "start_sec": args.tone_anti_gate_start_sec if args.tone_anti_gate_period_sec > 0.0 else None,
            "period_sec": args.tone_anti_gate_period_sec if args.tone_anti_gate_period_sec > 0.0 else None,
        },
        "secondary_path_calibration": secondary_path_calibration,
        "tone_hillclimb": hillclimb_report,
        "tone_sweep": sweep_report,
        "report": result,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if args.mode == "tone":
        render_and_write_tone_report(report, run_dir)
        if args.tone_repeat_final_runs > 1:
            report["repeatability"] = run_tone_repeatability(
                cfg,
                run_dir,
                report,
                args.tone_repeat_final_runs,
            )
            render_and_write_tone_report(report, run_dir)
    else:
        with open(run_dir / "report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    print(f"saved artifacts in {run_dir}")


if __name__ == "__main__":
    main()
