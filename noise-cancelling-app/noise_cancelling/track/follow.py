"""Feed every new reading to the controllers and play what they answer.

Each tone keeps its own timing: after its command changes it waits until that is
audible in a whole window, while a tone still being listened to takes every new one.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable

from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.solve.controller import PhasorController


def control_tones(
    controllers: list[PhasorController],
    read_telemetry: Callable[[], dict | None],
    apply_command: Callable[[int, object], None],
    *,
    duration_sec: float,
    margin_sec: float = 0.5,
    spacing_sec: float = 0.2,
    poll_sec: float = 0.03,
    stop: Callable[[], bool] = lambda: False,
    on_step: Callable[[list[dict]], None] = lambda tones: None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Cancel for `duration_sec` or until `stop()`. Return what was seen at each step.

    `on_step` hears about each step as it happens, one entry per tone.
    """
    follower = _Follower(controllers, read_telemetry, apply_command, margin_sec, spacing_sec)
    history: list[dict] = []
    began = clock()
    while clock() - began < duration_sec and not stop():
        sleep(poll_sec)
        current = follower.read()
        if current is None:
            history.append({"t": clock() - began, "reason": "no_telemetry"})
            sleep(poll_sec * 5)
        elif follower.step(current):
            tones = [dict(tone) for tone in follower.latest]
            history.append({"t": clock() - began, "tones": tones})
            on_step(tones)
    return history


class _Follower:
    """When each tone is next due for a reading, and what was last seen of it."""

    def __init__(self, controllers, read_telemetry, apply_command, margin_sec: float, spacing_sec: float) -> None:
        self.controllers = controllers
        self.read_telemetry = read_telemetry
        self.apply_command = apply_command
        self.margin_sec = margin_sec
        self.spacing_sec = spacing_sec
        count = len(controllers)
        first = self.read()
        # Commands from an earlier call may not have taken effect yet.
        self.due = [first[2] + margin_sec if first else 0.0] * count
        self.clock_ids = [first[0][0].clock_id if first else None] * count
        waiting = {"reason": "waiting", "tone_dbfs": None, "reduction_db": None, "amplitude": 0.0,
                   "frequency_offset_hz": 0.0}
        self.latest = [dict(waiting) for _ in range(count)]

    def read(self):
        return bank_measurements(self.read_telemetry(), len(self.controllers))

    def step(self, current) -> bool:
        """Update the tones this reading is new enough for. False if there were none."""
        readings, start, _ = current
        ready = [i for i in range(len(self.controllers))
                 if readings[i].clock_id != self.clock_ids[i] or start >= self.due[i]]
        changed = [i for i in ready if self._update(i, readings[i], start)]
        if changed:
            after = self.read() or current
            for i in changed:
                self.due[i] = after[2] + self.margin_sec
        return bool(ready)

    def _update(self, i: int, measurement, start: float) -> bool:
        """Give one controller its reading. True if its command changed."""
        controller = self.controllers[i]
        tracking, source_level = controller.state == "track", controller.source_level
        before = controller.command()
        command = controller.update(measurement)
        self.apply_command(i, command)
        self.clock_ids[i] = measurement.clock_id
        self.due[i] = start + self.spacing_sec
        level = max(abs(measurement.phasor), 1e-9)
        self.latest[i] = {
            "reason": controller.reason,
            "tone_dbfs": 20.0 * math.log10(level),
            "reduction_db": 20.0 * math.log10(source_level / level) if tracking else None,
            "amplitude": command.amplitude,
            "frequency_offset_hz": command.frequency_offset_hz,
        }
        return command != before
