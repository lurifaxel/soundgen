"""What should the Mac play right now, with nobody asking it to? Start at `AlwaysOn.step`.

Once a second it is given what the MacBook microphone heard and what else is going on, and answers with the
command for each hum. It takes the low, steady tones that stand out and that `profile.py` can guess, plays them
softly and fades them away when they stop, or when it should be silent: music or a call, someone talking, an
empty chair. Nothing is stored or sent anywhere.

The microphone and the speakers share the Mac's sample clock, so a command is a complex number per pitch:
the sound `Re(command * exp(2j*pi*hz*t))`, with `t` counted in samples from the start.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.profile import HIGHEST_HZ, LOWEST_HZ, predicted_knob
from noise_cancelling.hunt.hums import TALK_DB, unevenness_db
from noise_cancelling.listen.hum_check import stands_out_db
from noise_cancelling.listen.tones import find_tones

RATE = 48_000
LISTEN_SEC = 4  # of the noise, kept for finding tones and hearing talk
TAKE_AFTER = 3  # looks in a row before a tone is taken
DROP_AFTER = 2  # looks without it before it is let go
SAME_HZ = 1.0
STANDS_OUT_DB = 6.0
MOST_TONES = 3
AWAY_SEC = 10  # without a face before the chair is empty; the camera often loses it for a few seconds
CAUTIOUS, TRUSTED = 0.5, 1.0  # strength before and after the listener has said it got quieter here
RISE_PER_SEC, FALL_PER_SEC = 0.2, 1.0  # share of full: in over 5 s, out within 1 s


@dataclass
class Context:
    other_audio: bool = False  # the Mac is playing something: music, a video, a call
    mic_in_use: bool = False  # another app records
    face: bool = True  # the camera sees someone
    worse: bool = False  # the listener pressed "worse"
    quieter: bool = False  # the listener said it got quieter


@dataclass
class Tone:
    hz: float
    seen: int = 1
    missed: int = 0
    share: float = 0.0  # how far it is faded in, 0 to 1
    command: complex = 0j


@dataclass
class AlwaysOn:
    path: Callable[[float], complex]  # both speakers together to the MacBook microphone, from a speaker test
    largest: float  # the speakers' limit for a command, as elsewhere in the app
    model: str = "stand-in"
    strength: float = CAUTIOUS
    tones: list[Tone] = field(default_factory=list)
    refused: list[float] = field(default_factory=list)  # pitches the listener called worse
    silent_because: str = ""
    _noise: np.ndarray = field(default_factory=lambda: np.zeros(0))
    _samples: int = 0
    _away_sec: float = 0.0

    def step(self, heard: np.ndarray, context: Context) -> dict[float, complex]:
        """`heard` is the last second or so at the microphone; the answer is what to play next, by pitch."""
        seconds = heard.size / RATE
        times = (self._samples + np.arange(heard.size)) / RATE
        self._samples += heard.size
        noise = heard - self._own(times)
        self._noise = np.concatenate([self._noise, noise])[-LISTEN_SEC * RATE :]
        self._away_sec = 0.0 if context.face else self._away_sec + seconds
        if context.worse:
            self.refused += [t.hz for t in self.tones if t.share > 0]
        if context.quieter:
            self.strength = TRUSTED
        self.silent_because = self._why_silent(context)
        if not (context.other_audio or context.mic_in_use):  # the Mac's own music is not a hum to look for
            self._look()
        for tone in self.tones:
            self._set(tone, noise, times, seconds)
        return {t.hz: t.command for t in self.tones if t.command}

    def _own(self, times: np.ndarray) -> np.ndarray:
        """What the microphone hears of the Mac's own anti-tones."""
        own = np.zeros(times.size)
        for tone in self.tones:
            if tone.command:
                own += np.real(self.path(tone.hz) * tone.command * np.exp(2j * np.pi * tone.hz * times))
        return own

    def _why_silent(self, context: Context) -> str:
        if context.other_audio or context.mic_in_use:
            return "the Mac is in use for sound"
        if self._away_sec >= AWAY_SEC:
            return "nobody at the desk"
        if self._noise.size >= RATE and unevenness_db(self._noise, RATE) > TALK_DB:
            return "talk or other sounds coming and going"
        return ""

    def _look(self) -> None:
        if self._noise.size < LISTEN_SEC * RATE:
            return
        found = [t["frequency_hz"] for t in find_tones(self._noise, RATE, max_tones=MOST_TONES, low_hz=LOWEST_HZ,
                                                       high_hz=HIGHEST_HZ)]
        found = [hz for hz in found if stands_out_db(self._noise, hz, RATE) >= STANDS_OUT_DB]
        for tone in self.tones:
            same = next((hz for hz in found if abs(hz - tone.hz) <= SAME_HZ), None)
            if same is None:
                tone.missed += 1
            else:
                found.remove(same)
                tone.hz = same  # a mains hum drifts a little; `_set` times the command anew
                tone.seen, tone.missed = tone.seen + 1, 0
        self.tones = [t for t in self.tones if t.missed < DROP_AFTER or t.share > 0]
        for hz in found:
            if len(self.tones) < MOST_TONES and all(abs(hz - t.hz) > SAME_HZ for t in self.tones):
                self.tones.append(Tone(hz))

    def _set(self, tone: Tone, noise: np.ndarray, times: np.ndarray, seconds: float) -> None:
        """Fade the tone towards where it should be and time it by the latest second of noise."""
        knob = predicted_knob(self.model, tone.hz)
        wanted = (not self.silent_because and knob is not None and tone.seen >= TAKE_AFTER
                  and tone.missed < DROP_AFTER and all(abs(tone.hz - hz) > SAME_HZ for hz in self.refused))
        step = (RISE_PER_SEC if wanted else -FALL_PER_SEC) * seconds
        tone.share = float(np.clip(tone.share + step, 0.0, 1.0))
        if tone.share == 0.0:
            tone.command = 0j
            return
        if tone.missed:  # not heard just now: fade on the last timing
            tone.command *= min(1.0, tone.share / max(tone.share - step, 1e-9))
            return
        heard = 2.0 * np.mean(noise * np.exp(-2j * np.pi * tone.hz * times))
        command = tone.share * self.strength * knob * -heard / self.path(tone.hz)
        tone.command = complex(command / max(1.0, abs(command) / self.largest))
