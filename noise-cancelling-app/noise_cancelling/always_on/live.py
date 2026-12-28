"""`decide.AlwaysOn` on the Mac's speakers and microphone. Start at `Live.step`.

Each second it takes what the microphone heard and plays what the app says. Hums at new pitches are first tried
with each speaker alone, softly, at those very pitches (`speaker_test.py`). Where that left the path unsure, and after
a stall or a change of volume, the hum is held as last heard while the anti-tone fades in, and the change at the
microphone shows what the speakers really add: the path is corrected from that, a little at a time, before the hum is
followed again. A clear test is not corrected: a hum that drifts during the hold would only spoil it. No new test is
run after a stall. If a hum seems to grow it falls silent and listens (`growth.py`, the runaway stop).
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.decide import (
    CAUTIOUS,
    MOST_TONES,
    PLAYING_GAIN,
    SAME_HZ,
    SETTINGS_DEG,
    AlwaysOn,
    Context,
    Tone,
)
from noise_cancelling.always_on.follow import follow_playing, reading
from noise_cancelling.always_on.growth import TONE_STRIKES, Guard
from noise_cancelling.always_on.hearing import hearing
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.speaker_test import (
    FIRST_LOUDNESS,
    SETTLE_SEC,
    Speakers,
    measure,
    probe,
)
from noise_cancelling.always_on.speaker_test import WINDOW_SEC as TEST_WINDOW_SEC
from noise_cancelling.play.mac_audio import SAMPLE_RATE

RATE = 4000  # the app listens at this rate: a twelfth of the work, so the sound does not stall
STEP = SAMPLE_RATE // RATE
LOW_PASS = np.sinc(2 * 800 / SAMPLE_RATE * np.arange(-120, 121)) * np.hamming(241)
LOW_PASS /= LOW_PASS.sum()
SLOTS = MOST_TONES  # tones the player needs
SPEAKERS_APART_DB = 13.0  # one speaker this much weaker than the other at the microphone: a dip
RETRY_SEC, RETRY_MOST_SEC = 20.0, 160.0  # after an unsure speaker test, twice as long each time
HARDLY = 0.15  # a sound adding less than this share of the hum is hardly heard
SIZE, TURNED = (0.6, 1.6), np.pi / 3  # how far a path read while playing may be from the tested one
FOLLOWED_LEAST = 0.5  # of the way from the tested path to the one read while playing, after an unsure test
SPARE_SEC = 0.5
# A probe of known speakers is soft: it adds at most `PROBE_SHARE` of the hum's level, a swell or dip of about 1 dB
# instead of 3. How loud they are heard is taken from it only when its halves agree to `CLEAR_DOUBT`, else as saved,
# since a hum that wavers upsets one short reading by a third. It is believed if its halves differ by less than
# `PROBE_DOUBT` of what was heard (`SOFT_DOUBT` for the soft one), and it does not hear them wholly louder or weaker
# than saved, as after a change of volume or a moved Mac.
PROBE_DOUBT, PROBE_SIZE = 0.5, (0.5, 2.0)
PROBE_SHARE, CLEAR_DOUBT, SOFT_DOUBT = 0.15, 0.05, 0.3
# A full test less sure than this is corrected while fading in, and then only: the correction holds the hum still for
# `REFINE_SEC`, and on the real Mac a drifting hum moved 70 degrees meanwhile and spoilt both the path and the drop.
HOLD_DOUBT = 0.15
PATH_STEP = 0.15  # of the path's size: the most one reading while playing changes it
SETTLE_SPARE_SEC = 0.1  # of a test turn, beyond the delay from speakers to microphone
TELL_SEC = 5.0  # how often it says what it hears while nothing plays
REFINE_SEC = 8.0  # of fading in or up, with the hum held, while the path is corrected
TAIL = int(0.6 * SAMPLE_RATE)  # the end of each second, when the latest command is what is heard
GLIDE_SEC = 0.1  # from one command to the next
CLOSEST_DB = -10.0  # the guess is seldom better at the ears than this
ASK = "Quieter? y plays it at full strength. If not, n tries one hum at a time"
KEPT_SEC = 8.0  # of the microphone, the most taken in one step


@dataclass
class Tested:
    hz: float
    path: complex  # both speakers to the microphone, at `hz`
    bad: str = ""  # why this hum is not to be played against
    anchor: complex | None = None  # the path as first measured: later readings must be near it
    spread: float = 0.0  # how unsure the test was: a wavering hum, which also misleads the later readings
    split: tuple[complex, complex] = (0.5, 0.5)  # each speaker's share of `path`


@dataclass
class Refining:
    heard: complex  # at the microphone when the hum was held
    command: complex  # and what was playing then
    hz: float
    until: float  # seconds on the sound's clock
    weight: float = 0.0  # of the readings of the path so far
    mean: complex = 0j  # of those readings


@dataclass
class Live:
    rig: object  # `ear_rig.Rig`
    args: argparse.Namespace  # `ear_session.parse_args`
    model: str
    say: Callable[[str], object] = print
    tested: list[Tested] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    failed: list[tuple[float, int, float]] = field(default_factory=list)  # hums the test was unsure of
    stopped: str = ""
    told: float = 0.0  # when it last said what it hears
    between: Callable[[], object] = lambda: None  # called every tenth of a second: the listener's sliders
    trial: tuple[int, int] | None = None  # the pitch and setting last announced
    # For a saved pitch: each speaker's share and how much the two are heard (`saved.Store.speakers_at`).
    known: Callable[[float], tuple[tuple[complex, complex], float] | None] = lambda hz: None

    def __post_init__(self) -> None:
        self.app = AlwaysOn(self._path, self.args.max_anti_amplitude, model=self.model, rate=RATE)
        self.app.split = self._split
        self.rig.watch()
        self.delay_sec = 0.0  # speakers to microphone, as the sound system says
        self.refining: dict[int, Refining] = {}  # by the tone's `id`
        self.guard = Guard()
        self.said = ""
        self.changed_sec, self.commanded = 0.0, []  # when the latest new command reaches the microphone
        self._restart(self.rig.mac.heard_samples)

    def step(self, context: Context | None = None) -> None:
        """Wait a second, hear it, and play the next one."""
        context = context or Context()
        for _ in range(10):
            self.rig.sleep(0.1)
            self.between()
            if self.app.nudge(self.rig.mac.heard_samples / SAMPLE_RATE + self.delay_sec):
                self._play()
                self.refining.clear()
        if why := self.rig.spoiled():
            self._carry_on(why)
            return
        heard, start = self._new_sound()
        self._refine(heard, start)
        shares = [t.share for t in self.app.tones]
        tuned = self.app.tuning
        self.app.step(self._slowed(heard), context)
        self._begin_refining(shares, heard, start, context.quieter or context.worse)
        if context.quieter and not tuned:
            self._say_stronger()
        self._say_trial(context)
        self._note(context)
        noise = self.app.noise
        if grown := self.guard.grown(self.app.tones, noise, self.app._samples - noise.size, RATE):
            self._listen_alone(grown)
            return
        self._play()
        self.app.switch_sec = self.rig.mac.heard_samples / SAMPLE_RATE + self.delay_sec
        if (commanded := [t.command for t in self.app.tones]) != self.commanded:
            self.changed_sec, self.commanded = self.app.switch_sec, commanded
        self._tell()
        self._test_new()

    def _tell(self) -> None:
        """While nothing plays, say and log what is heard and what it is waiting for."""
        now = self.at / SAMPLE_RATE
        if now < self.told + TELL_SEC or self.app.listened.size < RATE:
            return
        self.told = now
        line, log = hearing(self.app, self.app.listened.size / RATE, self._why_silent)
        self._log("hearing", **log)
        if not any(t.command for t in self.app.tones):
            self.say(line)

    def _why_silent(self, tone: Tone) -> str:
        if tone.command:
            return "cancelling it"
        if self.app.tuning and tone.hum.hz != self.app.trying:
            return "waiting its turn"
        tested = self._tested(tone.hum.hz)
        if tone.hum.lost:
            return "taken, but its timing is lost: listening"
        if any(abs(tone.hum.hz - hz) <= SAME_HZ for hz in self.app.refused):
            return "left alone, as it got worse"
        if tested is not None:
            return f"left alone, {tested.bad}" if tested.bad else "about to fade in"
        wait = self._failed(tone.hum.hz)[1] - self.at / SAMPLE_RATE
        return f"speakers unsure, trying again in {wait:.0f} s" if wait > 0 else "about to try the speakers"

    def hush(self) -> None:
        self._play_each([])

    def expected_db(self, tone: Tone) -> float:
        """How much quieter this hum should be at the ears, if the guess of what they need is right."""
        if not tone.command:
            return 0.0
        left = max(abs(1.0 - tone.share * tone.strength), 10.0 ** (CLOSEST_DB / 20.0))
        return float(20.0 * np.log10(left))

    def _restart(self, sample: int, playing_on: bool = False) -> None:
        """Hear from `sample` on, the app's clock in step with the microphone's."""
        first = -(-(sample + LOW_PASS.size // 2) // STEP)  # the first slow sample that can be made from there
        self.at = sample
        self._raw, self._raw_start, self._next = np.zeros(0), sample, first
        self.app.skip_to(first, playing_on)
        self.refining.clear()

    def _new_sound(self) -> tuple[np.ndarray, int]:
        missed = self.rig.mac.heard_samples - self.at
        # Ask for more than was missed and cut: more may arrive meanwhile, and seconds do not round to samples.
        wanted = min(missed / SAMPLE_RATE + SPARE_SEC, KEPT_SEC, (self.rig.mac.heard_samples + 0.5) / SAMPLE_RATE)
        heard, start = self.rig.mac.recent(wanted)
        if start <= self.at:
            heard, start = heard[self.at - start :], self.at
        else:
            if self.app.listened.size:  # the very first fetch has nothing to lose
                self._log("gap", samples=start - self.at)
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

    def _play(self) -> None:
        self._play_each([(t.played_hz, *t.pair) for t in self.app.tones if t.command][:MOST_TONES])

    def _tested(self, hz: float) -> Tested | None:
        return next((t for t in self.tested if abs(t.hz - hz) <= SAME_HZ), None)

    def _path(self, hz: float) -> complex:
        """Both speakers to the microphone at `hz`, or 0 where that is not known well enough to play."""
        one = self._tested(hz)
        if one is None or one.bad:
            return 0j
        return complex(one.path * np.exp(-2j * np.pi * (hz - one.hz) * self.delay_sec))

    def _split(self, hz: float) -> tuple[complex, complex]:
        one = self._tested(hz)
        return (0.5, 0.5) if one is None else one.split

    def _test_new(self) -> None:
        now = self.at / SAMPLE_RATE
        new = [t for t in self.app.tones if self._tested(t.hum.hz) is None and not t.hum.lost and not t.wait_sec
               and now >= self._failed(t.hum.hz)[1]]
        new = [t for t in new if not self._probed(t.hum.hz, abs(t.hum.z))]
        if not new:
            return
        hums = [(t.hum.hz, abs(t.hum.z)) for t in new]
        names = ", ".join(f"{hz:.0f} Hz" for hz, _ in hums)
        self.say(f"a hum at {names}: trying each speaker on it, softly, 10 to 25 seconds. "
                 "You will hear the hum swell and dip.")
        playing = [(t.played_hz, *t.pair) for t in self.app.tones if t.command]
        found = self._measure_following([hz for hz, _ in hums], playing)
        if why := self.rig.spoiled():
            self._carry_on(why)
            return
        self._restart(self.rig.mac.heard_samples, playing_on=True)
        for (hz, level), speakers in zip(hums, found, strict=True):
            self._take_test(hz, level, speakers)

    def _measure_following(self, hums, playing) -> list[Speakers]:
        """Keep established tones aligned between full speaker-test turns."""
        tones = [tone for tone in self.app.tones if tone.command]
        last = self.rig.mac.heard_samples
        first = True

        def play(commands):
            nonlocal last, first
            if len(commands) == len(playing):  # restore the latest commands without another update
                self._replace_playing(commands, tones)
            elif not first:
                if tones:
                    window = self.rig.mac.recent(TEST_WINDOW_SEC)
                    seconds = (self.rig.mac.heard_samples - last) / SAMPLE_RATE
                    follow_playing(self.app, tones, window, SAMPLE_RATE, seconds, PLAYING_GAIN)
                self._replace_playing(commands, tones)
            first = False
            last = self.rig.mac.heard_samples
            self._play_each(commands)

        return measure(play, self.rig, hums, playing, self.args.max_anti_amplitude,
                       settle=max(SETTLE_SEC, self.delay_sec + SETTLE_SPARE_SEC))

    @staticmethod
    def _replace_playing(commands, tones) -> None:
        for index, tone in enumerate(tones):
            commands[index] = (tone.played_hz, *tone.pair)

    def _probed(self, hz: float, level: float) -> bool:
        """A saved pitch takes one turn: only the timing has changed since. False where the full test is needed."""
        known = self.known(hz)
        if known is None:
            return False
        split, size = known
        self.say(f"a hum at {hz:.0f} Hz, set before: checking the speakers on it, a few seconds.")
        playing = [(t.played_hz, *t.pair) for t in self.app.tones if t.command]
        settle = max(SETTLE_SEC, self.delay_sec + SETTLE_SPARE_SEC)
        soft = min(FIRST_LOUDNESS, PROBE_SHARE * level / max(size, 1e-12))
        for loud in (soft, FIRST_LOUDNESS):  # again, plainly, where the soft one could not be told
            read, doubt = probe(self._play_each, self.rig, hz, playing, self.args.max_anti_amplitude, settle, loud)
            heard = abs(read) / max(size, 1e-12)
            if doubt <= (SOFT_DOUBT if loud == soft else PROBE_DOUBT) and PROBE_SIZE[0] < heard < PROBE_SIZE[1]:
                break
        if why := self.rig.spoiled():
            self._carry_on(why)
            return True
        self._restart(self.rig.mac.heard_samples, playing_on=True)
        if doubt > PROBE_DOUBT or not PROBE_SIZE[0] < heard < PROBE_SIZE[1]:
            self._log("probe refused", hz=hz, path=read, doubt=doubt, heard=heard)
            return False
        path = read if doubt <= CLEAR_DOUBT else complex(size * read / abs(read))
        left, right = split[0] * path, split[1] * path
        self.tested.append(Tested(hz, path, self._why_not(hz, level, left, right), anchor=path, spread=0.0,
                                  split=split))  # a probe that passed is never corrected: see `CLEAR_DOUBT`
        bad = self.tested[-1].bad
        self.say(f"{hz:.0f} Hz: " + (f"left alone, {bad}. Moving the Mac may help." if bad else
                                     "playing what was set before, at full strength."))
        self._log("tested", bad=bad, hz=hz, level=level, path=path, left=left, right=right, spread=doubt, rounds=0,
                  heard=heard,
                  loudness=min(loud, self.args.max_anti_amplitude), probed=True)
        return True

    def _take_test(self, hz: float, level: float, speakers: Speakers) -> None:
        left, right = speakers.left, speakers.right
        said = {"hz": hz, "level": level, "left": left, "right": right, "spread": speakers.spread,
                "rounds": speakers.rounds, "loudness": speakers.loudness}
        if not speakers.sure:
            times = self._failed(hz)[0] + 1
            wait = min(RETRY_SEC * 2 ** (times - 1), RETRY_MOST_SEC)
            self.failed = [f for f in self.failed if abs(f[0] - hz) > SAME_HZ]
            self.failed.append((hz, times, self.at / SAMPLE_RATE + wait))
            self.say(f"{hz:.0f} Hz: the hum wavered too much to measure the speakers: trying again in {wait:.0f} s")
            self._log("test unsure", **said)
            return
        path = left + right
        self.tested.append(Tested(hz, path, self._why_not(hz, level, left, right), anchor=path, spread=speakers.spread,
                                  split=(left / path, right / path)))
        bad = self.tested[-1].bad
        news = f"left alone, {bad}. Moving the Mac may help." if bad else f"quieting it softly. {ASK}"
        self.say(f"{hz:.0f} Hz: {news}")
        self._log("tested", bad=bad, path=path, **said)

    def _failed(self, hz: float) -> tuple[int, float]:
        """How often the test of this hum has been unsure, and when it may be tried again."""
        return next(((times, again) for known, times, again in self.failed if abs(known - hz) <= SAME_HZ), (0, 0.0))

    def _play_each(self, tones: list[tuple[float, complex, complex]]) -> None:
        """Play (pitch, left, right) for each, gliding from what played before."""
        pad = SLOTS - len(tones)
        player = self.rig.mac.player
        with player.together():
            player.glide(GLIDE_SEC)
            self.rig.frequencies = [hz for hz, _, _ in tones] + [100.0] * pad
            self.rig.play(np.array([[left, right] for _, left, right in tones] + [[0j, 0j]] * pad, dtype=complex))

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
            one = self._tested(tone.hum.hz)
            if one is not None and one.anchor is not None and one.spread <= HOLD_DOUBT:
                continue  # just measured: a hum that drifts during a hold would only spoil it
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
            steady = start + heard.size - TAIL >= (self.changed_sec + GLIDE_SEC) * SAMPLE_RATE
            step = tone.command - held.command
            if one is not None and steady and heard.size >= TAIL and abs(step * one.path) > HARDLY * abs(held.heard):
                added = (reading(heard[-TAIL:], start + heard.size - TAIL, SAMPLE_RATE, held.hz)[0] - held.heard) / step
                self._correct(one, held, tone, added)
            if not tone.share or self.at / SAMPLE_RATE >= held.until:
                tone.frozen = False
                if one is not None and held.weight and one.anchor is None:
                    one.anchor = one.path  # after a stall: the new path to keep near
                del self.refining[id(tone)]

    def _correct(self, one: Tested, held: Refining, tone: Tone, added: complex) -> None:
        # While playing, the speakers are heard somewhat differently than when tested. A reading far from that is a
        # hum whose pitch moved while it was held. After a stall the path may have turned by any angle.
        turned = added / (one.anchor or one.path)
        if not SIZE[0] < abs(turned) < SIZE[1] or (one.anchor is not None and abs(np.angle(turned)) > TURNED):
            return
        weight = abs(tone.command - held.command) ** 2  # a bigger change shows the path better
        held.weight += weight
        held.mean += (added - held.mean) * weight / held.weight
        # A wavering hum is in every reading of a hold: the less sure the test, the less a tested path follows them.
        follow = max(FOLLOWED_LEAST, 1.0 - 4.0 * one.spread)
        wanted = held.mean if one.anchor is None else one.anchor + follow * (held.mean - one.anchor)
        most = PATH_STEP * abs(one.path)  # no big jump, but after a stall: any angle then
        if one.anchor is not None and abs(wanted - one.path) > most:
            wanted = one.path + (wanted - one.path) / abs(wanted - one.path) * most
        one.path = wanted
        tone.hum.z = held.heard - one.path * held.command  # the hum without what we played then
        self._log("path", hz=held.hz, path=complex(one.path))

    def _listen_alone(self, grown: list[float]) -> None:
        self.hush()
        self.rig.sleep(2.5)
        heard, start = self.rig.mac.recent(2.0)
        still = {hz: self.guard.heard_alone(hz, abs(reading(heard, start, SAMPLE_RATE, hz)[0])) for hz in grown}
        self._restart(self.rig.mac.heard_samples)
        self._log("listened alone", grown=grown, still_loud=[hz for hz in grown if still[hz]])
        for hz in (hz for hz in grown if not still[hz]):
            if self.guard.strikes(hz) < TONE_STRIKES:
                self.say(f"{hz:.0f} Hz seemed to grow: silent for a moment. It fades back in by itself.")
            else:
                self.app.refused.append(hz)
                self.say(f"{hz:.0f} Hz: left alone from now on, it kept growing while being cancelled.")
        if self.guard.give_up:
            self.stopped = ("the noise kept seeming to grow while cancelling and stopped when silenced, so "
                            "something changed since the speaker test: volume, lid or something on the desk")
            self.say(f"off: {self.stopped}. Start again.")

    def _carry_on(self, why: str) -> None:
        """After a stall or a change of volume: silent, listen, and fade back in. The test is not run again."""
        self.hush()
        self.say(f"silent for a moment: {why}. It fades back in by itself.")
        self._log("spoiled", why=why, stream_stalls=self.rig.mac.slips, slip=dict(self.rig.mac.last_slip))
        self.guard.forget()
        for one in self.tested:
            one.anchor = None
        self.rig.watch()
        self._restart(self.rig.mac.heard_samples)

    def _say_stronger(self) -> None:
        if any(t.command for t in self.app.tones) and all(t.own for t in self.app.tones if t.command):
            self.say("y: already at full strength, as set before")
            return
        playing = ", ".join(f"{t.hum.hz:.0f} Hz" for t in self.app.tones if t.command)
        if not playing:
            self.say("y: nothing is playing just now, so nothing changes")
            return
        self.say(f"y: {playing} goes to full strength over about 4 seconds. "
                 "If it is not quieter, press n for another setting.")

    def _say_trial(self, context: Context) -> None:
        """Which hum is being tried, and how, each time that changes."""
        hz = self.app.trying
        now = None if hz is None else (round(hz), self.app.setting(hz))
        if now is not None and now != self.trial:
            turned = SETTINGS_DEG[now[1]]
            self.say(f"trying {now[0]} Hz alone at full strength, setting {now[1] + 1} of {len(SETTINGS_DEG)} "
                     f"(timing {turned:+.0f} degrees). Give it 10 s, o compares with off. "
                     "y: that tone got quieter, keep it. n: next setting.")
            self._log("trying", hz=hz, setting=now[1], degrees=turned)
        elif now is None and self.trial is not None and (context.quieter or context.worse):
            kept = ", ".join(f"{t:.0f} Hz" for t in self.app.confirmed) or "none"
            self.say(f"every hum has had its turn. Kept: {kept}.")
        self.trial = now

    def _note(self, context: Context) -> None:
        tones = [{"hz": t.hum.hz, "level": abs(t.hum.z), "command": t.command, "lost": t.hum.lost,
                  "strength": t.strength, "expected_db": self.expected_db(t), "held": t.frozen,
                  "mic_hz": abs(reading(self._raw, self._raw_start, SAMPLE_RATE, t.hum.hz)[0]) if self._raw.size
                  else 0.0} for t in self.app.tones]
        self._log("second", tones=tones, silent=self.app.silent_because, confirmed=list(self.app.confirmed),
                  moved_on=list(self.app.moved_on), trying=self.app.trying,
                  worse=context.worse)
        now = ", ".join(f"{t.played_hz:.0f} Hz" for t in self.app.tones if t.command) or "nothing"
        if now == "nothing" and self.app.silent_because:
            now = f"nothing, {self.app.silent_because}"
        if now != self.said:
            self.said = now
            self.say(f"playing against: {now}")

    def _log(self, kind: str, **values: object) -> None:
        self.history.append({"t": self.at / SAMPLE_RATE, "kind": kind, **values})
