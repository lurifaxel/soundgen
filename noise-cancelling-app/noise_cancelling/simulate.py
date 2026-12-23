"""Simulate the phone-in-the-loop rig, so controllers can be compared without hardware.

It models what the controller actually has to cope with: a delay before a command is
heard, windows averaged by the phone, microphone noise, stale readings, and separate
clocks for the source and anti-tone speakers. All tones are phasors on the phone clock.
It does not model room reverberation changing, speaker distortion or people moving.
What the ears hear, with a head and echoes, is in `simulate_ears.py`.
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
from dataclasses import asdict, dataclass

import numpy as np

from noise_cancelling.listen.readings import Measurement
from noise_cancelling.solve.controller import AntiToneCommand, PhasorConfig, PhasorController


@dataclass
class LoopConfig:
    frequency_hz: float = 180.0
    source_level: float = 0.02  # tone amplitude at the microphone
    path_gain: float = 0.5  # microphone level per unit of anti-tone command
    path_phase_deg: float = 140.0
    source_offset_hz: float = 0.004  # source speaker clock against the phone clock
    anti_offset_hz: float = 0.001  # anti speaker clock against the phone clock
    noise_rms: float = 0.0005  # noise in one measured phasor
    window_sec: float = 1.0
    update_interval_sec: float = 4.0  # the runner waits for a window recorded after its command
    stale_probability: float = 0.1
    shared_clock: bool = True  # False: each window's phase starts at a random point
    duration_sec: float = 120.0
    seed: int = 1
    change_at_sec: float = math.inf  # the source changes once, as if moved or turned up
    change_gain: float = 1.0
    change_phase_deg: float = 0.0
    # Other places to listen, such as the ears. The controller never hears them. Each is the
    # noise there and the speaker path there, both relative to the microphone.
    elsewhere: tuple[tuple[complex, complex], ...] = ()


def run_loop(config: LoopConfig, controller_config: PhasorConfig | None = None) -> dict[str, object]:
    rng = np.random.default_rng(config.seed)
    controller = PhasorController(controller_config)
    source = cmath.rect(config.source_level, rng.uniform(-math.pi, math.pi))
    path = cmath.rect(config.path_gain, math.radians(config.path_phase_deg))
    source_rate = 2.0 * math.pi * config.source_offset_hz
    anti_rate = 2.0 * math.pi * config.anti_offset_hz

    command = AntiToneCommand()
    applied_offset_phase = 0.0  # integral of the commanded frequency offset
    now = 0.0
    last: Measurement | None = None
    reductions: list[float] = []
    elsewhere: list[list[float]] = [[] for _ in config.elsewhere]
    states: list[str] = []

    while now < config.duration_sec:
        offset_rate = 2.0 * math.pi * command.frequency_offset_hz
        start = now + config.update_interval_sec - config.window_sec
        times = start + np.linspace(0.0, config.window_sec, 33)
        source_wave = source * np.exp(1j * source_rate * times)
        source_wave = np.where(times >= config.change_at_sec, source_wave * config.change_gain *
                               cmath.exp(1j * math.radians(config.change_phase_deg)), source_wave)
        anti_phase = anti_rate * times + applied_offset_phase + offset_rate * (times - now)
        anti_wave = path * cmath.rect(command.amplitude, command.phase_rad) * np.exp(1j * anti_phase)
        residual = source_wave + anti_wave

        reductions.append(_reduction_db(residual, config.source_level))
        for (noise_there, path_there), there in zip(config.elsewhere, elsewhere, strict=True):
            heard = noise_there * source_wave + path_there * anti_wave
            there.append(_reduction_db(heard, abs(noise_there) * config.source_level))

        noise = complex(rng.normal(), rng.normal()) * config.noise_rms / math.sqrt(2.0)
        phasor = complex(np.mean(residual)) + noise
        if not config.shared_clock:
            phasor *= cmath.exp(1j * rng.uniform(-math.pi, math.pi))
        measurement = Measurement(phasor, start + config.window_sec / 2.0)
        if last is not None and rng.random() < config.stale_probability:
            measurement = last
        last = measurement

        applied_offset_phase += offset_rate * config.update_interval_sec
        now += config.update_interval_sec
        command = controller.update(measurement)
        states.append(controller.state)

    tail = reductions[len(reductions) // 2 :]
    return {
        "median_reduction_db": float(np.median(tail)),
        "worst_reduction_db": float(np.min(tail)),
        "tracking_fraction": states.count("track") / len(states),
        "reductions_db": reductions,
        "elsewhere_median_db": [float(np.median(there[len(there) // 2 :])) for there in elsewhere],
    }


def _reduction_db(heard: np.ndarray, noise_level: float) -> float:
    rms = float(np.sqrt(np.mean(np.abs(heard) ** 2)))
    return 20.0 * math.log10(noise_level / max(rms, 1e-9))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    scenarios = {
        "nominal": {},
        "no_drift": {"source_offset_hz": 0.0, "anti_offset_hz": 0.0},
        "fast_drift": {"source_offset_hz": 0.02, "anti_offset_hz": -0.01},
        "noisy": {"noise_rms": 0.003},
        "no_shared_clock": {"shared_clock": False},
    }
    summary = {}
    for name, changes in scenarios.items():
        result = run_loop(LoopConfig(seed=args.seed, **changes))
        result.pop("reductions_db")
        result.pop("elsewhere_median_db")
        summary[name] = result
    print(json.dumps({"base": asdict(LoopConfig(seed=args.seed)), "scenarios": summary}, indent=2))


if __name__ == "__main__":
    main()
