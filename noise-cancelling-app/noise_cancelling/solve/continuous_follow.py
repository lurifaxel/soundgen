"""Follow drifting tones all the time: level, phase and pitch, every tenth of a second. `ContinuousFollower`.

`ear_session.follow` corrects every 0.6 s, after letting the last change settle, and `SteadyFollower` holds each
tone's level as heard in silence. A drifting hum outruns both. Here each step reads the last `WINDOW_SEC` and takes
away what our own commands, heard `DELAY_SEC` after they were sent, put into that window, so no settling is needed
(`2026-12-27_10-00` in the experiments: about twice as many recorded hums get quieter, simulated).

It trusts the speakers' paths, so it is only used where the microphone hears no anti-tone much louder than the
noise (`LOUDEST`): beyond that a path a little off reads as noise, and it made things louder in simulation. Then
`follow` carries on as usual. No tone is followed louder than `MOST` times the loudest it was in silence, and
`follow`'s runaway guard stops it all as soon as the noise seems 1.6 times that.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

import numpy as np

from noise_cancelling.solve.ear_follow import FOLLOWING, SILENT
from noise_cancelling.solve.steady_follow import SteadyFollower

WINDOW_SEC, STEP_SEC = 0.4, 0.1
CORRECTIONS_APART = 6  # steps between calls of `reaim`, so the runaway guard counts as fast as `follow`'s does
GAIN = 0.3  # of each new reading of the noise taken up
PITCH_GAIN = 0.05
PITCH_RANGE = 3.0  # rad/s from the calibrated pitch
MOST = 2.5  # times each tone's level at the start
LISTEN_SEC = 3.0  # of silence at the start: the loudest it is heard then is the level, so a swell is not a runaway
DELAY_SEC = 0.1  # from a command to the microphone hearing it. Simulated: 50 ms off costs little.
LOUDEST = 6.0  # times the noise that an anti-tone may be at the microphone for this to be used; 8 was harmful
SLIPPED = "the Mac's sound stalled"


class ContinuousFollower(SteadyFollower):
    delay_sec = DELAY_SEC

    @classmethod
    def loop(cls, rig, followers: list, seconds: float, reaim: Callable[[list], object]) -> bool:
        """Follow for `seconds`, the speakers being silent at the start. False if the desk does not suit it."""
        loudness = max((abs(f.aim @ f.paths.now) for f in followers if not f.muted), default=0.0)
        if loudness > LOUDEST:
            return False
        loop = _Loop(rig, followers, cls.delay_sec)
        for step in range(int(seconds / STEP_SEC)):
            if any(f.lost for f in followers):
                break
            loop.step()
            if step % CORRECTIONS_APART == CORRECTIONS_APART - 1:
                reaim(followers)
        return True


class _Loop:
    """What was sent and when it is heard, and each tone's noise as followed, turned back by its drift."""

    def __init__(self, rig, followers: list, delay_sec: float) -> None:
        self.rig, self.followers, self.delay = rig, followers, delay_sec
        self.sent: deque = deque(maxlen=int((WINDOW_SEC + 1.0) / STEP_SEC))  # heard from, commands, drifts
        self.before: np.ndarray | None = None
        rig.sleep(1.0)  # for what played before to die away
        loudest = np.zeros(len(followers))
        for _ in range(int(LISTEN_SEC / WINDOW_SEC)):
            rig.sleep(WINDOW_SEC)
            heard, mid = rig.mac_tones(WINDOW_SEC)
            loudest = np.maximum(loudest, np.abs(heard))
        self.held = heard * np.exp(-1j * np.array([f.drift for f in followers]) * mid)
        for follower, level in zip(followers, loudest, strict=True):
            follower.level = max(follower.level, float(level))
        self.send(mid)

    def ours(self, mid: float) -> np.ndarray:
        """What our speakers put into the window around `mid`, as far as the paths know."""
        times = np.linspace(mid - WINDOW_SEC / 2.0, mid + WINDOW_SEC / 2.0, 41)
        total = np.zeros(len(self.followers), dtype=complex)
        began = np.array([item[0] for item in self.sent])
        for time_sec, i in zip(times, np.searchsorted(began, times, side="right") - 1, strict=True):
            if i >= 0:
                _, commands, drifts = self.sent[i]
                added = np.array([c @ f.paths.now for c, f in zip(commands, self.followers, strict=True)])
                total += added * np.exp(1j * drifts * time_sec)
        return total / times.size

    def send(self, mid: float) -> None:
        for follower, level in zip(self.followers, self.held, strict=True):
            follower._play(follower.aim * level)  # holds it within the speakers' limit, and a muted tone silent
        commands = np.array([f.commands(0.0) for f in self.followers])
        drifts = np.array([f.drift for f in self.followers])
        self.rig.play(commands, drifts)
        self.sent.append((mid + WINDOW_SEC / 2.0 + self.delay, commands, drifts))

    def step(self) -> None:
        self.rig.sleep(STEP_SEC)
        heard, mid = self.rig.mac_tones(WINDOW_SEC)
        if getattr(self.rig, "slips", 0) or not np.all(np.isfinite(heard)):
            for follower in self.followers:
                follower.stop(SLIPPED)
            self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))
            return
        drift = np.array([f.drift for f in self.followers])
        noise = (heard - self.ours(mid)) * np.exp(-1j * drift * mid)
        if self.before is not None:  # noise that keeps turning means the pitch is off
            base = np.array([f.reference.drift for f in self.followers])
            change = PITCH_GAIN * np.angle(noise * np.conj(self.before)) / STEP_SEC
            trimmed = np.clip(drift + change, base - PITCH_RANGE, base + PITCH_RANGE)
            turn = np.exp(-1j * (trimmed - drift) * mid)
            self.held, noise, drift = self.held * turn, noise * turn, trimmed
        self.before = noise
        self.held = self.held + GAIN * (noise - self.held)
        for i, follower in enumerate(self.followers):
            self.held[i] *= min(1.0, MOST * follower.level / max(abs(self.held[i]), 1e-12))
            gone = abs(noise[i]) <= follower.gone_share * follower.level
            follower.state, follower.drift = SILENT if gone else FOLLOWING, float(drift[i])
            follower.heard_level = float(abs(noise[i]))
            follower.previous = (mid, complex(self.held[i]))
        sounding = np.array([f.state == FOLLOWING for f in self.followers])
        kept, self.held = self.held, np.where(sounding, self.held, 0.0)
        self.send(mid)
        self.held = kept
