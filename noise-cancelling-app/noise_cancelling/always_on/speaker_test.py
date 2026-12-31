"""How does the microphone hear each speaker, at the pitch of a hum that will not stop? Start at `measure`.

All hums not yet tried are tried together, softly: nothing, the left speaker, nothing, the right, round after
round. What a speaker adds is each turn less the quiet turns just before and after it, so a hum that wavers
slowly drops out, and many rounds average out the rest. It ends when the average is sure enough, and grows louder
only where the hum's own wavering is too much for the tone. Anti-tones already playing continue during the test.

Where a saved setting says how the two speakers were heard, `probe` plays one turn to find the timing alone.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.always_on.decide import CAUTIOUS
from noise_cancelling.always_on.follow import reading
from noise_cancelling.play.mac_audio import SAMPLE_RATE

SETTLE_SEC, WINDOW_SEC = 0.25, 0.4  # of each turn: the change reaching the microphone, then the reading
ROUNDS_LEAST, ROUNDS_MOST = 2, 6  # a round is about 4 s
FIRST_LOUDNESS = 0.015  # per speaker, of full scale
SURE = 0.2  # the standard error of both speakers' path, as a share of it, that is enough
ENOUGH = 0.4  # and what will still do after the last round: fading in corrects the path further


SPEAKERS_APART_DB = 13.0  # one speaker this much weaker than the other at the microphone: a dip
HARDLY = 0.15  # a sound adding less than this share of the hum is hardly heard
# A probe of known speakers is soft: it adds at most `PROBE_SHARE` of the hum's level, a swell or dip of about 1 dB
# instead of 3. How loud they are heard is taken from it only when its halves agree to `CLEAR_DOUBT`, else as saved,
# since a hum that wavers upsets one short reading by a third. It is believed if its halves differ by less than
# `PROBE_DOUBT` of what was heard (`SOFT_DOUBT` for the soft one), and it does not hear them wholly louder or weaker
# than saved, as after a change of volume or a moved Mac.
PROBE_DOUBT, PROBE_SIZE = 0.5, (0.5, 2.0)
PROBE_SHARE, CLEAR_DOUBT, SOFT_DOUBT = 0.15, 0.05, 0.3


@dataclass
class Tested:
    hz: float
    path: complex  # both speakers to the microphone, at `hz`
    bad: str = ""  # why this hum is not to be played against
    anchor: complex | None = None  # the path as first measured: later readings must be near it
    spread: float = 0.0  # how unsure the test was: a wavering hum, which also misleads the later readings
    split: tuple[complex, complex] = (0.5, 0.5)  # each speaker's share of `path`
    level: float = 0.0  # of the hum when tested
    late: float = 0.0  # the sound system's `late_sec` and `unmeasured` stalls that `path` allows for
    unmeasured: int = 0


@dataclass
class Speakers:
    left: complex  # microphone per unit of command
    right: complex
    spread: float  # the standard error of `left + right`, as a share of it
    loudness: float  # of the last round
    rounds: int

    @property
    def sure(self) -> bool:
        return self.spread < ENOUGH


@dataclass
class _Hum:
    hz: float
    loudness: float = FIRST_LOUDNESS
    done: bool = False
    added: list[tuple[int, complex, float]] = field(default_factory=list)  # speaker, what, loudness


def measure(play: Callable[[list[tuple[float, complex, complex]]], None], rig, hums: list[float],
            playing: list[tuple[float, complex, complex]], largest: float,
            settle: float = SETTLE_SEC) -> list[Speakers]:
    """Each of `hums` tried; `playing` (pitch, left, right) goes on. `play` takes (pitch, left, right) for each."""
    tried = [_Hum(hz) for hz in hums]
    going = list(playing)

    def turn(speaker: int | None) -> np.ndarray:
        play(going + _tones(tried, speaker, largest))
        rig.sleep(settle + WINDOW_SEC)
        heard, start = rig.mac.recent(WINDOW_SEC)
        return np.array([reading(heard, start, SAMPLE_RATE, hum.hz)[0] for hum in tried])

    found = [Speakers(0j, 0j, np.inf, 0.0, 0) for _ in hums]
    before = turn(None)
    offs = [before]
    for rounds in range(1, ROUNDS_MOST + 1):
        for speaker in (0, 1):
            during, after = turn(speaker), turn(None)
            for hum, what in zip(tried, during - (before + after) / 2, strict=True):
                if not hum.done:
                    hum.added.append((speaker, complex(what), hum.loudness))
            before = after
            offs.append(after)
        if rounds == 1:
            _judge_quickly(tried, found, offs, largest)
        elif rounds >= ROUNDS_LEAST:
            _judge(tried, found, rounds, largest)
        if all(hum.done for hum in tried):
            break
    play(going)
    return found


def probe(play: Callable[[list[tuple[float, complex, complex]]], None], rig, hz: float,
          playing: list[tuple[float, complex, complex]], largest: float,
          settle: float = SETTLE_SEC, loud: float = FIRST_LOUDNESS) -> tuple[complex, float]:
    """Both speakers at once, one turn, for a pitch whose speakers are known but for their timing.

    Nothing plays at `hz` yet, so what was just heard is the quiet before. Returns the microphone per unit of command
    on both, and how much the two halves of the turn differ, as a share of what the speakers added.
    """
    def read(seconds: float) -> list[complex]:
        heard, start = rig.mac.recent(seconds)
        half = heard.size // 2
        return [complex(reading(heard[i * half : (i + 1) * half], start + i * half, SAMPLE_RATE, hz)[0])
                for i in (0, 1)]

    loud = min(loud, largest)
    before = sum(read(2 * WINDOW_SEC)) / 2
    play([*playing, (hz, complex(loud), complex(loud))])
    rig.sleep(settle + 2 * WINDOW_SEC)
    first, second = read(2 * WINDOW_SEC)
    play(list(playing))
    added = (first + second) / 2 - before
    return added / loud, abs(second - first) / max(abs(added), 1e-12)


def check(play: Callable, rig, hz: float, playing: list, largest: float, settle: float, level: float,
          size: float) -> tuple[complex, float, float, float]:
    """A probe of speakers known to be heard `size` loud, against a hum at `level`: soft, then plainly if need be.

    What was read, its doubt, how loud against `size`, and how loudly it was played.
    """
    soft = min(FIRST_LOUDNESS, PROBE_SHARE * level / max(size, 1e-12))
    for loud in (soft, FIRST_LOUDNESS):
        read, doubt = probe(play, rig, hz, playing, largest, settle, loud)
        heard = abs(read) / max(size, 1e-12)
        if doubt <= (SOFT_DOUBT if loud == soft else PROBE_DOUBT) and PROBE_SIZE[0] < heard < PROBE_SIZE[1]:
            break
    return read, doubt, heard, loud


def why_not(left: complex, right: complex, level: float, knob: complex | None, largest: float) -> str:
    """Why a hum at `level` is left alone with speakers heard like this; "" where it is not."""
    both, apart = abs(left + right), np.abs([left, right])
    if both * largest < HARDLY * level:
        return "the Mac hears its speakers badly there"
    if 20.0 * abs(np.log10(max(apart[0], 1e-12) / max(apart[1], 1e-12))) > SPEAKERS_APART_DB:
        return "one speaker is hardly heard"
    if knob is not None and CAUTIOUS * abs(knob) * level / max(both, 1e-12) > largest:
        return "the hum is louder than the speakers may answer"
    return ""


def _tones(tried: list[_Hum], speaker: int | None, largest: float) -> list[tuple[float, complex, complex]]:
    """One turn: the test tone of each hum still being tried, on `speaker` alone or on neither."""
    tones = []
    for hum in tried:
        on = [0j, 0j]
        if speaker is not None and not hum.done:
            on[speaker] = complex(min(hum.loudness, largest))
        tones.append((hum.hz, on[0], on[1]))
    return tones


def _judge(tried: list[_Hum], found: list[Speakers], rounds: int, largest: float) -> None:
    """Which hums are sure enough; the others get louder."""
    for i, hum in enumerate(tried):
        if not hum.done:
            found[i] = _average(hum.added, hum.loudness, rounds)
            hum.done = found[i].spread < SURE
            hum.loudness = hum.loudness if hum.done else min(2 * hum.loudness, largest)


def _judge_quickly(tried: list[_Hum], found: list[Speakers], offs: list[np.ndarray], largest: float) -> None:
    """A clean tone is settled by one round: the quiet turns agree so well that nothing more is to be learnt."""
    wobble = np.abs(offs[1] - (offs[0] + offs[2]) / 2)  # how far a quiet turn is from what its neighbours say
    for i, hum in enumerate(tried):
        (_, left, loud), (_, right, _) = hum.added[:2]
        spread = float(np.sqrt(3.0) * wobble[i] / max(abs(left + right), 1e-12))  # three readings in each difference
        if spread < SURE / 2:
            found[i] = Speakers(left / loud, right / loud, spread, loud, 1)
            hum.done = True


def _average(added: list[tuple[int, complex, float]], loudness: float, rounds: int) -> Speakers:
    paths, variance = [], 0.0
    for speaker in (0, 1):
        said = np.array([what for one, what, _ in added if one == speaker])
        loud = np.array([at for one, _, at in added if one == speaker])
        path = np.sum(said * loud) / np.sum(loud**2)
        variance += float(np.sum(np.abs(said - path * loud) ** 2) / (said.size - 1) / np.sum(loud**2))
        paths.append(complex(path))
    spread = np.sqrt(variance) / max(abs(paths[0] + paths[1]), 1e-12)
    return Speakers(paths[0], paths[1], float(spread), loudness, rounds)
