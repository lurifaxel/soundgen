"""Notice what the hardware can do that the made-up room does not.

The follower works out the noise by subtracting what our speakers add at the MacBook microphone,
using paths measured at the start. The speakers usually add far more there than the noise itself, so
a small change in those paths (volume, lid, something moved, lost audio) or speakers that compress
when driven hard make it run away. These checks stop that, or say that it may have happened.
"""

from __future__ import annotations

import argparse
import subprocess
from collections.abc import Callable

import numpy as np

from noise_cancelling.ear_rig import STALLED
from noise_cancelling.ear_session import SLIPPED, learn_speakers
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.session_log import SessionLog

RUNAWAY_RATIO = 1.6  # the noise seems this much louder than when following began
RUNAWAY_UPDATES = 3
WEAK_SHARE = 0.5  # of the loudest tone's level: below it, a tone that seems to grow is dropped by itself
PATH_CHANGE = 0.1  # of a speaker path: more than readings of a quiet desk differ by
# The follower reads a window that starts `FOLLOW_SETTLE_SEC` (0.3 s) after a command, so the sound must
# be out and back by then. The rest of that wait is margin.
MAX_LATENCY_SEC = 0.25


class Stopped(Exception):
    """The run ends here, by the user's choice or because it cannot go on."""


class Runaway(Exception):
    """The anti-tones no longer fit the desk: everything has been silenced."""


class RunawayGuard:
    """Wraps what `follow` calls after each correction."""

    def __init__(self, rig, again: Callable[[list], None]) -> None:
        self.rig = rig
        self.again = again
        self.loud = 0
        self.loud_weak: dict[int, int] = {}

    def __call__(self, followers: list) -> None:
        self.again(followers)
        lost = next((f.lost for f in followers if f.lost), "")
        if lost == SLIPPED:  # known and mendable, unlike speakers that are no longer heard as calibrated
            raise Spoiled(STALLED)
        if lost:
            self.rig.play(np.zeros((len(followers), 2), dtype=complex))
            raise Runaway("the anti-tones are off: something changed since the speaker test, so everything was "
                          f"silenced. In short, {lost}")
        loudest = max(f.level for f in followers)
        for i, follower in enumerate(followers):
            if follower.level < WEAK_SHARE * loudest:
                self._drop_if_growing(i, follower)
        louder = any(_seems_louder(f) for f in followers if f.level >= WEAK_SHARE * loudest)
        self.loud = self.loud + 1 if louder else 0
        if self.loud >= RUNAWAY_UPDATES:
            self.rig.play(np.zeros((len(followers), 2), dtype=complex))
            raise Runaway("the noise seemed to grow while cancelling, so everything was silenced. Either it "
                          "did grow, or something changed since the speaker test: volume, lid, something on the "
                          "desk, or lost audio. Run again.")

    def _drop_if_growing(self, index: int, follower) -> None:
        """A faint tone's level wanders by itself. Silencing that one tone ends any runaway on it, and the
        louder tones, which a change on the desk would show on too, go on."""
        self.loud_weak[index] = self.loud_weak.get(index, 0) + 1 if _seems_louder(follower) else 0
        if self.loud_weak[index] >= RUNAWAY_UPDATES and not follower.muted:
            follower.mute()
            print(f"the noise at {self.rig.frequencies[index]:.0f} Hz, one of the fainter tones, seemed to grow, so "
                  "that tone is left alone from here on", flush=True)


def _seems_louder(follower) -> bool:
    return bool(not follower.muted and follower.previous and follower.level
                and abs(follower.previous[1]) > RUNAWAY_RATIO * follower.level)


def path_change(before: list, after: list) -> float:
    """The largest change of a tone's speaker paths, as a share of their size."""
    return float(max(np.linalg.norm(a.paths - b.paths) / max(np.linalg.norm(b.paths), 1e-12)
                     for b, a in zip(before, after, strict=True)))


def louder_test(args: argparse.Namespace, rig, references: list) -> float:
    """Do the speakers sound the same per unit of signal at another level? The change in their paths if not.

    Twice as loud as the test, or half as loud where twice would go past the most an anti-tone may play.
    """
    played = min(args.probe_amplitude, args.max_anti_amplitude)  # as `_probe` plays it
    factor = 2.0 if 2.0 * played <= args.max_anti_amplitude else 0.5
    other = argparse.Namespace(**{**vars(args), "probe_amplitude": factor * played})
    return path_change(references, learn_speakers(other, rig, len(references)))


def mac_volume() -> int | None:
    """The Mac's output volume, or None where that cannot be asked."""
    try:
        done = subprocess.run(["osascript", "-e", "output volume of (get volume settings)"], capture_output=True,
                              text=True, timeout=5, check=False)
        return int(done.stdout.strip())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def note_stream(log: SessionLog, stream) -> None:
    """Keep what the sound system says about its delay, and warn if following may not wait long enough."""
    latency = getattr(stream, "latency", None)
    if latency is None:
        return
    total = float(np.sum(latency))
    log.event("audio_latency", seconds=total, sample_rate=getattr(stream, "samplerate", None))
    if total > MAX_LATENCY_SEC:
        print(f"warning: the sound takes {total * 1000:.0f} ms to go out and come back, which may be too slow "
              "to follow the noise", flush=True)
