"""Follow the noise from a phone lying beside it, instead of from the MacBook's microphone. `PhoneFollower`.

The MacBook hears its own anti-tones far louder than some tones of the noise, so it cannot tell what those are
doing. A phone by the noise hears the noise well and the speakers hardly. The ears are measured first, as always;
then the phone is put by the noise, and behind `live_cancel.py --ears --phone-by-noise`:

1. In silence both microphones listen, which gives each tone's way from the phone's reading to the MacBook's.
2. The anti-tones play briefly, which shows how much of them the phone hears, to be taken away from then on.
3. The noise is followed as `continuous_follow` does, from the phone's readings, which reach the Mac over Wi-Fi.

The phone counts samples on its own clock, which drifts against the Mac's and would turn every anti-tone away
within a minute. The one tone the Mac hears best is read on both, and how it turns is taken out of all of them.

Simulated in `2026-12-27_16-00` in the experiments. If the phone stops reporting, nothing plays.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

import numpy as np

from noise_cancelling.solve.continuous_follow import (
    CORRECTIONS_APART,
    GAIN,
    LOUDEST,
    MOST,
    PITCH_GAIN,
    PITCH_RANGE,
    SETTLE_SEC,
    SLIPPED,
    STEP_SEC,
    WINDOW_SEC,
    ContinuousFollower,
    _Loop,
)
from noise_cancelling.solve.ear_follow import FOLLOWING, SILENT

LINK_SEC = 3.0  # of silence on both microphones
STALE_SEC = 1.5  # without a new reading from the phone, before the anti-tones are silenced
LEAK_MOST = 6.0  # times the noise: a phone hearing more of an anti-tone than this is too near the speakers
CLOCK_GAIN = 0.02  # of each new reading of how far the two clocks have turned apart
PROMPT = ("Now put your phone by the noise, away from the MacBook, and leave it there. "
          "Press Enter when it lies still. Space then switches the anti-tones off and on, for your ears to judge.")


class PhoneFollower(ContinuousFollower):
    prompt = PROMPT  # `LiveEars` says this and waits before the first following

    @classmethod
    def loop(cls, rig, followers: list, seconds: float, reaim: Callable[[list], object]) -> bool:
        """Follow for `seconds` from the phone, the speakers being silent at the start."""
        loop = _PhoneLoop(rig, followers, cls.delay_sec)
        for step in range(int(seconds / STEP_SEC)):
            if any(f.lost for f in followers):
                break
            loop.step()
            if step % CORRECTIONS_APART == CORRECTIONS_APART - 1:
                reaim(followers)
        return True


class _PhoneLoop(_Loop):
    """`_Loop`, with the noise read at the phone and its readings put on the Mac's clock."""

    def __init__(self, rig, followers: list, delay_sec: float) -> None:  # not `_Loop`'s: its start is the Mac's
        self.rig, self.followers, self.delay = rig, followers, delay_sec
        self.sent: deque = deque(maxlen=60)  # longer than the Mac's: a phone's reading is older
        self.turned, self.rate = 0.0, 0.0  # how far the phone's clock has turned the anchor tone, and how fast
        self.before: np.ndarray | None = None
        self.stale, self.read_at = 0, None
        rig.sleep(1.0)  # for what played before to die away
        rig.phone_tones()  # tells the phone which tones to report
        loudness = np.array([abs(f.aim @ f.paths.now) for f in followers])
        self.link, mid = self.listen()
        heard_well = np.flatnonzero(loudness <= LOUDEST)
        level = np.array([f.level for f in followers])
        self.anchor = int(heard_well[np.argmax(level[heard_well])] if heard_well.size else np.argmin(loudness))
        self.leak = np.zeros(len(followers), dtype=complex)
        mid = self.measure_leak(mid)
        self.send(mid)

    def drifts(self) -> np.ndarray:
        return np.array([f.drift for f in self.followers])

    def phone(self) -> tuple[np.ndarray, float] | None:
        """A reading the phone has not given before, or None."""
        latest = self.rig.phone_latest()
        if latest is None or latest[1] == self.read_at:
            return None
        self.read_at = latest[1]
        return latest

    def listen(self) -> tuple[np.ndarray, float]:
        """In silence: each tone's level for the followers, and its way from the phone's reading to the Mac's."""
        loudest = np.zeros(len(self.followers))
        macs, phones, behind = [], [], []
        for _ in range(int(LINK_SEC / STEP_SEC)):
            self.rig.sleep(STEP_SEC)
            heard, mid = self.rig.mac_tones(WINDOW_SEC)
            loudest = np.maximum(loudest, np.abs(heard))
            if (latest := self.phone()) is not None:
                macs.append(heard * np.exp(-1j * self.drifts() * mid))
                phones.append(latest)
                behind.append(mid - latest[1])
        if len(phones) < 3:
            raise RuntimeError("the phone is not reporting: open its page and tap Start")
        self.clock_offset = float(np.median(behind))  # from the phone's time to the Mac's, its delay included
        ratios = np.array([mac / self.on_mac_clock(*reading) for mac, reading in zip(macs, phones, strict=True)])
        for follower, level in zip(self.followers, loudest, strict=True):
            follower.level = max(follower.level, float(level))
        self.held = macs[-1]
        return np.median(ratios.real, axis=0) + 1j * np.median(ratios.imag, axis=0), mid

    def on_mac_clock(self, phasors: np.ndarray, time_sec: float) -> np.ndarray:
        """The phone's reading turned back by each tone's drift, with its time as the Mac counts it."""
        return np.where(phasors == 0, 1e-12, phasors) * np.exp(-1j * self.drifts() * (time_sec + self.clock_offset))

    def measure_leak(self, mid: float) -> float:
        """How much of the anti-tones the phone hears: they are played once, between two silences."""
        for follower, level in zip(self.followers, self.held, strict=True):
            follower._play(follower.aim * level)
        commands = np.array([f.commands(0.0) for f in self.followers])
        silent = np.zeros_like(commands)
        readings = []
        for playing in (silent, commands, silent):
            self.rig.play(playing, self.drifts())
            self.rig.sleep(SETTLE_SEC + 2.0 * WINDOW_SEC + self.delay + 0.5)  # the phone's reading is late
            latest = self.rig.phone_latest()
            heard, mid = self.rig.mac_tones(WINDOW_SEC)
            if latest is None:
                return mid
            self.read_at = latest[1]
            readings.append(self.on_mac_clock(*latest) * self.link)
        before, during, after = readings
        between = before * np.sqrt(after / before)
        expected = np.array([c @ f.paths.now for c, f in zip(commands, self.followers, strict=True)])
        leak = (during - between) / np.where(expected == 0, 1, expected)
        # one that would be louder than the noise is noise that changed, or a phone too near the speakers
        self.leak = np.where(np.abs(leak * expected) <= LEAK_MOST * np.abs(between), leak, 0.0)
        self.held = after
        return mid

    def step(self) -> None:
        self.rig.sleep(STEP_SEC)
        heard, mid = self.rig.mac_tones(WINDOW_SEC)
        if getattr(self.rig, "slips", 0) or not np.all(np.isfinite(heard)):
            for follower in self.followers:
                follower.stop(SLIPPED)
            self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))
            return
        latest = self.phone()
        self.stale = 0 if latest is not None else self.stale + 1
        if latest is not None:
            self.take(latest, (heard - self.ours(mid)) * np.exp(-1j * self.drifts() * mid))
        silent = self.stale * STEP_SEC >= STALE_SEC
        sounding = np.array([f.state == FOLLOWING for f in self.followers]) & (not silent)
        kept, self.held = self.held, np.where(sounding, self.held, 0.0)
        self.send(mid)
        self.held = kept

    def take(self, latest: tuple[np.ndarray, float], mac: np.ndarray) -> None:
        """Move each tone towards what the phone's new reading says the noise is."""
        drift, frequencies = self.drifts(), np.array(self.rig.frequencies)
        time_sec = latest[1] + self.clock_offset
        read = self.on_mac_clock(*latest) * self.link
        a = self.anchor
        error = np.angle(read[a] * np.exp(-1j * self.turned) * np.conj(mac[a]))
        self.turned += CLOCK_GAIN * error + self.rate * STEP_SEC
        self.rate += CLOCK_GAIN**2 / 4.0 * error / STEP_SEC
        noise = read * np.exp(-1j * self.turned * frequencies / frequencies[a])
        noise -= self.leak * self.ours(time_sec) * np.exp(-1j * drift * time_sec)
        if self.before is not None:  # noise that keeps turning means the pitch is off
            base = np.array([f.reference.drift for f in self.followers])
            change = PITCH_GAIN * np.angle(noise * np.conj(self.before)) / STEP_SEC
            trimmed = np.clip(drift + change, base - PITCH_RANGE, base + PITCH_RANGE)
            turn = np.exp(-1j * (trimmed - drift) * time_sec)
            self.held, noise, drift = self.held * turn, noise * turn, trimmed
        self.before = noise
        self.held = self.held + GAIN * (noise - self.held)
        for i, follower in enumerate(self.followers):
            self.held[i] *= min(1.0, MOST * follower.level / max(abs(self.held[i]), 1e-12))
            gone = abs(noise[i]) <= follower.gone_share * follower.level
            follower.state, follower.drift = SILENT if gone else FOLLOWING, float(drift[i])
            follower.why = "phone"  # for the log: which way it was followed
            follower.heard_level = float(abs(noise[i]))
            follower.previous = (time_sec, complex(self.held[i]))
