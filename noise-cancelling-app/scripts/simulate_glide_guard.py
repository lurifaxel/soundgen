"""Compare a hypothetical raw Mac microphone guard with a modeled listening point.

Run with python -m scripts.simulate_glide_guard. The guard is observational only.
It never changes the controller or its playback.
"""

from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on import made_up_mac, rehearse_live
from noise_cancelling.always_on.follow import reading
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.first_run.checks import RUNAWAY_RATIO, RUNAWAY_UPDATES
from scripts.simulate_glide import RATE, SECONDS, WAYS, phase

DECIMATION = 12


def raw_level(live, hz: float) -> float:
    """Measure raw microphone amplitude with the existing noise margin."""
    sound, start = live.rig.mac.recent(1.0)
    heard, others = reading(sound[::DECIMATION], start // DECIMATION, RATE // DECIMATION, hz)
    return max(0.0, abs(heard) - 3 * others**0.5)


def listening_change(live, samples: np.ndarray, setting: complex, drift: float, swing: float) -> float:
    """Measure the simulated listening point using the same proxy as the glide replay."""
    own = sum(gain * live.rig.played[samples - late, speaker] for speaker, gain, late in live.rig.ways())
    wanted = -np.real(setting * 0.0028 * np.exp(1j * phase(samples, drift, swing)))
    return float(10 * np.log10(np.mean((0.7 * own - wanted) ** 2) / np.mean(wanted**2)))


def make_live(drift: float, swing: float):
    """Set up the simulated Mac and its saved setting."""
    made_up_mac.WAYS = rehearse_live.WAYS = WAYS
    live = rehearse_live.made_up({}, dead_hz=None)

    def room(samples: np.ndarray) -> np.ndarray:
        wob = np.cos(2 * np.pi * 0.37 * samples / RATE + 1) * np.cos(2 * np.pi * 120 * samples / RATE + 2)
        return 0.0028 * (np.cos(phase(samples, drift, swing)) + 0.02 * wob)

    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both))
    return live, setting


@dataclass
class Observation:
    """Collect raw guard triggers and listening-point changes without stopping playback."""

    baseline: float = 0.0
    consecutive: int = 0
    last: float = 0.0
    fired: float | None = None
    bad: list[float] = field(default_factory=list)
    worst: float = -np.inf

    def observe(self, live, setting: complex, drift: float, swing: float) -> None:
        """Take one observation from the latest controller step."""
        heard = live.rig.mac.heard_samples
        now = heard / RATE
        if now <= 3:
            self.baseline = max(self.baseline, raw_level(live, 120.0))
        tone = next((t for t in live.app.tones if t.command), None)
        if tone is None:
            self.consecutive, self.last = 0, 0.0
            return
        if now - self.last > 1.5:
            self.consecutive = 0
        level = raw_level(live, tone.hum.hz)
        self.consecutive = self.consecutive + 1 if level > RUNAWAY_RATIO * self.baseline else 0
        if self.consecutive >= RUNAWAY_UPDATES and self.fired is None:
            self.fired = round(now, 1)
        self.last = now
        if now >= 14:
            samples = np.arange(heard - RATE, heard)
            change = listening_change(live, samples, setting, drift, swing)
            self.worst = max(self.worst, change)
            if change > 0:
                self.bad.append(round(now, 1))

    def result(self, live) -> dict:
        """Summarize the observed run."""
        return {"guard_first_s": self.fired, "listening_worse_s": self.bad, "worst_db": round(self.worst, 1),
                "controller_stopped": bool(live.stopped)}


def replay(drift: float, swing: float) -> dict:
    """Observe the proposed guard without changing playback."""
    live, setting = make_live(drift, swing)
    observation = Observation()
    while live.rig.mac.heard_samples < SECONDS * RATE and not live.stopped:
        live.step()
        observation.observe(live, setting, drift, swing)
    return observation.result(live)


def main() -> None:
    for label, drift, swing in (("steady", 0, 0), ("nominal", 0.2, 0), ("swing", 0.2, 90)):
        print(label, replay(drift, swing), flush=True)


if __name__ == "__main__":
    main()
