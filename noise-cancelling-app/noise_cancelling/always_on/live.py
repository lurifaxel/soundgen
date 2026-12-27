"""`decide.AlwaysOn` on the Mac's speakers and microphone. Start at `Live.step`.

Each second it takes what the microphone heard and plays what the app says. A hum at a new pitch first gets the
speaker test, twice, at that pitch and the pitches around it; where the two disagree, other sound spoiled them and
it tries again later. A hum the Mac hears badly is left alone. A stall or a change of volume silences everything
and tests again. If the noise seems to grow it falls silent and listens: still loud, and it was the room; gone,
and it was the anti-tones, which is the runaway stop, and it ends.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.decide import MOST_TONES, SAME_HZ, AlwaysOn, Context, in_a_dip
from noise_cancelling.always_on.follow import reading
from noise_cancelling.ear_session import learn_speakers
from noise_cancelling.first_run.checks import RUNAWAY_RATIO, RUNAWAY_UPDATES, path_change
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.solve.ear_aim import Reference

AROUND = (0, -3, -2, -1, 1, 2, 3)  # sixths of an octave: the hum, and what a dip is judged against
SLOTS = len(AROUND)  # tones the player needs: a test uses them all
SPEAKERS_APART_DB = 13.0  # one speaker this much weaker than the other at the microphone: a dip
SAME_TEST = 0.2  # how far two speaker tests may differ, as a share of the paths
RETRY_SEC = 20.0
ASK = "Quieter? y gives it full strength, n tries another setting"
KEPT_SEC = 8.0  # of the microphone, the most taken in one step


@dataclass
class Tested:
    hz: float
    references: list[Reference]  # one per pitch of `AROUND`
    bad: str = ""  # why this hum is not to be played against


@dataclass
class Live:
    rig: object  # `ear_rig.Rig`
    args: argparse.Namespace  # `ear_session.parse_args`
    model: str
    say: Callable[[str], object] = print
    tested: list[Tested] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    stopped: str = ""

    def __post_init__(self) -> None:
        self.app = AlwaysOn(self._path, self.args.max_anti_amplitude, model=self.model)
        self.rig.watch()
        self.at = self.rig.mac.heard_samples  # the next sample to hear
        self.app.skip_to(self.at)
        self.delay_sec = 0.0  # speakers to microphone, as the sound system says
        self.levels: dict[float, float] = {}  # each hum's level when it was first played against
        self.loud = 0
        self.wait_until = 0.0
        self.said = ""

    def step(self, context: Context | None = None) -> None:
        """Wait a second, hear it, and play the next one."""
        context = context or Context()
        self.rig.sleep(1.0)
        if why := self.rig.spoiled():
            self._forget(why)
            return
        missed = min(self.rig.mac.heard_samples - self.at, int(KEPT_SEC * SAMPLE_RATE))
        heard, start = self.rig.mac.recent(missed / SAMPLE_RATE)
        if start != self.at:
            self.app.skip_to(start)
        self.at = start + heard.size
        self.app.step(heard, context)
        self._note(context)
        if self._seems_to_grow(start):
            self._listen_alone()
            return
        self._play()
        self._test_new()

    def hush(self) -> None:
        self.rig.frequencies = [100.0] * SLOTS
        self.rig.play(np.zeros((SLOTS, 2), dtype=complex))

    def _play(self) -> None:
        playing = [(t.played_hz, t.command) for t in self.app.tones if t.command][:MOST_TONES]
        pad = SLOTS - len(playing)
        self.rig.frequencies = [hz for hz, _ in playing] + [100.0] * pad
        self.rig.play(np.array([[c, c] for _, c in playing] + [[0j, 0j]] * pad, dtype=complex))

    def _tested(self, hz: float) -> Tested | None:
        return next((t for t in self.tested if abs(t.hz - hz) <= SAME_HZ), None)

    def _path(self, hz: float) -> complex:
        """Both speakers to the microphone at `hz`, or 0 where that is not known well enough to play."""
        for one in self.tested:
            for step, reference in zip(AROUND, one.references, strict=True):
                at = one.hz * 2.0 ** (step / 6.0)
                if abs(at - hz) <= SAME_HZ and not (one.bad and step == 0):
                    later = np.exp(-2j * np.pi * (hz - at) * self.delay_sec)
                    return complex(reference.paths.sum() * later)
        return 0j

    def _test_new(self) -> None:
        new = next((t.hum.hz for t in self.app.tones if self._tested(t.hum.hz) is None and not t.hum.lost), None)
        if new is None or self.at / SAMPLE_RATE < self.wait_until:
            return
        self.say(f"a hum at {new:.0f} Hz: testing the speakers there, about 20 seconds of test tones")
        self.hush()
        self.rig.frequencies = [new * 2.0 ** (step / 6.0) for step in AROUND]
        first, second = (learn_speakers(self.args, self.rig, SLOTS) for _ in range(2))
        self.hush()
        self.at = self.rig.mac.heard_samples
        self.app.skip_to(self.at)
        apart = path_change(first[:1], second[:1])
        around = float(np.median([path_change([a], [b]) for a, b in zip(first, second, strict=True)]))
        if apart > SAME_TEST or around > SAME_TEST:
            self.wait_until = self.at / SAMPLE_RATE + RETRY_SEC
            self.say("something else was too loud during the test: trying again later")
            self._log("test spoiled", hz=new, apart=apart)
            return
        left, right = np.abs(first[0].paths[:2])
        uneven = 20.0 * abs(np.log10(max(left, 1e-12) / max(right, 1e-12))) > SPEAKERS_APART_DB
        one = Tested(new, first, "one speaker is hardly heard" if uneven else "")
        self.tested.append(one)
        bad = one.bad or ("the Mac hears its speakers badly there" if in_a_dip(self._path, new) else "")
        news = f"left alone, {bad}. Moving the Mac may help." if bad else f"quieting it softly. {ASK}"
        self.say(f"{new:.0f} Hz: {news}")
        self._log("tested", hz=new, apart=apart, bad=bad, paths=[complex(r.paths.sum()) for r in first])

    def _seems_to_grow(self, start: int) -> bool:
        louder = False
        for tone in self.app.tones:
            if not tone.command:
                continue
            base = self.levels.setdefault(self._key(tone.hum.hz), abs(tone.hum.z))
            heard, others = reading(self.app.noise, start, SAMPLE_RATE, tone.hum.hz)
            louder |= abs(heard) - 3.0 * np.sqrt(others) > RUNAWAY_RATIO * base
        self.loud = self.loud + 1 if louder else 0
        return self.loud >= RUNAWAY_UPDATES

    def _key(self, hz: float) -> float:
        return next((known for known in self.levels if abs(known - hz) <= SAME_HZ), hz)

    def _listen_alone(self) -> None:
        playing = [t.hum.hz for t in self.app.tones if t.command]
        self.hush()
        self.rig.sleep(2.5)
        heard, start = self.rig.mac.recent(2.0)
        still = any(abs(reading(heard, start, SAMPLE_RATE, hz)[0]) > RUNAWAY_RATIO * self.levels[self._key(hz)]
                    for hz in playing)
        self.loud = 0
        self.at = self.rig.mac.heard_samples
        self.app.skip_to(self.at)
        self._log("listened alone", still_loud=still)
        if still:  # the room's own sound: take it as it now is
            self.levels.clear()
        else:
            self.stopped = ("the noise seemed to grow while cancelling and stopped growing when silenced, so "
                            "something changed since the speaker test: volume, lid or something on the desk")
            self.say(f"off: {self.stopped}. Start again.")

    def _forget(self, why: str) -> None:
        self.hush()
        self.say(f"silent: {why}. Testing again.")
        self._log("spoiled", why=why)
        self.tested.clear()
        self.levels.clear()
        self.rig.watch()
        self.at = self.rig.mac.heard_samples
        self.app.skip_to(self.at)

    def _note(self, context: Context) -> None:
        tones = [{"hz": t.hum.hz, "level": abs(t.hum.z), "command": t.command, "lost": t.hum.lost}
                 for t in self.app.tones]
        self._log("second", tones=tones, silent=self.app.silent_because, confirmed=list(self.app.confirmed),
                  moved_on=list(self.app.moved_on),
                  worse=context.worse)
        now = ", ".join(f"{t.played_hz:.0f} Hz" for t in self.app.tones if t.command) or "nothing"
        if now != self.said:
            self.said = now
            self.say(f"playing against: {now}")

    def _log(self, kind: str, **values: object) -> None:
        self.history.append({"t": self.at / SAMPLE_RATE, "kind": kind, **values})
