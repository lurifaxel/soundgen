#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from anc_profiles import choose_controller_profile
from padasip_controller import PadasipConfig, PadasipController


@dataclass
class SimConfig:
    sample_rate: int = 48000
    duration_sec: float = 6.0
    tail_sec: float = 0.0
    filter_len: int = 128
    step_size: float = 0.08
    leak: float = 1e-4
    output_limit: float = 0.7
    seed: int = 123
    noise_mode: str = "blend"
    blend: float = 0.65
    pink_pole: float = 0.985
    primary_path_delay_samples: int = 24
    secondary_path_taps: int = 24
    secondary_decay: float = 0.88
    controller_mode: str = "adaptive"
    controller_algorithm: str = "builtin"
    tone_hz: float = 120.0
    tone_amplitude: float = 0.08
    tone_phase: float = 0.0
    experience_path_delay_samples: int | None = None
    experience_path_taps: int | None = None
    experience_decay: float | None = None


def pink_like_noise(rng: np.random.Generator, n: int, poles: float) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        acc = poles * acc + (1.0 - poles) * float(white[i])
        out[i] = acc
    return out


def brown_like_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        acc += float(white[i])
        out[i] = acc
    return out


def burst_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    burst_len = max(32, n // 20)
    gap_len = max(64, n // 16)
    idx = 0
    active = True
    while idx < n:
        span = burst_len if active else gap_len
        end = min(n, idx + span)
        if active:
            ramp = np.linspace(0.25, 1.0, end - idx, dtype=np.float32)
            out[idx:end] = white[idx:end] * ramp
        idx = end
        active = not active
    return out


def build_noise(cfg: SimConfig, rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    pink = pink_like_noise(rng, n, poles=cfg.pink_pole)
    brown = brown_like_noise(rng, n)
    burst = burst_noise(rng, n)
    if cfg.noise_mode == "white":
        base = white
    elif cfg.noise_mode == "pink":
        base = pink
    elif cfg.noise_mode == "brown":
        base = brown
    elif cfg.noise_mode == "burst":
        base = burst
    elif cfg.noise_mode == "silence":
        base = np.zeros(n, dtype=np.float32)
    else:
        w = float(np.clip(cfg.blend, 0.0, 1.0))
        harmonic = 0.5 * pink + 0.5 * brown
        transient = 0.6 * burst + 0.4 * white
        base = (1.0 - w) * transient + w * harmonic
    return base / (np.max(np.abs(base)) + 1e-8)


def make_secondary_path(cfg: SimConfig) -> np.ndarray:
    taps = cfg.secondary_path_taps
    h = np.zeros(taps, dtype=np.float32)
    delay = max(1, min(6, taps // 4))
    for i in range(delay, taps):
        h[i] = (cfg.secondary_decay ** (i - delay))
    h /= np.sqrt(np.sum(h * h) + 1e-12)
    return h


def _make_path(taps: int, delay: int, decay: float) -> np.ndarray:
    taps = max(1, int(taps))
    delay = max(0, min(delay, taps - 1))
    h = np.zeros(taps, dtype=np.float32)
    if delay >= taps:
        delay = taps - 1
    for i in range(delay, taps):
        h[i] = decay ** max(0, i - delay)
    h /= np.sqrt(np.sum(h * h) + 1e-12)
    return h


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x), dtype=np.float64) + 1e-12))


def _rms_db(x: np.ndarray) -> float:
    return float(20 * np.log10(_rms(x) + 1e-12))


def _peak_dbfs(x: np.ndarray) -> float:
    return float(20 * np.log10(float(np.max(np.abs(x))) + 1e-12))


def _band_power(signal: np.ndarray, sample_rate: int, max_freq: float | None = None) -> float:
    x = np.asarray(signal, dtype=np.float32)
    if x.size == 0:
        return 0.0
    window = np.hanning(len(x)).astype(np.float32)
    spectrum = np.abs(np.fft.rfft((x - float(np.mean(x))) * window)).astype(np.float64) ** 2
    freqs = np.fft.rfftfreq(len(x), d=1.0 / sample_rate)
    if max_freq is not None:
        spectrum = spectrum[freqs <= max_freq]
    return float(np.sum(spectrum))


def _band_reduction_db(baseline: np.ndarray, post: np.ndarray, sample_rate: int, max_freq: float | None) -> float:
    return float(
        10 * np.log10(_band_power(baseline, sample_rate, max_freq) + 1e-12)
        - 10 * np.log10(_band_power(post, sample_rate, max_freq) + 1e-12)
    )


def _windowed_reduction_trace(
    baseline: np.ndarray,
    post: np.ndarray,
    sample_rate: int,
    window_size: int,
    hop_size: int,
) -> list[tuple[float, float]]:
    if len(baseline) == 0 or len(post) == 0:
        return []
    trace: list[tuple[float, float]] = []
    stop = min(len(baseline), len(post))
    for start in range(0, max(1, stop - window_size + 1), hop_size):
        end = min(stop, start + window_size)
        if end - start < max(64, window_size // 4):
            continue
        reduction = _rms_db(baseline[start:end]) - _rms_db(post[start:end])
        trace.append((end / sample_rate, float(reduction)))
    return trace


def _convergence_time_sec(
    baseline: np.ndarray,
    post: np.ndarray,
    sample_rate: int,
    final_reduction_db: float,
) -> float:
    trace = _windowed_reduction_trace(
        baseline,
        post,
        sample_rate,
        window_size=max(256, sample_rate // 8),
        hop_size=max(128, sample_rate // 16),
    )
    if not trace:
        return 0.0
    target = max(0.0, final_reduction_db * 0.9)
    sustain = max(0.0, final_reduction_db * 0.8)
    for index, (t_sec, reduction) in enumerate(trace):
        if reduction < target:
            continue
        if all(other >= sustain for _, other in trace[index:]):
            return float(t_sec)
    return float(trace[-1][0])


def _tail_metrics(signal: np.ndarray, sample_rate: int, active_len: int) -> dict[str, float]:
    if active_len >= len(signal):
        return {
            "tail_rms_db": -120.0,
            "tail_peak_dbfs": -120.0,
            "tail_decay_db": 0.0,
        }
    tail = signal[active_len:]
    tail_window = max(sample_rate // 4, 1)
    tail_final = tail[-tail_window:] if len(tail) > tail_window else tail
    tail_rms_db = _rms_db(tail_final)
    tail_peak_dbfs = _peak_dbfs(tail_final)
    active_tail = signal[max(0, active_len - max(sample_rate // 4, 1)):active_len]
    tail_decay_db = _rms_db(active_tail) - tail_rms_db
    return {
        "tail_rms_db": float(tail_rms_db),
        "tail_peak_dbfs": float(tail_peak_dbfs),
        "tail_decay_db": float(tail_decay_db),
    }


def simulate_nlms_anc(cfg: SimConfig) -> dict:
    rng = np.random.default_rng(cfg.seed)
    active_n = int(cfg.duration_sec * cfg.sample_rate)
    tail_n = int(max(0.0, cfg.tail_sec) * cfg.sample_rate)
    total_n = active_n + tail_n
    ref_active = build_noise(cfg, rng, active_n)
    ref = np.concatenate([ref_active, np.zeros(tail_n, dtype=np.float32)]) if tail_n else ref_active
    primary = np.zeros(total_n, dtype=np.float32)
    if cfg.primary_path_delay_samples <= 0:
        primary[:] = ref
    else:
        delay = min(int(cfg.primary_path_delay_samples), total_n - 1)
        primary[delay:] = ref[: total_n - delay]

    h_sec = make_secondary_path(cfg)
    sec_len = len(h_sec)
    sec_use = min(sec_len, cfg.filter_len)
    anti_at_mic = np.zeros(total_n, dtype=np.float32)
    speaker_out = np.zeros(total_n, dtype=np.float32)
    control_error = np.zeros(total_n, dtype=np.float32)

    if (
        cfg.experience_path_taps is None
        and cfg.experience_path_delay_samples is None
        and cfg.experience_decay is None
    ):
        experience_h = h_sec
    else:
        experience_taps = cfg.experience_path_taps or sec_len
        experience_decay = cfg.experience_decay if cfg.experience_decay is not None else cfg.secondary_decay
        experience_delay = (
            cfg.experience_path_delay_samples
            if cfg.experience_path_delay_samples is not None
            else cfg.primary_path_delay_samples
        )
        experience_h = _make_path(experience_taps, int(experience_delay), float(experience_decay))
    exp_len = len(experience_h)
    experience_at_mic = np.zeros(total_n, dtype=np.float32)
    experience_error = np.zeros(total_n, dtype=np.float32)

    w = np.zeros(cfg.filter_len, dtype=np.float32)
    ref_hist = np.zeros(cfg.filter_len, dtype=np.float32)
    filtered_hist = np.zeros(cfg.filter_len, dtype=np.float32)
    speaker_hist = np.zeros(sec_len, dtype=np.float32)
    experience_speaker_hist = np.zeros(exp_len, dtype=np.float32)

    use_padasip = cfg.controller_algorithm.lower() in ["padasip_nlms", "padasip_rls", "padasip_ap"]
    if use_padasip:
        padasip_alg = cfg.controller_algorithm.lower().replace("padasip_", "")
        controller = PadasipController(PadasipConfig(
            algorithm=padasip_alg,
            filter_len=cfg.filter_len,
            step_size=cfg.step_size,
            output_limit=cfg.output_limit
        ))
        filtered_ref_hist = np.zeros(cfg.filter_len, dtype=np.float32)

    for i in range(total_n):
        ref_hist[1:] = ref_hist[:-1]
        ref_hist[0] = ref[i]
        x_vec = ref_hist.copy()

        filtered_hist[1:] = filtered_hist[:-1]
        filtered_hist[0] = float(np.dot(h_sec[:sec_use], ref_hist[:sec_use]))

        if cfg.controller_mode == "off":
            y = 0.0
        elif cfg.controller_mode == "tone":
            y = float(
                cfg.tone_amplitude
                * np.sin((2.0 * np.pi * cfg.tone_hz * i / cfg.sample_rate) + cfg.tone_phase)
            )
        elif use_padasip:
            # We don't easily do path-aware filtering with the standard padasip wrapper here
            # without more complex FxLMS logic, so we use it as a standard feedforward/feedback filter
            y, _ = controller.step(float(ref[i]), None) # predict only
        else:
            y = float(np.dot(w, x_vec))

        y = float(np.clip(y, -cfg.output_limit, cfg.output_limit))
        speaker_out[i] = y

        speaker_hist[1:] = speaker_hist[:-1]
        speaker_hist[0] = y
        anti = float(np.dot(h_sec, speaker_hist))
        anti_at_mic[i] = anti
        experience_speaker_hist[1:] = experience_speaker_hist[:-1]
        experience_speaker_hist[0] = y
        experience_anti = float(np.dot(experience_h, experience_speaker_hist))
        experience_at_mic[i] = experience_anti

        control_e = primary[i] + anti
        experience_e = primary[i] + experience_anti
        control_error[i] = control_e
        experience_error[i] = experience_e

        if use_padasip:
            if i < active_n:
                # Filtered-x logic for padasip simulation
                # Maintain history of filtered reference
                filtered_u = float(np.dot(h_sec, ref_hist[:sec_len]))
                filtered_ref_hist[1:] = filtered_ref_hist[:-1]
                filtered_ref_hist[0] = filtered_u

                # Manual adaptation to match simulated control loop
                # padasip: d = error_value + y_hat
                y_hat = -y
                d = float(control_e) + y_hat
                controller.filter.adapt(d, filtered_ref_hist.astype(np.float64))
        else:
            norm = float(np.dot(filtered_hist, filtered_hist) + 1e-9)
            if cfg.controller_mode == "adaptive" and i < active_n:
                w = (1.0 - cfg.leak) * w - (cfg.step_size / norm) * control_e * filtered_hist
            elif cfg.controller_mode == "adaptive":
                w = (1.0 - cfg.leak) * w

    features, profile = choose_controller_profile(ref, cfg.sample_rate)
    active_window = max(cfg.sample_rate // 2, active_n // 6 if active_n else cfg.sample_rate // 2)
    active_window = min(active_window, max(1, active_n))
    baseline = primary[:active_window]
    control_post = control_error[max(0, active_n - active_window):active_n]
    experience_post = experience_error[max(0, active_n - active_window):active_n]
    control_reduction = _rms_db(baseline) - _rms_db(control_post)
    experience_reduction = _rms_db(baseline) - _rms_db(experience_post)

    if use_padasip:
        final_weight_rms = controller.weight_rms()
        peak_weight_rms = float(np.max(np.abs(controller.filter.w)) + 1e-12)
    else:
        final_weight_rms = float(np.sqrt(np.mean(np.square(w)) + 1e-12))
        peak_weight_rms = float(np.max(np.abs(w)) + 1e-12)

    clipping_count = int(np.sum(np.abs(speaker_out[:active_n]) >= (cfg.output_limit - 1e-8)))
    saturation_ratio = float(clipping_count / max(1, active_n))
    peak_output_dbfs = _peak_dbfs(speaker_out[:active_n])
    band_metrics = {
        "lt_150hz_reduction_db": _band_reduction_db(baseline, control_post, cfg.sample_rate, 150.0),
        "lt_300hz_reduction_db": _band_reduction_db(baseline, control_post, cfg.sample_rate, 300.0),
        "lt_500hz_reduction_db": _band_reduction_db(baseline, control_post, cfg.sample_rate, 500.0),
        "full_band_reduction_db": _band_reduction_db(baseline, control_post, cfg.sample_rate, None),
    }
    residual_spectrum = np.abs(np.fft.rfft((control_post - np.mean(control_post)) * np.hanning(len(control_post)))).astype(np.float64) if len(control_post) else np.zeros(1)
    residual_spectral_spike_db = float(
        20 * np.log10(float(np.max(residual_spectrum)) + 1e-12)
        - 20 * np.log10(float(np.median(residual_spectrum)) + 1e-12)
    )
    convergence_time_sec = _convergence_time_sec(baseline, control_post, cfg.sample_rate, control_reduction)
    control_tail = _tail_metrics(control_error, cfg.sample_rate, active_n)
    experience_tail = _tail_metrics(experience_error, cfg.sample_rate, active_n)

    return {
        "config": asdict(cfg),
        "detected_regime": profile.regime,
        "signal_features": asdict(features),
        "metrics": {
            "baseline_rms_db": _rms_db(baseline),
            "control_mic_post_rms_db": _rms_db(control_post),
            "control_mic_reduction_db": float(control_reduction),
            "experience_mic_post_rms_db": _rms_db(experience_post),
            "experience_mic_reduction_db": float(experience_reduction),
            "estimated_reduction_db": float(experience_reduction),
            "final_weight_rms": final_weight_rms,
            "peak_weight_rms": peak_weight_rms,
            "weight_growth_rate_per_sec": float(peak_weight_rms / max(cfg.duration_sec, 1e-6)),
            "speaker_peak_dbfs": peak_output_dbfs,
            "speaker_clipping_count": clipping_count,
            "speaker_output_saturation_ratio": saturation_ratio,
            "convergence_time_sec": convergence_time_sec,
            "residual_spectral_spike_db": residual_spectral_spike_db,
            **band_metrics,
            **{f"control_{k}": v for k, v in control_tail.items()},
            **{f"experience_{k}": v for k, v in experience_tail.items()},
        },
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Offline ANC simulation runner")
    p.add_argument("--config", type=str)
    p.add_argument("--output", type=str, default="")
    p.add_argument("--seed", type=int, default=123)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    cfg = SimConfig(seed=args.seed)
    if args.config:
        payload = json.loads(Path(args.config).read_text(encoding="utf-8"))
        cfg = SimConfig(**payload)

    report = simulate_nlms_anc(cfg)
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
