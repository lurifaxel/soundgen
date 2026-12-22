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
from dataclasses import dataclass
from typing import Any, Callable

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
    probe_amplitude: float = 0.02  # loudest probe
    probe_per_source: float = 4.0  # quieter probe for a quiet tone: this times its level
    max_scatter: float = 0.35  # stay silent unless the tone is this steady while listening
    max_amplitude: float = 0.18
    step_size: float = 0.8  # fraction of the remaining error removed per update
    drift_gain: float = 0.3
    drift_min_interval_sec: float = 3.0  # quick readings are too noisy to trim frequency faster
    min_probe_change: float = 0.2  # probe must move the phasor by this fraction of the source
    recalibrate_ratio: float = 0.7  # residual above this fraction of the source is failure
    recalibrate_after: int = 3  # consecutive failing readings before starting over
    drift_trim_limit_rad: float = 0.3  # larger corrections are a changed source, not drift
    path_gain: float = 0.3  # how fast the path follows the response to each correction
    path_min_step: float = 0.05  # smallest command change, relative, worth learning from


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

    def __init__(
        self,
        config: PhasorConfig | None = None,
        known_path: Callable[[float, float, str], complex | None] | None = None,
    ) -> None:
        """`known_path(time_sec, offset_rad_s, clock_id)` is the speaker path measured
        earlier. With it the first solve needs no probe."""
        self.config = config or PhasorConfig()
        self.known_path = known_path
        self.reset()

    def reset(self, reason: str = "start") -> None:
        if reason == "recalibrate":
            self.known_path = None  # it did not work here, so probe this time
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
        self.solved_amplitude = 0.0
        self.last_level = math.inf
        self.step = 0j  # the latest change of command
        self.unchecked_path = False  # solved from a reused path that has not been heard yet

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
                if self._fit_source() > self.config.max_scatter:
                    # Keep listening, judging the most recent readings only.
                    self.baseline.pop(0)
                    self.reason = "unsteady"
                    return self.command()
                # Tune the anti-tone to the source before probing, so the probe and
                # everything after it are measured in the frame they will run in.
                self.offset = self.source_drift
                known = None
                if self.known_path is not None:
                    known = self.known_path(measurement.time_sec, self.offset, measurement.clock_id)
                if known:
                    self.path = known
                    self.knob = self._limit(-self._source_at(measurement.time_sec) / known)
                    self.solved_amplitude = abs(self.knob)
                    self.state, self.reason = "track", "reused"
                    self.unchecked_path = True
                    return self.command()
                self.knob = complex(min(self.config.probe_amplitude, self.config.probe_per_source * self.source_level))
                self.state, self.reason = "probe", "probing"
            return self.command()
        dt = measurement.time_sec - previous.time_sec

        if self.state == "probe":
            predicted = self._source_at(measurement.time_sec)
            change = measurement.phasor - predicted
            if abs(change) < self.config.min_probe_change * self.source_level:
                self.reset("probe_not_visible")
                return self.command()
            self.path = change / self.knob
            # Cancel the source as it is now; the next step corrects for drift.
            self.knob = self._limit(-predicted / self.path)
            self.solved_amplitude = abs(self.knob)
            self.state, self.reason = "track", "solved"
        else:
            # Once locked, the anti-tone turns at the source's rate, and so does the path.
            turned = cmath.exp(1j * self.source_drift * dt)
            self.path *= turned
            if self.unchecked_path:
                self.unchecked_path = False
                if self._resolve_from_first_response(measurement):
                    return self.command()
            self._learn_path(measurement.phasor - previous.phasor * turned)
            level = abs(measurement.phasor)
            # A louder residual that corrections are shrinking means the source changed.
            # The speaker's path is still good then, so only a lack of progress counts.
            failing = level > self.config.recalibrate_ratio * self.source_level and level > 0.7 * self.last_level
            self.last_level = level
            if failing:
                self.bad_updates += 1
                if self.bad_updates >= self.config.recalibrate_after:
                    self.reset("recalibrate")
                    return self.command()
            else:
                self.bad_updates = 0
            before = self.knob
            corrected = self._limit(self.knob - self.config.step_size * measurement.phasor / self.path)
            if abs(corrected) > 0 and abs(self.knob) > 0:
                turn = cmath.phase(corrected / self.knob)
                if abs(turn) < self.config.drift_trim_limit_rad:
                    self.offset += self.config.drift_gain * turn / max(dt, self.config.drift_min_interval_sec)
            self.knob = corrected
            self.step = corrected - before
            self.reason = "tracking"
        return self.command()

    def _resolve_from_first_response(self, measurement: Measurement) -> bool:
        """Use the first attempt with a reused path as a probe, and solve again.

        A reused path is only approximate. What this attempt did shows the true one.
        """
        source = self._source_at(measurement.time_sec)
        change = measurement.phasor - source
        if not 0.3 < abs(change / (self.path * self.knob)) < 3.0:
            return False  # too far off to trust the reading: correct step by step
        self.path = change / self.knob
        solved = self._limit(-source / self.path)
        self.step, self.knob = solved - self.knob, solved
        self.solved_amplitude = abs(solved)
        self.last_level = abs(measurement.phasor)
        self.reason = "refined"
        return True

    def _learn_path(self, change: complex) -> None:
        """Nudge the path towards what the last command change actually did.

        A response far from the prediction means the source changed, not the path.
        """
        if abs(self.step) <= self.config.path_min_step * abs(self.knob):
            return
        ratio = change / (self.path * self.step)
        if 0.5 < abs(ratio) < 2.0 and abs(cmath.phase(ratio)) < 1.0:
            self.path *= 1.0 + self.config.path_gain * (ratio - 1.0)

    def _fit_source(self) -> float:
        """Fit level, phase and drift. Return how far the readings stray from the fit."""
        times = np.array([m.time_sec for m in self.baseline])
        phases = np.unwrap([cmath.phase(m.phasor) for m in self.baseline])
        self.source_drift, self.source_phase = (float(v) for v in np.polyfit(times, phases, 1))
        self.source_level = float(np.mean([abs(m.phasor) for m in self.baseline]))
        strays = [abs(m.phasor - self._source_at(m.time_sec)) for m in self.baseline]
        return float(np.sqrt(np.mean(np.square(strays))) / max(self.source_level, 1e-12))

    def _source_at(self, time_sec: float) -> complex:
        return cmath.rect(self.source_level, self.source_phase + self.source_drift * time_sec)

    def _limit(self, value: complex) -> complex:
        magnitude = abs(value)
        if magnitude <= self.config.max_amplitude:
            return value
        return value * (self.config.max_amplitude / magnitude)
