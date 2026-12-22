"""Cancel a single tone by solving for the anti-tone, using complex phasors.

A tone ``A cos(2 pi f n / sr + phi)`` is represented by ``A e^{j phi}``, where ``n``
counts samples on one continuous clock (the phone's microphone). Phasors measured in
different windows are then comparable, and any leftover rotation is clock drift.

The controller does three things:

1. Measures the source several times with the anti-tone off, to fit its drift rate.
2. Plays a small probe tone and measures again, which gives the path from the
   anti-tone command to the microphone. The anti-tone then follows directly.
3. Keeps correcting the command, and trims its frequency to follow drift.
4. Starts over if the tone stays loud, because the calibration has gone stale.

See docs/adrs/0002-phasor-controller.md.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass, replace
from typing import Any

import numpy as np


@dataclass(frozen=True)
class Measurement:
    phasor: complex
    time_sec: float  # centre of the window, on the microphone's sample clock
    clock_id: str = ""


@dataclass(frozen=True)
class AntiToneCommand:
    amplitude: float = 0.0
    phase_rad: float = 0.0
    frequency_offset_hz: float = 0.0  # added to the nominal tone frequency


@dataclass
class PhasorConfig:
    baseline_windows: int = 6  # source-only readings used to fit the drift
    probe_amplitude: float = 0.02
    max_amplitude: float = 0.18
    step_size: float = 0.8  # fraction of the remaining error removed per update
    drift_gain: float = 0.3
    min_probe_change: float = 0.2  # probe must move the phasor by this fraction of the source
    recalibrate_ratio: float = 0.7  # residual above this fraction of the source is failure
    recalibrate_after: int = 3  # consecutive failing readings before starting over
    min_source_level: float = 0.0  # leave a tone alone if the source is quieter than this


def demodulate(samples: np.ndarray, sample_rate: int, frequency_hz: float, start_sample: int = 0) -> complex:
    """Return the tone's phasor, with phase referred to sample 0 of the clock."""
    samples = np.asarray(samples, dtype=np.float64)
    window = np.hanning(samples.size)
    n = start_sample + np.arange(samples.size)
    carrier = np.exp(-2j * math.pi * frequency_hz * n / sample_rate)
    return complex(2.0 * np.sum((samples - samples.mean()) * window * carrier) / np.sum(window))


def measurement_from_telemetry(telemetry: dict[str, Any] | None) -> Measurement | None:
    """Read the phone's target-tone telemetry. Returns None without a shared clock."""
    if not isinstance(telemetry, dict):
        return None
    keys = ("reference_phase_deg", "magnitude_dbfs", "window_start_sample", "window_sample_rate_hz", "window_sec")
    if any(not isinstance(telemetry.get(key), (int, float)) for key in keys):
        return None
    sample_rate = float(telemetry["window_sample_rate_hz"])
    if sample_rate <= 0:
        return None
    return Measurement(
        phasor=cmath.rect(10.0 ** (telemetry["magnitude_dbfs"] / 20.0), math.radians(telemetry["reference_phase_deg"])),
        time_sec=telemetry["window_start_sample"] / sample_rate + telemetry["window_sec"] / 2.0,
        clock_id=str(telemetry.get("sample_clock_id", "")),
    )


class PhasorController:
    """Feed it one fresh measurement per step; it returns the next command.

    Each measurement must come from a window that started after the previous command
    took effect. The caller is responsible for that wait.
    """

    def __init__(self, config: PhasorConfig | None = None) -> None:
        self.config = config or PhasorConfig()
        self.reset()

    def reset(self, reason: str = "start") -> None:
        self.state = "baseline"
        self.reason = reason
        self.previous: Measurement | None = None
        self.baseline: list[Measurement] = []
        self.source_drift = 0.0  # rad/s, source against the microphone clock
        self.path = 0j  # microphone phasor per unit of command, at self.previous
        self.knob = 0j
        self.offset = 0.0  # rad/s added to the anti-tone frequency
        self.source_level = 0.0
        self.bad_updates = 0

    def command(self) -> AntiToneCommand:
        return AntiToneCommand(abs(self.knob), cmath.phase(self.knob), self.offset / (2.0 * math.pi))

    def update(self, measurement: Measurement) -> AntiToneCommand:
        previous = self.previous
        if previous is not None and measurement.clock_id != previous.clock_id:
            self.reset("clock_changed")
            previous = None
        if previous is not None and measurement.time_sec <= previous.time_sec:
            self.reason = "stale"
            return self.command()
        self.previous = measurement

        if self.state == "baseline":
            self.baseline.append(measurement)
            if len(self.baseline) >= self.config.baseline_windows:
                self._fit_source()
                if self.source_level < self.config.min_source_level:
                    self.state, self.reason = "idle", "source_too_quiet"
                    return self.command()
                self.knob = complex(self.config.probe_amplitude)
                self.state, self.reason = "probe", "probing"
            return self.command()
        dt = measurement.time_sec - previous.time_sec

        if self.state == "idle":
            return self.command()
        if self.state == "probe":
            predicted = self._source_at(measurement.time_sec)
            change = measurement.phasor - predicted
            if abs(change) < self.config.min_probe_change * self.source_level:
                self.reset("probe_not_visible")
                return self.command()
            self.path = change / self.knob
            # Cancel the source as it is now; the next step corrects for drift.
            self.knob = self._limit(-predicted / self.path)
            self.state, self.reason = "track", "solved"
        else:
            self.path *= cmath.exp(1j * self.source_drift * dt)
            if abs(measurement.phasor) > self.config.recalibrate_ratio * self.source_level:
                self.bad_updates += 1
                if self.bad_updates >= self.config.recalibrate_after:
                    self.reset("recalibrate")
                    return self.command()
            else:
                self.bad_updates = 0
            corrected = self._limit(self.knob - self.config.step_size * measurement.phasor / self.path)
            if abs(corrected) > 0 and abs(self.knob) > 0:
                self.offset += self.config.drift_gain * cmath.phase(corrected / self.knob) / dt
            self.knob = corrected
            self.reason = "tracking"
        return self.command()

    def _fit_source(self) -> None:
        times = np.array([m.time_sec for m in self.baseline])
        phases = np.unwrap([cmath.phase(m.phasor) for m in self.baseline])
        self.source_drift, self.source_phase = (float(v) for v in np.polyfit(times, phases, 1))
        self.source_level = float(np.mean([abs(m.phasor) for m in self.baseline]))

    def _source_at(self, time_sec: float) -> complex:
        return cmath.rect(self.source_level, self.source_phase + self.source_drift * time_sec)

    def _limit(self, value: complex) -> complex:
        magnitude = abs(value)
        if magnitude <= self.config.max_amplitude:
            return value
        return value * (self.config.max_amplitude / magnitude)


def tone_measurements(telemetry: dict[str, Any] | None, count: int) -> list[Measurement] | None:
    """Read the target tone and the extra tones, which share one window.

    Returns None unless the phone reported all `count` tones.
    """
    if not isinstance(telemetry, dict):
        return None
    extra = telemetry.get("extra_tones") or []
    if len(extra) != count - 1:
        return None
    readings = [measurement_from_telemetry({**telemetry, **tone}) for tone in [{}, *extra]]
    return None if any(reading is None for reading in readings) else readings


class HarmonicController:
    """One PhasorController per tone, for a hum with overtones.

    Tones a few hertz or more apart do not disturb each other's one-second readings,
    so each can be solved on its own. All tones share the amplitude limit.
    """

    def __init__(self, count: int, config: PhasorConfig | None = None) -> None:
        config = config or PhasorConfig()
        per_tone = replace(
            config,
            max_amplitude=config.max_amplitude / count,
            probe_amplitude=min(config.probe_amplitude, config.max_amplitude / count),
        )
        self.tones = [PhasorController(per_tone) for _ in range(count)]

    def update(self, measurements: list[Measurement]) -> list[AntiToneCommand]:
        return [tone.update(reading) for tone, reading in zip(self.tones, measurements, strict=True)]
