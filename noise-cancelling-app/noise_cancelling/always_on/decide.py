"""What should the Mac play right now, with nobody asking it to? Start at `AlwaysOn.step`.

Once a second it is given what the MacBook microphone heard, and answers with the command for each hum. It takes
the low tones that `profile.py` can guess and that have held still longer than a note or a voice does, plays them
softly and keeps them going through music, talk and calls (`follow.py`). A tone fades out only when it has gone
or its timing is no longer known, and all of them when the chair is empty. Nothing is stored or sent anywhere.

The microphone and the speakers share the Mac's sample clock, so a command is a complex number per pitch:
the sound `Re(command * exp(2j*pi*hz*t))`, with `t` counted in samples from the start.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.follow import Hum
from noise_cancelling.always_on.profile import LOWEST_HZ, TRY_HIGHEST_HZ, TRY_LOWEST_HZ, predicted_knob
from noise_cancelling.always_on.take import QUICK_SEC, SAVED_SEC, TAKE_SEC, clean_hum, new_hums
from noise_cancelling.listen.hum_check import a_weight
from noise_cancelling.solve.ear_positions import high_tone_share
from noise_cancelling.solve.start_guess import start_guess

RATE = 48_000
LOOK_EVERY_SEC = 1
SAME_HZ = 1.0
DIP_DB = 12.0  # the speakers this much weaker at the microphone than at the pitches around: not sure
MOST_TONES = 3
DROP_SEC = 30  # silent this long, and a tone is forgotten
AWAY_SEC = 10  # without a face before the chair is empty; the camera often loses it for a few seconds
SETTINGS_DEG = (0.0, 90.0, -90.0, 180.0)  # from the profile's timing: tried in turn while the answer is "no"
CAUTIOUS, TRUSTED = 0.5, 1.0  # strength before and after the listener has said a hum got quieter
RISE_PER_SEC, FALL_PER_SEC = 0.4, 1.0  # share of full: in over 2.5 s, out within 1 s
STRONGER_PER_SEC = 0.15  # after a yes: not all at once
PLAYING_GAIN = 0.5  # of each reading taken in while playing: a wrong path then settles instead of swinging
SETTLE_SEC = 1.0  # after a gap, listen this long before playing again
STEP_MOST = 0.15  # of the setting's size: the most one move towards the listener's own setting changes it
HOLD_SEC = 1.5  # after the listener changed a setting, the hum is held: readings would mix two settings


@dataclass
class Context:
    face: bool = True  # the camera sees someone
    worse: bool = False  # the listener pressed "worse"
    quieter: bool = False  # the listener said it got quieter
    off: bool = False  # the listener switched the anti-tones off, to compare
    mac_sound: np.ndarray | None = None  # the Mac's own music or call as the microphone hears it, if known
    away_m: float = 0.0  # how far the head has moved since the settings were made


@dataclass
class Tone:
    hum: Hum
    share: float = 0.0  # how far it is faded in, 0 to 1
    command: complex = 0j
    played_hz: float = 0.0
    silent_sec: float = 0.0
    strength: float = 0.0  # as now played: moves to what it should be
    before: tuple[float, complex] = (0.0, 0j)  # what played until the latest change takes effect
    frozen: bool = False  # play on at the hum as last heard, without following it
    wait_sec: float = 0.0
    checked: bool = False  # its speakers were probed a moment ago: in at full at once, not faded
    main: bool = False  # the loudest: played in full
    own: tuple[complex, complex] | None = None  # the listener's setting, per speaker, times what cancels at the Mac
    times: tuple[complex, complex] = (0j, 0j)  # as now played, the same way
    pair: tuple[complex, complex] = (0j, 0j)  # the command for each speaker; `command` is what they add up to
    moves: list[tuple[float, complex]] = field(default_factory=list)  # (when heard, command until then), this second
    held_sec: float = 0.0
    dip: float = 1.0  # turned down for a moment, to check the path (`spot_check.py`)
    checking: bool = False  # not followed meanwhile; unlike `frozen`, the runaway guard goes on watching


@dataclass
class AlwaysOn:
    path: Callable[[float], complex]  # both speakers to the MacBook microphone; 0 where not tested or not sure
    largest: float  # the speakers' limit for a command, as elsewhere in the app
    model: str = "stand-in"
    split: Callable[[float], tuple[complex, complex]] = lambda hz: (0.5, 0.5)  # each speaker's share of `path`
    recall: Callable[[float], tuple[complex, complex] | None] = lambda hz: None  # a setting saved for this pitch
    strength: float = CAUTIOUS
    rate: int = RATE
    tones: list[Tone] = field(default_factory=list)
    refused: list[float] = field(default_factory=list)  # pitches the listener called worse
    confirmed: list[float] = field(default_factory=list)  # and quieter: a yes says nothing about other hums
    asked: list[float] = field(default_factory=list)  # pitches the listener asked to try, outside the guess's reach
    moved_on: list[float] = field(default_factory=list)  # a pitch once for each "no" to a setting of it
    tuning: bool = False  # one hum at a time, after a "not quieter"
    trying: float | None = None  # the pitch now being tried
    silent_because: str = ""
    noise: np.ndarray = field(default_factory=lambda: np.zeros(0))  # the last step's sound, ours taken off
    _noise: np.ndarray = field(default_factory=lambda: np.zeros(0))
    _samples: int = 0
    _since_look: float = 0.0
    _away_sec: float = 0.0
    away_m: float = 0.0  # how far the head is from where the settings were made, as the camera sees it
    switch_sec: float = 0.0  # when the latest commands reach the microphone, set by who plays them

    @property
    def listened(self) -> np.ndarray:
        """The sound at the microphone since the last gap, ours taken off, at most `TAKE_SEC` of it."""
        return self._noise

    def step(self, heard: np.ndarray, context: Context) -> dict[float, complex]:
        """`heard` is the last second at the microphone; the answer is what to play next, by pitch."""
        seconds = heard.size / self.rate
        self.away_m = context.away_m
        first = self._samples
        self._samples += heard.size
        noise = heard - self._own((first + np.arange(heard.size)) / self.rate)
        if context.mac_sound is not None:
            noise = noise - context.mac_sound
        self.noise = noise
        self._noise = np.concatenate([self._noise, noise])[-TAKE_SEC * self.rate :]
        self._away_sec = 0.0 if context.face else self._away_sec + seconds
        self._answer(context)
        away = "nobody at the desk" if self._away_sec >= AWAY_SEC else ""
        self.silent_because = "switched off" if context.off else away
        self._lead()
        for tone in self.tones:
            tone.held_sec = max(0.0, tone.held_sec - seconds)
            if not (tone.frozen or tone.checking or tone.held_sec):
                tone.hum.hear(noise, first, self.rate, PLAYING_GAIN if tone.command else 1.0)
            self._set(tone, seconds)
        self.tones = [t for t in self.tones if t.silent_sec < DROP_SEC]
        self._since_look += seconds
        if self._since_look >= LOOK_EVERY_SEC:
            self._since_look = 0.0
            self._look()
        return {t.played_hz: t.command for t in self.tones if t.command}

    def _answer(self, context: Context) -> None:
        """"Quieter" keeps what plays. The first "not quieter" starts on one hum at a time, loudest as heard first,
        at full strength, so that each can be judged by ear and keeps its own answer."""
        if context.worse and (mine := [t for t in self.tones if t.share > 0 and t.own]):
            for tone in mine:  # "not quieter" of the listener's own setting: back to the guess
                tone.own, self.recall = None, _without(self.recall, tone.hum.hz)
        elif context.worse:
            unsure = [t.hum.hz for t in self.tones if t.share > 0 and not _near(t.hum.hz, self.confirmed)]
            if self.trying is not None:
                self._not_quieter(self.trying)
            elif unsure:
                self.tuning = True
            else:
                self.refused += [t.hum.hz for t in self.tones if t.share > 0]
        if context.quieter:
            playing = [t.hum.hz for t in self.tones if t.share > 0]
            self.confirmed += playing if self.trying is None else [self.trying]
        if self.tuning:
            self._pick()

    def _not_quieter(self, hz: float) -> None:
        if self.setting(hz) == len(SETTINGS_DEG) - 1:
            self.refused.append(hz)
            return
        self.moved_on.append(hz)
        for tone in self.tones:
            if abs(tone.hum.hz - hz) <= SAME_HZ:
                tone.share = tone.strength = 0.0  # the next setting fades in

    def _pick(self) -> None:
        """The hum being tried stays until it has its answer; then the loudest one without."""
        left = [t for t in self.tones if self.path(t.hum.hz) != 0 and self._guess(t.hum.hz) is not None
                and not _near(t.hum.hz, self.confirmed) and not _near(t.hum.hz, self.refused)]
        same = next((t for t in left if self.trying is not None and abs(t.hum.hz - self.trying) <= SAME_HZ), None)
        chosen = same or max(left, key=lambda t: abs(t.hum.z) ** 2 * float(a_weight(t.hum.hz)), default=None)
        self.trying = None if chosen is None else chosen.hum.hz
        self.tuning = chosen is not None

    def setting(self, hz: float) -> int:
        """Which of `SETTINGS_DEG` a hum at this pitch is at."""
        return min(sum(abs(hz - other) <= SAME_HZ for other in self.moved_on), len(SETTINGS_DEG) - 1)

    def skip_to(self, sample: int, playing_on: bool = False) -> None:
        """Carry on after a gap: the hums are kept and fade in anew, but for those `playing_on` through it."""
        gap = sample - self._samples
        keep = playing_on and 0 <= gap <= self.rate // 2  # after a test that was listened through: a few ms short
        self._noise = np.concatenate([self._noise, np.zeros(gap)])[-TAKE_SEC * self.rate :] if keep else np.zeros(0)
        self._samples, self._since_look = sample, 0.0
        for tone in self.tones:
            if playing_on and tone.command:
                tone.before, tone.moves = (tone.played_hz, tone.command), []
                continue
            self.silence(tone)

    def overhear(self, noise: np.ndarray) -> None:
        """Take in sound only to find new hums later: what plays meanwhile is at pitches already known."""
        self._samples += noise.size
        self._noise = np.concatenate([self._noise, noise])[-TAKE_SEC * self.rate :]

    def silence(self, tone: Tone) -> None:
        """Nothing of ours on this hum from now: it is heard anew, and fades back in."""
        tone.share, tone.strength, tone.command, tone.before, tone.frozen = 0.0, 0.0, 0j, (0.0, 0j), False
        tone.hum.variance = abs(tone.hum.z) ** 2  # its timing may have moved: take the next reading as it is
        tone.hum.surprised = tone.hum.quiet = 0
        tone.moves, tone.pair, tone.held_sec = [], (0j, 0j), 0.0
        tone.wait_sec, tone.dip, tone.checking = SETTLE_SEC, 1.0, False

    def _own(self, times: np.ndarray) -> np.ndarray:
        """What the microphone hears of the Mac's own anti-tones."""
        own = np.zeros(times.size)
        for tone in self.tones:
            until = [self.switch_sec, *(at for at, _ in tone.moves)]
            played = [tone.before, *((tone.played_hz, c) for _, c in tone.moves), (tone.played_hz, tone.command)]
            for (hz, command), start, end in zip(played, [-np.inf, *until], [*until, np.inf], strict=True):
                if command:
                    heard = (times >= start) & (times < end)
                    own[heard] += np.real(self.path(hz) * command * np.exp(2j * np.pi * hz * times[heard]))
        return own

    def nudge(self, heard_at: float) -> bool:
        """Between steps: move towards the listener's own settings, a little. True if anything changed."""
        changed = False
        for tone in self.tones:
            if tone.own is None or not tone.command or _close(tone.times, tone.own):
                continue
            tone.moves.append((heard_at, tone.command))
            tone.times = _towards(tone.times, tone.own)
            self._command(tone)
            tone.held_sec, tone.frozen, changed = HOLD_SEC, False, True
        return changed

    def _command(self, tone: Tone) -> None:
        cancel = -tone.hum.z / self.path(tone.hum.hz)
        share = tone.share * tone.dip * high_tone_share(tone.hum.hz, self.away_m)
        pair = [complex(share * times * cancel) for times in tone.times]
        tone.pair = tuple(one / max(1.0, abs(one) / self.largest) for one in pair)
        tone.command = complex(sum(part * one for part, one in zip(self.split(tone.hum.hz), tone.pair, strict=True)))

    def _look(self) -> None:
        """Take on the tones that have held still for all of the last `TAKE_SEC`."""
        if self._noise.size < TAKE_SEC * self.rate:
            self._look_quickly()
            return
        known = [t.hum.hz for t in self.tones]
        first = self._samples - self._noise.size
        found = new_hums(self._noise, first, self.rate, known)
        taken = [*known, *(hum.hz for hum in found)]
        others = new_hums(self._noise, first, self.rate, taken, (TRY_LOWEST_HZ, TRY_HIGHEST_HZ))
        for hum in [*found, *(hum for hum in others if self.recall(hum.hz) or _near(hum.hz, self.asked))]:
            if len(self.tones) < MOST_TONES and all(abs(hum.hz - t.hum.hz) > SAME_HZ for t in self.tones):
                self.tones.append(Tone(hum))

    def _look_quickly(self) -> None:
        """One clean tone and nothing else needs no long listening, and one set before even less."""
        if self.tones or self._noise.size < SAVED_SEC * self.rate:
            return
        seconds = QUICK_SEC if self._noise.size >= QUICK_SEC * self.rate else SAVED_SEC
        part = self._noise[-seconds * self.rate :]
        hum = clean_hum(part, self._samples - part.size, self.rate, self.recall)
        if hum and (seconds == QUICK_SEC or self.recall(hum.hz)):
            self.tones.append(Tone(hum))

    def _lead(self) -> None:
        """The loudest hum as heard is played in full from the start: at half strength few are heard to drop."""
        if any(t.main or _near(t.hum.hz, self.confirmed) for t in self.tones):
            return
        able = [t for t in self.tones if self.path(t.hum.hz) != 0 and not _near(t.hum.hz, self.refused)]
        if able:
            max(able, key=lambda t: abs(t.hum.z) ** 2 * float(a_weight(t.hum.hz))).main = True

    def _set(self, tone: Tone, seconds: float) -> None:
        """Fade the tone towards where it should be and command it as the hum now is."""
        hum = tone.hum
        tone.before, tone.moves = (tone.played_hz, tone.command), []
        knob = self._guess(hum.hz)
        sure = self.path(hum.hz) != 0 and not in_a_dip(self.path, hum.hz)
        tone.wait_sec = max(0.0, tone.wait_sec - seconds)
        yes, tried = _near(hum.hz, self.confirmed), self.trying is not None and abs(hum.hz - self.trying) <= SAME_HZ
        waiting = self.tuning and not (yes or tried)  # its turn to be tried has not come
        wanted = (not self.silent_because and not hum.lost and knob is not None and sure and not tone.wait_sec
                  and not waiting and not _near(hum.hz, self.refused))
        tone.share, tone.checked = _faded(tone, wanted, seconds), False
        tone.silent_sec = 0.0 if wanted or waiting or self.silent_because else tone.silent_sec + seconds
        tone.played_hz, tone.command, tone.pair = hum.hz, 0j, (0j, 0j)
        if tone.own is None and sure:
            tone.own = self.recall(hum.hz)
        if tone.share > 0.0 and knob is not None and self.path(hum.hz) != 0:
            self._aim(tone, knob, TRUSTED if yes or tried or tone.main else self.strength, seconds)

    def _guess(self, hz: float) -> complex | None:
        """What to play before the listener's own setting: outside the profile's reach, only where kept or asked for."""
        knob = predicted_knob(self.model, hz)
        if knob is None and TRY_LOWEST_HZ <= hz <= TRY_HIGHEST_HZ:
            if own := self.recall(hz):
                knob = complex(own[0] + own[1]) / 2
            elif _near(hz, self.asked):
                # Above the profile its guess can be over five times what cancels at the Mac, which only makes the hum
                # grow there until the runaway stop fires: start from cancelling at the Mac, and let the ear lead.
                knob = start_guess(hz, self.model) if hz < LOWEST_HZ else 1.0 + 0j
        return knob

    def start_now(self, hz: float, unheard_sec: float) -> None:
        """Play the tone at `hz` at once, on the hum as last heard: a probe has just shown the speakers to be right.

        The hum is not followed for `unheard_sec`, while the microphone still hears the probe."""
        for tone in self.tones:
            if abs(tone.hum.hz - hz) <= SAME_HZ:
                tone.checked, tone.wait_sec = True, 0.0
                self._set(tone, 0.0)
                tone.held_sec = unheard_sec

    def _aim(self, tone: Tone, knob: complex, aim: float, seconds: float) -> None:
        """Command a tone that plays: the guess, or the listener's own setting."""
        knob *= np.exp(1j * np.radians(SETTINGS_DEG[self.setting(tone.hum.hz)]))
        tone.strength = min(aim, tone.strength + STRONGER_PER_SEC * seconds) if tone.strength else aim
        if tone.own is None:
            tone.times = (complex(tone.strength * knob),) * 2
        else:  # a tone that is not yet heard starts at the listener's setting
            tone.times = _towards(tone.times, tone.own) if tone.before[1] else tone.own
        self._command(tone)


def _faded(tone: Tone, wanted: bool, seconds: float) -> float:
    """The tone's share after `seconds` more of fading in or out."""
    rise = 1.0 if tone.checked else RISE_PER_SEC * seconds
    return float(np.clip(tone.share + (rise if wanted else -FALL_PER_SEC * seconds), 0.0, 1.0))


def _close(one: tuple[complex, complex], other: tuple[complex, complex]) -> bool:
    return max(abs(a - b) for a, b in zip(one, other, strict=True)) < 1e-9


def _towards(now: tuple[complex, complex], wanted: tuple[complex, complex]) -> tuple[complex, complex]:
    """One gradual move: at most `STEP_MOST` of the setting's size."""
    moved = []
    for a, b in zip(now, wanted, strict=True):
        most = STEP_MOST * max(abs(a), abs(b))
        moved.append(b if abs(b - a) <= most else a + (b - a) / abs(b - a) * most)
    return moved[0], moved[1]


def _without(recall: Callable, hz: float) -> Callable:
    return lambda other: None if abs(other - hz) <= SAME_HZ else recall(other)


def _near(hz: float, pitches: list[float]) -> bool:
    return any(abs(hz - other) <= SAME_HZ for other in pitches)


def in_a_dip(path: Callable[[float], complex], hz: float) -> bool:
    """Whether the microphone sits where the speakers hardly reach at `hz`. What cancels there then says nothing
    about the ears. A stand-in until "Minimize the calibration users need" has its own detection."""
    around = [abs(path(hz * 2.0 ** (step / 6.0))) for step in (-3, -2, -1, 1, 2, 3)]
    return bool(abs(path(hz)) < np.median(around) * 10.0 ** (-DIP_DB / 20.0))
