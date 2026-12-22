"""Decide what anti-tone to play against one tone, one reading at a time.

1. Listen: measure the tone with the anti-tone off, to learn how its phase drifts.
2. Probe: play a small test tone. What changes at the microphone is the speaker's path,
   and the anti-tone follows from it. A path measured earlier skips this step.
3. Track: keep correcting the anti-tone, and its frequency.
4. Start over if the tone stays loud, because what was learned has gone stale.

See docs/adrs/0002-phasor-controller.md.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.listen.readings import Measurement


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
            self._listen(measurement)
        elif self.state == "probe":
            self._solve_from_probe(measurement)
        else:
            self._track(measurement, previous)
        return self.command()

    def command(self) -> AntiToneCommand:
        return AntiToneCommand(abs(self.knob), cmath.phase(self.knob), self.offset / (2.0 * math.pi))

    def reset(self, reason: str = "start") -> None:
        if reason == "recalibrate":
            self.known_path = None  # it did not work here, so probe this time
        self.state = "baseline"
        self.reason = reason
        self.previous: Measurement | None = None
        self.baseline: list[Measurement] = []
        self.source_drift = 0.0  # rad/s, source against the microphone clock
        self.path = 0j  # microphone phasor per unit of command, at self.previous
        self.knob = 0j  # the anti-tone command, as a phasor
        self.offset = 0.0  # rad/s added to the anti-tone frequency
        self.source_level = 0.0
        self.bad_updates = 0
        self.solved_amplitude = 0.0
        self.last_level = math.inf
        self.step = 0j  # the latest change of command
        self.unchecked_path = False  # solved from a reused path that has not been heard yet

    # 1. Listen

    def _listen(self, measurement: Measurement) -> None:
        self.baseline.append(measurement)
        if len(self.baseline) < self.config.baseline_windows:
            return
        if self._fit_source() > self.config.max_scatter:
            # Keep listening, judging the most recent readings only.
            self.baseline.pop(0)
            self.reason = "unsteady"
            return
        # Tune the anti-tone to the source before probing, so the probe and
        # everything after it are measured in the frame they will run in.
        self.offset = self.source_drift
        if not self._solve_from_known_path(measurement):
            self._start_probe()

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

    # 2. Solve, from a known path or from a probe

    def _solve_from_known_path(self, measurement: Measurement) -> bool:
        if self.known_path is None:
            return False
        known = self.known_path(measurement.time_sec, self.offset, measurement.clock_id)
        if not known:
            return False
        self.path = known
        self.knob = self._limit(-self._source_at(measurement.time_sec) / known)
        self.solved_amplitude = abs(self.knob)
        self.state, self.reason = "track", "reused"
        self.unchecked_path = True
        return True

    def _start_probe(self) -> None:
        self.knob = complex(min(self.config.probe_amplitude, self.config.probe_per_source * self.source_level))
        self.state, self.reason = "probe", "probing"

    def _solve_from_probe(self, measurement: Measurement) -> None:
        predicted = self._source_at(measurement.time_sec)
        change = measurement.phasor - predicted
        if abs(change) < self.config.min_probe_change * self.source_level:
            self.reset("probe_not_visible")
            return
        self.path = change / self.knob
        # Cancel the source as it is now; the next step corrects for drift.
        self.knob = self._limit(-predicted / self.path)
        self.solved_amplitude = abs(self.knob)
        self.state, self.reason = "track", "solved"

    # 3. Track

    def _track(self, measurement: Measurement, previous: Measurement) -> None:
        dt = measurement.time_sec - previous.time_sec
        # Once locked, the anti-tone turns at the source's rate, and so does the path.
        turned = cmath.exp(1j * self.source_drift * dt)
        self.path *= turned
        if self.unchecked_path:
            self.unchecked_path = False
            if self._resolve_from_first_response(measurement):
                return
        self._learn_path(measurement.phasor - previous.phasor * turned)
        if self._stopped_working(abs(measurement.phasor)):
            self.reset("recalibrate")
            return
        self._correct(measurement, dt)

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

    def _stopped_working(self, level: float) -> bool:
        # A louder residual that corrections are shrinking means the source changed.
        # The speaker's path is still good then, so only a lack of progress counts.
        failing = level > self.config.recalibrate_ratio * self.source_level and level > 0.7 * self.last_level
        self.last_level = level
        self.bad_updates = self.bad_updates + 1 if failing else 0
        return failing and self.bad_updates >= self.config.recalibrate_after

    def _correct(self, measurement: Measurement, dt: float) -> None:
        before = self.knob
        corrected = self._limit(self.knob - self.config.step_size * measurement.phasor / self.path)
        self._trim_frequency(before, corrected, dt)
        self.knob = corrected
        self.step = corrected - before
        self.reason = "tracking"

    def _trim_frequency(self, before: complex, after: complex, dt: float) -> None:
        """A command that keeps turning the same way means the frequency is slightly off."""
        if abs(after) <= 0 or abs(before) <= 0:
            return
        turn = cmath.phase(after / before)
        if abs(turn) < self.config.drift_trim_limit_rad:
            self.offset += self.config.drift_gain * turn / max(dt, self.config.drift_min_interval_sec)

    def _limit(self, value: complex) -> complex:
        magnitude = abs(value)
        if magnitude <= self.config.max_amplitude:
            return value
        return value * (self.config.max_amplitude / magnitude)
