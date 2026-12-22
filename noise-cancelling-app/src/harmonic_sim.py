"""Simulate cancelling several tones at once, using actual audio samples.

Unlike `phone_loop_sim.py`, which works on phasors, this builds the microphone signal
and demodulates it with the same maths the phone uses, so tones can leak into each
other's readings. It does not model distortion or a changing room.
"""

from __future__ import annotations

import argparse
import cmath
import math

import numpy as np

try:
    from .phasor_control import AntiToneCommand, HarmonicController, Measurement, PhasorConfig, demodulate
except ImportError:  # run as a script
    from phasor_control import AntiToneCommand, HarmonicController, Measurement, PhasorConfig, demodulate

SAMPLE_RATE = 8_000


def run_harmonic_loop(
    frequencies: list[float],
    levels: list[float],
    *,
    noise_rms: float = 0.018,  # per sample; matches the noise in phone_loop_sim.py
    source_clock_ppm: float = 6.0,
    anti_clock_ppm: float = 0.0,
    step_sec: float = 4.0,
    steps: int = 40,
    seed: int = 1,
) -> dict[str, object]:
    rng = np.random.default_rng(seed)
    controller = HarmonicController(len(frequencies), PhasorConfig(min_source_level=0.001))
    sources = [cmath.rect(level, rng.uniform(-math.pi, math.pi)) for level in levels]
    paths = [cmath.rect(rng.uniform(0.3, 1.0), rng.uniform(-math.pi, math.pi)) for _ in frequencies]
    commands = [AntiToneCommand() for _ in frequencies]
    offset_phase = [0.0] * len(frequencies)
    reductions: list[list[float]] = [[] for _ in frequencies]
    total_reductions: list[float] = []

    for step in range(steps):
        start_sample = int((step * step_sec + step_sec - 1.0) * SAMPLE_RATE)
        t = (start_sample + np.arange(SAMPLE_RATE)) / SAMPLE_RATE
        signal = rng.normal(0.0, noise_rms, SAMPLE_RATE)
        source_total = np.zeros(SAMPLE_RATE)
        residual_total = np.zeros(SAMPLE_RATE)
        for i, frequency in enumerate(frequencies):
            carrier = 2 * math.pi * frequency * t
            source_drift = 2 * math.pi * frequency * source_clock_ppm * 1e-6 * t
            anti_drift = 2 * math.pi * frequency * anti_clock_ppm * 1e-6 * t
            command = commands[i]
            knob_phase = offset_phase[i] + 2 * math.pi * command.frequency_offset_hz * (t - step * step_sec)
            source_wave = np.real(sources[i] * np.exp(1j * (carrier + source_drift)))
            anti_wave = np.real(
                paths[i]
                * cmath.rect(command.amplitude, command.phase_rad)
                * np.exp(1j * (carrier + anti_drift + knob_phase))
            )
            residual = source_wave + anti_wave
            signal += residual
            source_total += source_wave
            residual_total += residual
            reductions[i].append(_db(source_wave, residual))
            offset_phase[i] += 2 * math.pi * command.frequency_offset_hz * step_sec
        total_reductions.append(_db(source_total, residual_total))

        time_sec = start_sample / SAMPLE_RATE + 0.5
        commands = controller.update(
            [Measurement(demodulate(signal, SAMPLE_RATE, f, start_sample), time_sec) for f in frequencies]
        )

    half = steps // 2
    return {
        "median_reduction_db": [float(np.median(r[half:])) for r in reductions],
        "total_reduction_db": float(np.median(total_reductions[half:])),
        "states": [tone.state for tone in controller.tones],
    }


def _db(source: np.ndarray, residual: np.ndarray) -> float:
    return 20.0 * math.log10(max(float(np.std(source)), 1e-9) / max(float(np.std(residual)), 1e-9))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fundamental-hz", type=float, default=180.0)
    parser.add_argument("--tones", type=int, default=3)
    args = parser.parse_args()
    frequencies = [args.fundamental_hz * (i + 1) for i in range(args.tones)]
    levels = [0.02 / (i + 1) for i in range(args.tones)]
    for ppm in (6.0, 20.0, 40.0):
        result = run_harmonic_loop(frequencies, levels, source_clock_ppm=ppm)
        per_tone = ", ".join(
            f"{f:.0f} Hz {db:.0f} dB" for f, db in zip(frequencies, result["median_reduction_db"], strict=True)
        )
        print(f"clocks {ppm:.0f} ppm apart: all tones {result['total_reduction_db']:.0f} dB ({per_tone})")


if __name__ == "__main__":
    main()
