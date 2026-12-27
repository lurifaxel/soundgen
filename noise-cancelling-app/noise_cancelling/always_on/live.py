"""`decide.AlwaysOn` on the Mac's speakers and microphone. Start at `Live.step`.

Each second it takes what the microphone heard and plays what the app says. A hum at a new pitch is first tried
with each speaker alone, softly, at that very pitch, so the hum only swells and dips. When the anti-tone fades in
or up, the hum is held as last heard, and the change at the microphone shows what the speakers really add: the
path is corrected from that before the hum is followed again. The same after a stall or a change of volume, with no new
test. If the noise seems to grow it falls silent and listens: still loud, and it was the room; gone, and it was
the anti-tones, which is the runaway stop, and it ends.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.decide import CAUTIOUS, MOST_TONES, SAME_HZ, AlwaysOn, Context, Tone
from noise_cancelling.always_on.follow import reading
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.ear_session import learn_speakers
from noise_cancelling.first_run.checks import RUNAWAY_RATIO, RUNAWAY_UPDATES, path_change
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.solve.ear_aim import Reference

RATE = 4000  # the app listens at this rate: a twelfth of the work, so the sound does not stall
STEP = SAMPLE_RATE // RATE
LOW_PASS = np.sinc(2 * 800 / SAMPLE_RATE * np.arange(-120, 121)) * np.hamming(241)
LOW_PASS /= LOW_PASS.sum()
SLOTS = MOST_TONES  # tones the player needs
TURNS = ((0, 0), (1, 0), (0, 0), (0, 1), (0, 0))  # the soft test: left alone, then right alone
PROBES = (0.012, 0.03, 0.06)  # its loudness: the next where the hum hardly changed
HARDLY = 0.15  # a test tone adding less than this share of the hum is hardly heard
SPEAKERS_APART_DB = 13.0  # one speaker this much weaker than the other at the microphone: a dip
SAME_TEST = 0.25  # how far two speaker tests may differ, as a share of the paths
RETRY_SEC = 20.0
REFINE_SEC = 8.0  # of fading in or up, with the hum held, while the path is corrected
TAIL = int(0.6 * SAMPLE_RATE)  # the end of each second, when the latest command is what is heard
GLIDE_SEC = 0.1  # from one command to the next
CLOSEST_DB = -10.0  # the guess is seldom better at the ears than this
ASK = "Quieter? y plays it at full strength, n tries another setting"
KEPT_SEC = 8.0  # of the microphone, the most taken in one step


@dataclass
class Tested:
    hz: float
    path: complex  # both speakers to the microphone, at `hz`
    bad: str = ""  # why this hum is not to be played against


@dataclass
class Refining:
    heard: complex  # at the microphone when the hum was held
    command: complex  # and what was playing then
    hz: float
    until: float  # seconds on the sound's clock
    measured: bool = False


@dataclass
class Live:
    rig: object  # `ear_rig.Rig`
    args: argparse.Namespace  # `ear_session.parse_args`
    model: str
    say: Callable[[str], object] = print
    tested: list[Tested] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    stopped: str = ""
    expected: str = ""  # the last predicted drop said

    def __post_init__(self) -> None:
        self.app = AlwaysOn(self._path, self.args.max_anti_amplitude, model=self.model, rate=RATE)
        self.rig.watch()
        self.delay_sec = 0.0  # speakers to microphone, as the sound system says
        self.refining: dict[int, Refining] = {}  # by the tone's `id`
        self.levels: dict[float, float] = {}  # each hum's level when it was first played against
        self.loud = 0
        self.wait_until = 0.0
        self.said = ""
        self._restart(self.rig.mac.heard_samples)

    def step(self, context: Context | None = None) -> None:
        """Wait a second, hear it, and play the next one."""
        context = context or Context()
        self.rig.sleep(1.0)
        if why := self.rig.spoiled():
            self._carry_on(why)
            return
        heard, start = self._new_sound()
        self._refine(heard, start)
        shares = [t.share for t in self.app.tones]
        self.app.step(self._slowed(heard), context)
        self._begin_refining(shares, heard, start, context.quieter or context.worse)
        if context.quieter:
            self._say_stronger()
        self._note(context)
        if self._seems_to_grow():
            self._listen_alone()
            return
        self._play()
        self._test_new()

    def hush(self) -> None:
        self._set_player([])

    def expected_db(self, tone: Tone) -> float:
        """How much quieter this hum should be at the ears, if the guess of what they need is right."""
        if not tone.command:
            return 0.0
        left = max(abs(1.0 - tone.share * tone.strength), 10.0 ** (CLOSEST_DB / 20.0))
        return float(20.0 * np.log10(left))

    def _restart(self, sample: int) -> None:
        """Hear from `sample` on, the app's clock in step with the microphone's."""
        first = -(-(sample + LOW_PASS.size // 2) // STEP)  # the first slow sample that can be made from there
        self.at = sample
        self._raw, self._raw_start, self._next = np.zeros(0), sample, first
        self.app.skip_to(first)
        self.refining.clear()

    def _new_sound(self) -> tuple[np.ndarray, int]:
        missed = min(self.rig.mac.heard_samples - self.at, int(KEPT_SEC * SAMPLE_RATE))
        heard, start = self.rig.mac.recent(missed / SAMPLE_RATE)
        if start != self.at:
            self._restart(start)
        self.at = start + heard.size
        return heard, start

    def _slowed(self, heard: np.ndarray) -> np.ndarray:
        """The sound at `RATE`, sample `k` being the microphone's sample `STEP * k`."""
        self._raw = np.concatenate([self._raw, heard])
        half = LOW_PASS.size // 2
        begin = self._next * STEP - half - self._raw_start
        count = max(0, (self._raw.size - begin - LOW_PASS.size) // STEP + 1)
        if not count:
            return np.zeros(0)
        slow = np.convolve(self._raw[begin : begin + (count - 1) * STEP + LOW_PASS.size], LOW_PASS, "valid")[::STEP]
        self._next += count
        drop = max(0, self._next * STEP - half - self._raw_start)
        self._raw, self._raw_start = self._raw[drop:], self._raw_start + drop
        return slow

    def _set_player(self, playing: list[tuple[float, complex]]) -> None:
        pad = SLOTS - len(playing)
        player = self.rig.mac.player
        with player.together():
            player.glide(GLIDE_SEC)
            self.rig.frequencies = [hz for hz, _ in playing] + [100.0] * pad
            self.rig.play(np.array([[c, c] for _, c in playing] + [[0j, 0j]] * pad, dtype=complex))

    def _play(self) -> None:
        self._set_player([(t.played_hz, t.command) for t in self.app.tones if t.command][:MOST_TONES])
        self.app.switch_sec = self.rig.mac.heard_samples / SAMPLE_RATE + self.delay_sec

    def _tested(self, hz: float) -> Tested | None:
        return next((t for t in self.tested if abs(t.hz - hz) <= SAME_HZ), None)

    def _path(self, hz: float) -> complex:
        """Both speakers to the microphone at `hz`, or 0 where that is not known well enough to play."""
        one = self._tested(hz)
        if one is None or one.bad:
            return 0j
        return complex(one.path * np.exp(-2j * np.pi * (hz - one.hz) * self.delay_sec))

    def _test_new(self) -> None:
        tone = next((t for t in self.app.tones if self._tested(t.hum.hz) is None and not t.hum.lost
                     and not t.wait_sec), None)
        if tone is None or self.at / SAMPLE_RATE < self.wait_until:
            return
        hz, level = tone.hum.hz, abs(tone.hum.z)
        self.say(f"a hum at {hz:.0f} Hz: trying each speaker on it, softly, about 10 seconds. "
                 "You will hear the hum swell and dip.")
        found = self._try_speakers(hz, level)
        self._restart(self.rig.mac.heard_samples)
        if found is None:
            self.wait_until = self.at / SAMPLE_RATE + RETRY_SEC
            self.say("something else was too loud just then: trying again later")
            self._log("test spoiled", hz=hz)
            return
        left, right = found.paths[:2]
        path = complex(left + right)
        self.tested.append(Tested(hz, path, self._why_not(hz, level, left, right)))
        bad = self.tested[-1].bad
        news = f"left alone, {bad}. Moving the Mac may help." if bad else f"quieting it softly. {ASK}"
        self.say(f"{hz:.0f} Hz: {news}")
        self._log("tested", hz=hz, bad=bad, path=path, left=complex(left), right=complex(right), level=level)

    def _try_speakers(self, hz: float, level: float) -> Reference | None:
        """Each speaker's path, from two tries that agree; louder only where the hum hardly changed."""
        self.rig.frequencies = [hz] + [100.0] * (SLOTS - 1)
        for loudness in PROBES:
            tries = [self._try_once(loudness) for _ in range(2)]
            path = tries[0].paths + tries[1].paths
            if max(abs(path / 2)) * loudness >= HARDLY * level:
                break
        self.hush()
        if path_change([tries[0]], [tries[1]]) > SAME_TEST and max(abs(path / 2)) * loudness >= HARDLY * level:
            return None
        return Reference(path / 2, tries[0].drift)

    def _try_once(self, loudness: float) -> Reference:
        args = argparse.Namespace(**{**vars(self.args), "probe_amplitude": loudness})
        turns = tuple(tuple(complex(on) for on in turn) for turn in TURNS)
        quiet = np.zeros((1, 2))

        def play(commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
            with self.rig.mac.player.together():  # only the hum's own pitch sounds, and fades in and out
                self.rig.mac.player.glide(GLIDE_SEC)
                type(self.rig).play(self.rig, np.vstack([commands[:1], np.repeat(quiet, SLOTS - 1, axis=0)]), drifts)

        self.rig.play = play
        try:
            return learn_speakers(args, self.rig, 1, turns)[0]
        finally:
            del self.rig.play

    def _why_not(self, hz: float, level: float, left: complex, right: complex) -> str:
        both, apart = abs(left + right), np.abs([left, right])
        if both * self.args.max_anti_amplitude < HARDLY * level:
            return "the Mac hears its speakers badly there"
        if 20.0 * abs(np.log10(max(apart[0], 1e-12) / max(apart[1], 1e-12))) > SPEAKERS_APART_DB:
            return "one speaker is hardly heard"
        knob = predicted_knob(self.model, hz)
        if knob is not None and CAUTIOUS * abs(knob) * level / max(both, 1e-12) > self.args.max_anti_amplitude:
            return "the hum is louder than the speakers may answer"
        return ""

    def _begin_refining(self, shares: list[float], heard: np.ndarray, start: int, louder: bool) -> None:
        """A tone about to fade in, or to grow after a yes: hold the hum and watch what the speakers add."""
        for tone, was in zip(self.app.tones, shares, strict=False):
            fading_in = was == 0.0 and tone.share > 0.0
            if not (fading_in or (louder and tone.share > 0.0)):
                continue
            tone.frozen = True
            hz, command = tone.hum.hz, tone.before[1]
            now = tone.hum.z if fading_in else reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, hz)[0]
            self.refining[id(tone)] = Refining(now, command, hz, self.at / SAMPLE_RATE + REFINE_SEC)

    def _refine(self, heard: np.ndarray, start: int) -> None:
        """While the hum is held, the change in what is heard over the change in command is what the speakers add."""
        for tone in self.app.tones:
            held = self.refining.get(id(tone))
            if held is None:
                continue
            one = self._tested(held.hz)
            steady = start + heard.size - TAIL >= (self.app.switch_sec + GLIDE_SEC) * SAMPLE_RATE
            step = tone.command - held.command
            if one is not None and steady and heard.size >= TAIL and abs(step * one.path) > HARDLY * abs(held.heard):
                added = (reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, held.hz)[0] - held.heard) / step
                self._correct(one, held, tone, added)
            if not tone.share or self.at / SAMPLE_RATE >= held.until:
                tone.frozen = False
                del self.refining[id(tone)]

    def _correct(self, one: Tested, held: Refining, tone: Tone, added: complex) -> None:
        # A stall turns the path by any angle but keeps its size; far off in size is something else.
        if not 0.6 < abs(added) / abs(one.path) < 1.6:
            return
        one.path = added if not held.measured else one.path + 0.6 * (added - one.path)
        held.measured = True
        tone.hum.z = held.heard - one.path * held.command  # the hum without what we played then
        self._log("path", hz=held.hz, path=complex(one.path))

    def _seems_to_grow(self) -> bool:
        louder = False
        start = self.app._samples - self.app.noise.size
        for tone in self.app.tones:
            if not tone.command or tone.frozen or not self.app.noise.size:
                continue
            base = self.levels.setdefault(self._key(tone.hum.hz), abs(tone.hum.z))
            heard, others = reading(self.app.noise, start, RATE, tone.hum.hz)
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
        self._restart(self.rig.mac.heard_samples)
        self._log("listened alone", still_loud=still)
        if still:  # the room's own sound: take it as it now is
            self.levels.clear()
        else:
            self.stopped = ("the noise seemed to grow while cancelling and stopped growing when silenced, so "
                            "something changed since the speaker test: volume, lid or something on the desk")
            self.say(f"off: {self.stopped}. Start again.")

    def _carry_on(self, why: str) -> None:
        """After a stall or a change of volume: silent, listen, and fade back in. The test is not run again."""
        self.hush()
        self.say(f"silent for a moment: {why}. It fades back in by itself.")
        self._log("spoiled", why=why, stream_stalls=self.rig.mac.slips)
        self.levels.clear()
        self.rig.watch()
        self._restart(self.rig.mac.heard_samples)

    def _say_stronger(self) -> None:
        playing = ", ".join(f"{t.hum.hz:.0f} Hz" for t in self.app.tones if t.command)
        if not playing:
            self.say("y: nothing is playing just now, so nothing changes")
            return
        more = -20.0 * np.log10(10.0 ** (CLOSEST_DB / 20.0))
        self.say(f"y: {playing} goes to full strength over about 4 seconds. If the guess is right that is up to "
                 f"{more:.0f} dB quieter in all; if it is not quieter, press n for another setting.")

    def _note(self, context: Context) -> None:
        tones = [{"hz": t.hum.hz, "level": abs(t.hum.z), "command": t.command, "lost": t.hum.lost,
                  "strength": t.strength, "expected_db": self.expected_db(t), "held": t.frozen,
                  "mic_hz": abs(reading(self._raw, self._raw_start, SAMPLE_RATE, t.hum.hz)[0]) if self._raw.size
                  else 0.0} for t in self.app.tones]
        self._log("second", tones=tones, silent=self.app.silent_because, confirmed=list(self.app.confirmed),
                  moved_on=list(self.app.moved_on),
                  worse=context.worse)
        now = ", ".join(f"{t.played_hz:.0f} Hz" for t in self.app.tones if t.command) or "nothing"
        if now == "nothing" and self.app.silent_because:
            now = f"nothing, {self.app.silent_because}"
        if now != self.said:
            self.said = now
            self.say(f"playing against: {now}")
        full = [t for t in self.app.tones if t.command and t.share >= 1.0]
        line = ", ".join(f"{t.hum.hz:.0f} Hz about {-self.expected_db(t):.0f} dB" for t in full)
        if line and line != self.expected:
            self.expected = line
            self.say(f"expected quieter at your ears: {line}")

    def _log(self, kind: str, **values: object) -> None:
        self.history.append({"t": self.at / SAMPLE_RATE, "kind": kind, **values})
