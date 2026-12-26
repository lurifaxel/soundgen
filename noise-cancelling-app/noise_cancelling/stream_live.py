"""Cancel where the phone is, with the phone's sound streamed and the anti-noise worked out all the time.

Start at `StreamLive.run`. It takes the place of `live.Live`, which corrects about once every 1.2 s. Here
each 20 ms of the phone's sound gives, for every tone, what the room would sound like without the speakers
(what the phone heard, less what the speakers are known to have added). That is guessed ahead by the time
a command takes to be heard, and its opposite is played.

Learning takes a few seconds: listen in silence, play a short hiss to time the loop, then test tones to
hear how each pitch arrives. After that four very faint high tones keep the timing: they play all the time,
and a change in how they arrive says how far the loop's delay has moved, whether the clocks have drifted
apart or a piece of sound has gone missing.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable

import numpy as np
from scipy import signal

from noise_cancelling.listen.tones import find_tones

LIMIT = 0.12  # of full scale, all tones together: the same as live mode's, and what the window shows as full
# Test tones sit a little to each side of a tone, where the noise itself is weak, so that they are not confused
# with it. What the speakers do at the tone is read off a straight line through how they arrive.
PROBE_OFFSETS_HZ, PROBE_SEC, PROBE_LEAD_SEC = (-8.0, -4.0, 4.0, 8.0), 1.5, 0.3
PROBE_APART_HZ = 1.5  # a test tone closer than this to a hum or another test tone is not played
HOP_SEC, WINDOW_SEC = 0.02, 0.25
BURST_SEC, BURST_RMS = 0.3, 0.02
SEARCH_SEC = 1.5  # within which the hiss must have arrived
# The timing tones: faint, clear of the hums, and pitched so that no other shift in delay looks much like the
# true one (at most 0.74 as good, within 24 ms).
PILOTS_HZ, PILOT = (1031.0, 1143.0, 1409.0, 1829.0), 0.001
PILOT_SEC, TRACK_EVERY_SEC = 1.0, 0.25
SHIFT_SEC, FAR_SHIFT_SEC = 0.003, 0.012  # looked for near by; farther only when nothing near fits
JUMP_SEC = 0.0004  # more than this at once is a gap in the sound, not the clocks drifting
AGREE, FAR_AGREE = 0.85, 0.9  # of the timing tones' weight that must fit a shift before it is believed
# The test tones must lie near one line: phase and level changing evenly with pitch. Speakers near their low end
# turn the phase fast, which is fine; scattered readings are not.
OFF_LINE_DEG, OFF_LINE_DB, MOST_GROUP_SEC = 35.0, 4.0, 0.05
TAP_HOPS, TAPS = 5, 5  # the predictor looks back half a second, in steps of 0.1 s
FIT_SEC, REFIT_SEC = 15.0, 0.5
STALL_SEC = 0.3  # no sound from the phone for this long: fall silent
WORSE, WORSE_SEC = 2.0, 1.0  # this much louder than the room gets without the speakers, this long: learn again
POOR_SEC = 8.0  # and as long as this louder than without them, on average
TRUST_SEC = 5.0  # how far back the guesses are judged, to play softer what cannot be guessed
RELEARNS_A_MINUTE = 3
TELL_EVERY_SEC = 1.0


def predict(series: np.ndarray, ahead: int, method: str) -> complex:
    """The phasor `ahead` hops after the last of `series`."""
    past = series[-int(FIT_SEC / HOP_SEC) :]
    reach = TAP_HOPS * (TAPS - 1)
    if method == "linear" and len(past) >= reach + ahead + 100:
        ends = np.arange(reach, len(past) - ahead, 2)
        table = np.stack([past[ends - TAP_HOPS * k] for k in range(TAPS)], axis=1)
        wanted = past[ends + ahead]
        ridge = 1e-3 * np.mean(np.abs(wanted) ** 2) * len(wanted)
        weights = np.linalg.solve(table.conj().T @ table + ridge * np.eye(TAPS), table.conj().T @ wanted)
        guess = past[[len(past) - 1 - TAP_HOPS * k for k in range(TAPS)]] @ weights
        most = 1.5 * np.abs(past[-int(2.0 / HOP_SEC) :]).max()
        return complex(guess * min(1.0, most / max(abs(guess), 1e-30)))
    # Carry on as it is: the last value, turned on at the rate it has been turning.
    recent = past[-int(2.0 / HOP_SEC) :]
    turn = np.angle(np.vdot(recent[:-10], recent[10:])) / 10 if len(recent) > 20 else 0.0
    return complex(recent[-1] * np.exp(1j * turn * ahead))


def _phasors(turns: np.ndarray, part: np.ndarray) -> np.ndarray:
    """D for each row of `turns` (e^jt), so that their Re{D e^jt} together come closest to `part`."""
    basis = np.hstack([turns.real.T, -turns.imag.T])  # Re{D e^jt} = Re D cos t - Im D sin t
    shape = np.hanning(part.size)[:, None]
    fit = np.linalg.solve(basis.T @ (shape * basis), basis.T @ (shape[:, 0] * part))
    return fit[: len(turns)] + 1j * fit[len(turns) :]


def _probes(hz: list[float]) -> tuple[list[float], list[int]]:
    """The test tones' pitches, and which hum each is for."""
    probes: list[float] = []
    owner: list[int] = []
    for offset in sorted(PROBE_OFFSETS_HZ, key=abs):  # the near ones of every hum first
        for i, f in enumerate(hz):
            if all(abs(f + offset - other) >= PROBE_APART_HZ for other in hz + probes):
                probes.append(f + offset)
                owner.append(i)
    return probes, owner


def _path_at(offsets: np.ndarray, paths: np.ndarray, weights: np.ndarray) -> tuple[complex | None, str]:
    """What the speakers do at the hum, from how the test tones beside it arrived, or None; and why."""
    if not (np.any(offsets < 0) and np.any(offsets > 0)):
        return None, "not on both sides, so it is left alone"
    order = np.argsort(offsets)
    offsets, paths, weights = offsets[order], paths[order], weights[order]
    phase = np.unwrap(np.angle(paths))
    level = np.log(np.abs(paths))
    fits = [np.polyfit(offsets, values, 1, w=weights) for values in (phase, level)]
    off_phase, off_level = (values - np.polyval(fit, offsets) for values, fit in zip((phase, level), fits, strict=True))
    degrees = float(np.degrees(np.sqrt(np.mean(off_phase**2))))
    decibels = float(20 / math.log(10) * np.sqrt(np.mean(off_level**2)))
    group = -fits[0][0] / (2 * np.pi)  # how much later this pitch arrives than the hiss did
    said = f"{1000 * group:.0f} ms late, {degrees:.0f} degrees and {decibels:.1f} dB off a line"
    if degrees > OFF_LINE_DEG or decibels > OFF_LINE_DB or abs(group) > MOST_GROUP_SEC:
        return None, said + ", too uneven, so it is left alone"
    return complex(np.exp(fits[1][1] + 1j * fits[0][1])), said


class Tone:
    def __init__(self, frequency: float) -> None:
        self.hz = frequency
        self.path: complex | None = None  # phone phasor per unit of command, without the loop's delay
        self.quiet = np.zeros(0, dtype=complex)  # the room without the speakers, one value a hop
        self.off_level = 0.0  # as measured when learning
        self.worse_sec = self.poor_sec = 0.0
        self.heard_level = 0.0
        self.guesses: dict[int, complex] = {}  # by the hop they are about
        self.hops = 0
        self.against = np.zeros(2)  # running sums: guess times truth, and guess squared
        self.louder = 0.0  # running level with the speakers over the level without
        self.learned: list[float] = []  # when it was learned again


class StreamLive:
    def __init__(self, phone, anti, *, max_tones: int = 1, predictor: str = "linear",
                 tell: Callable[[str], object] = print, clock: Callable[[], float] = time.monotonic) -> None:
        self.phone, self.anti, self.max_tones, self.predictor = phone, anti, max_tones, predictor
        self.tell, self.clock = tell, clock
        anti.ramp = True
        self.frequencies: list[float] = []
        self.tones: list[Tone] = []
        self.on = True
        self.history: list[dict] = []
        self.levels: dict[str, float | None] = {}
        self.stream_clock, self.rate = "", 8000.0
        self.first, self.sound = 0, np.zeros(0)  # the phone's sound: sample number of sound[0]
        self.pilot_from: tuple[np.ndarray, float] | None = None  # their phasors and the delay when learned
        self.lag_learned = 0.0
        self.unsure = False  # the delay has just changed and is not yet known again
        self.jump: float | None = None  # a large shift seen once, waiting to be seen again
        self.track_due = math.inf
        self.probe_shapes: list[tuple[float, float, float]] = []  # pitch, phase and size of each test tone
        self.lag = self.lag_at = 0.0  # a command's sample, on the phone's clock, is heard this much later
        self.drift = 0.0  # change of `lag` per phone sample
        self.round_trip = 0.0
        self.done = 0  # phone samples turned into phasors
        self.heard_at = self.told = -math.inf
        self.sync_from: int | None = None  # a hiss is on its way: the phone sample when it was asked for

    # The phone's sound

    @property
    def end(self) -> int:
        return self.first + len(self.sound)

    def _hear(self) -> bool:
        """Take in what has arrived. False when the phone's clock has started over."""
        clock, rate, start, samples = self.phone.stream(self.stream_clock, self.end)
        same = clock == self.stream_clock
        if not same or start != self.end:
            self.stream_clock, self.rate, self.first, self.sound = clock, rate, start, samples
            self.done = start
        else:
            self.sound = np.concatenate([self.sound, samples])
        if len(samples):
            self.heard_at = self.clock()
        spare = len(self.sound) - int(5 * self.rate)
        if spare > 0:
            self.first, self.sound = self.first + spare, self.sound[spare:]
        return same

    def _wait_until(self, number: float) -> None:
        began = self.clock()
        while self.end < number:
            self._hear()
            if self.clock() - began > 8.0:
                raise RuntimeError("no sound from the phone: is its page open and the microphone on?")

    def _phasor(self, hz: float, end: int, seconds: float = WINDOW_SEC) -> complex:
        size = int(seconds * self.rate)
        part = self.sound[end - size - self.first : end - self.first]
        shape = np.hanning(size)
        turns = np.exp(-2j * np.pi * hz / self.rate * np.arange(end - size, end))
        return complex(2 * np.sum(part * shape * turns) / shape.sum())

    def _lag_of(self, number: float) -> float:
        return self.lag + self.drift * (number - self.lag_at)

    def _commands(self, numbers: np.ndarray, end: int) -> np.ndarray:
        """The command of each tone that was audible at phone samples `numbers`: a row per tone."""
        at = (numbers - self._lag_of(end)) * self.anti.sample_rate / self.rate
        sent = list(self.anti.sent)
        if not sent:
            return np.zeros((len(self.tones), len(numbers)), dtype=complex)
        when = np.array([n for n, _ in sent])
        what = np.array([commands for _, commands in sent]).T
        return np.array([np.interp(at, when, row.real, left=0) + 1j * np.interp(at, when, row.imag, left=0)
                         for row in what[: len(self.tones)]])

    def _played(self, i: int, end: int) -> complex:
        """Tone `i`'s command audible in the window ending at phone sample `end`, on average."""
        size = int(WINDOW_SEC * self.rate)
        shape = np.hanning(size)
        return complex(np.sum(shape * self._commands(np.arange(end - size, end), end)[i]) / shape.sum())

    def _room(self, end: int) -> np.ndarray:
        """Each tone's phasor in the room without the speakers, over the window ending at `end`.

        What the speakers added is worked out sample by sample and taken away first, and the tones are then
        fitted all at once, so that two tones close in pitch are not counted into each other.
        """
        size = int(WINDOW_SEC * self.rate)
        numbers = np.arange(end - size, end)
        part = self.sound[end - size - self.first : end - self.first].copy()
        turns = np.exp(2j * np.pi * np.outer([tone.hz for tone in self.tones], numbers) / self.rate)
        commands = self._commands(numbers, end)
        for i, tone in enumerate(self.tones):
            if tone.path is not None:
                part -= np.real(self._arrival(i, end - size / 2) * commands[i] * turns[i])
        return _phasors(turns, part)

    def _arrival(self, i: int, number: float) -> complex:
        """What one unit of command adds at the phone at sample `number`."""
        tone = self.tones[i]
        return tone.path * np.exp(-2j * np.pi * tone.hz / self.rate * self._lag_of(number))

    # Learning

    def listen(self) -> None:
        """Find the tones, with everything silent, then learn how the speakers arrive."""
        self.phone.listen_for([])
        self._silence_commands()
        self._hear()
        while not self.tones:
            start = self.end
            self._wait_until(start + 1.5 * self.rate)
            found = find_tones(self.sound[-int(1.5 * self.rate) :], int(self.rate), max_tones=self.max_tones)
            self.tones = [Tone(tone["frequency_hz"]) for tone in found]
            if not found:
                self.tell("no steady tone at the phone yet, listening again")
        self.frequencies = [tone.hz for tone in self.tones]
        self.phone.listen_for(self.frequencies)
        self._learn()
        self.tell(f"a sound takes {1000 * self.round_trip:.0f} ms from the Mac to here and back")
        self.tell("cancelling " + ", ".join(f"{f:.1f} Hz" for f in self.frequencies)
                  + ". Enter switches it off and on, q and Enter stops.")

    def _learn(self) -> None:
        self._silence_commands()
        self.pilot_from, self.unsure, self.jump = None, False, None
        self.anti.pilots = [(f, PILOT) for f in PILOTS_HZ]
        self._wait_until(self.end + 1.8 * self.rate)  # the last command has died away, then a second of the room
        hz = [tone.hz for tone in self.tones]
        probes, owner = _probes(hz)
        room = self._fit(hz + probes, self.end, PROBE_SEC)
        for i, tone in enumerate(self.tones):
            tone.off_level, tone.quiet = abs(room[i]), np.zeros(0, dtype=complex)
            tone.worse_sec = tone.poor_sec = tone.louder = 0.0
            tone.guesses, tone.against = {}, np.zeros(2)
        while True:
            test = self._test_tones(probes)
            self.sync_from = self.end
            self.anti.play_once(np.concatenate([self._burst(), test]))
            self._wait_until(self.sync_from + (SEARCH_SEC + PROBE_SEC) * self.rate)
            if self._sync():
                break
            self.tell("the hiss was not heard at the phone, trying again")
        commands, start = self._probe_commands()
        heard_from = (start + PROBE_LEAD_SEC * self.anti.sample_rate) * self.rate / self.anti.sample_rate + self.lag
        end = int(heard_from + PROBE_SEC * self.rate)
        self._wait_until(end)
        added = self._fit(hz + probes, end, PROBE_SEC)[len(hz) :]
        lagged = np.exp(-2j * np.pi * np.array(probes) / self.rate * self._lag_of(end))
        for i, tone in enumerate(self.tones):
            mine = [k for k, of in enumerate(owner) if of == i]
            seen = [k for k in mine if abs(added[k]) > 4 * abs(room[len(hz) + k])]
            offsets = np.array([probes[k] - tone.hz for k in seen])
            tone.path, said = _path_at(offsets, np.array([added[k] / (commands[k] * lagged[k]) for k in seen]),
                                       np.array([abs(added[k]) for k in seen]))
            self.tell(f"{tone.hz:.0f} Hz: {len(seen)} of {len(mine)} test tones heard, {said}")
        self.done = self.end
        self.lag_learned, self.lag_at = self._lag_of(end), end
        self.lag = self.lag_learned
        self.pilot_from = (self._fit(list(PILOTS_HZ), end, PILOT_SEC), self.lag_learned)
        self.track_due = self.clock() + TRACK_EVERY_SEC

    def _test_tones(self, probes: list[float]) -> np.ndarray:
        """Silence, then all the test tones together, as loud as the limit allows. Notes each tone's shape."""
        rate = self.anti.sample_rate
        times = np.arange(int((PROBE_SEC + 2 * PROBE_LEAD_SEC) * rate)) / rate
        spread = [np.pi * k * k / len(probes) for k in range(len(probes))]  # so that the peaks do not add up
        waves = sum(np.sin(2 * np.pi * f * times + p) for f, p in zip(probes, spread, strict=True))
        size = LIMIT / np.abs(waves).max()
        fade = np.minimum(1.0, np.minimum(times, times[::-1]) / 0.05)
        self.probe_shapes = [(f, p, size) for f, p in zip(probes, spread, strict=True)]
        return np.concatenate([np.zeros(int(PROBE_LEAD_SEC * rate)), waves * fade * size])

    def _probe_commands(self) -> tuple[list[complex], float]:
        """Each test tone as a command counted from sample 0, like the anti-tones, and where they started."""
        rate = self.anti.sample_rate
        start = self.anti.burst_at + (BURST_SEC + PROBE_LEAD_SEC) * rate
        return [size * np.exp(1j * (p - 2 * np.pi * f * start / rate)) for f, p, size in self.probe_shapes], start

    def _fit(self, hz: list[float], end: int, seconds: float) -> np.ndarray:
        """The phasors of these pitches together, over the `seconds` of sound ending at sample `end`."""
        size = int(seconds * self.rate)
        numbers = np.arange(end - size, end)
        turns = np.exp(2j * np.pi * np.outer(hz, numbers) / self.rate)
        return _phasors(turns, self.sound[end - size - self.first : end - self.first])

    def _burst(self) -> np.ndarray:
        rate = self.anti.sample_rate
        noise = np.random.default_rng(7).standard_normal(int(BURST_SEC * rate))
        band = signal.butter(4, (200, 1500), "bandpass", fs=rate, output="sos")
        noise = signal.sosfilt(band, noise) * np.hanning(len(noise))
        return noise * min(BURST_RMS / np.sqrt(np.mean(noise**2)), LIMIT / np.abs(noise).max())

    def _sync(self) -> bool:
        """Find the hiss in what the phone heard: how much later than sent, and how that changes."""
        start, self.sync_from = self.sync_from, None
        if self.anti.burst_at is None:
            return False
        wanted = signal.resample_poly(self._burst(), int(self.rate), int(self.anti.sample_rate))
        heard = self.sound[start - self.first : start - self.first + int(SEARCH_SEC * self.rate)]
        band = signal.butter(4, (200, 1500), "bandpass", fs=self.rate, output="sos")
        heard, wanted = signal.sosfiltfilt(band, heard), signal.sosfiltfilt(band, wanted)
        match = np.abs(signal.hilbert(signal.correlate(heard, wanted, mode="valid")))
        best = int(np.argmax(match))
        if not 0 < best < len(match) - 1 or match[best] < 6 * np.median(match):
            return False
        a, b, c = match[best - 1 : best + 2]
        found = start + best + 0.5 * (a - c) / (a - 2 * b + c)
        lag = found - self.anti.burst_at * self.rate / self.anti.sample_rate
        self.lag, self.lag_at = lag, found
        self.round_trip = (found - start) / self.rate  # from asking for a sound to having heard it here
        return True

    # Cancelling

    def run(self, seconds: float, key: Callable[[], str | None]) -> None:
        began = self.clock()
        while self.clock() - began < seconds:
            line = key()
            if line == "q":
                break
            if line is not None:
                self._switch()
            self.step()
        self.silence()

    def step(self) -> None:
        """Take in the next sound and set the commands for it."""
        if not self._hear():
            self.tell("the phone's microphone started again, so everything is learned again")
            self._learn()
            return
        hop = int(HOP_SEC * self.rate)
        first_hop = max(self.done + hop, self.first + int(WINDOW_SEC * self.rate))
        for end in range(first_hop, self.end + 1, hop):
            self._take(end)
            self.done = end
        if self.clock() - self.heard_at > STALL_SEC:
            self._silence_commands()
            return
        self._steer()
        self._keep_time()
        self._tell()

    def _take(self, end: int) -> None:
        """One hop: what the room is doing, and whether the cancelling still helps."""
        room = self._room(end)
        for i, tone in enumerate(self.tones):
            if tone.path is None:
                continue
            heard = self._phasor(tone.hz, end)
            tone.quiet = np.append(tone.quiet, room[i])[-int(FIT_SEC / HOP_SEC) :]
            tone.hops += 1
            keep = 1 - HOP_SEC / TRUST_SEC
            if (guess := tone.guesses.pop(tone.hops, None)) is not None:
                tone.against = keep * tone.against + [(guess * np.conj(room[i])).real, abs(guess) ** 2]
            if self.on and abs(self._played(i, end)) > 0:
                self._judge(i, heard, room[i])
            tone.heard_level = abs(heard)

    def _judge(self, i: int, heard: complex, room: complex) -> None:
        """Count how long tone `i` has been making things worse."""
        tone, keep = self.tones[i], 1 - HOP_SEC / TRUST_SEC
        usual = max(tone.off_level, np.percentile(np.abs(tone.quiet), 90))
        flat_out = self.anti.tones[i][1] >= 0.9 * LIMIT and abs(heard) > tone.off_level
        tone.worse_sec = tone.worse_sec + HOP_SEC if abs(heard) > WORSE * usual or flat_out else 0.0
        tone.louder = keep * tone.louder + (1 - keep) * (abs(heard) - abs(room))
        tone.poor_sec = tone.poor_sec + HOP_SEC if tone.louder > 0.15 * usual else 0.0

    def _steer(self) -> None:
        now = self.anti.sample_index * self.rate / self.anti.sample_rate
        hop = int(HOP_SEC * self.rate)
        total = 0.0
        commands = []
        for i, tone in enumerate(self.tones):
            command = 0j
            if self.on and not self.unsure and tone.path is not None and len(tone.quiet):
                audible = now + self._lag_of(self.done) + hop / 2
                ahead = max(1, round((audible - (self.done - WINDOW_SEC * self.rate / 2)) / hop))
                guess = predict(tone.quiet, ahead, self.predictor)
                tone.guesses[tone.hops + ahead] = guess
                guesses, squared = tone.against
                trust = float(np.clip(guesses / squared, 0.0, 1.0)) if squared else 1.0
                command = -trust * guess / self._arrival(i, audible)
            commands.append(command)
            total += abs(command)
        scale = min(1.0, LIMIT / total) if total else 1.0
        for i, (tone, command) in enumerate(zip(self.tones, commands, strict=True)):
            command *= scale
            self.anti.set(i, tone.hz, abs(command), float(np.angle(command)))

    def _keep_time(self) -> None:
        """See how far the timing tones have moved, and move the delay with them."""
        if self.pilot_from is not None and self.clock() >= self.track_due:
            self.track_due = self.clock() + TRACK_EVERY_SEC
            self._track()
        self._learn_again_if_it_fails()

    def _track(self) -> None:
        if self.end - self.first < PILOT_SEC * self.rate:
            return
        then, lag_then = self.pilot_from
        now = self._fit(list(PILOTS_HZ), self.end, PILOT_SEC)
        middle = self.end - PILOT_SEC * self.rate / 2
        expected = np.exp(2j * np.pi * np.array(PILOTS_HZ) / self.rate * (self._lag_of(middle) - lag_then))
        turned = np.angle(now / then * expected)
        for reach, agree in ((SHIFT_SEC, AGREE), (FAR_SHIFT_SEC, FAR_AGREE)):
            shifts = np.arange(-reach, reach, 2e-5)
            fit = np.abs(then) @ np.cos(turned[:, None] + 2 * np.pi * np.outer(PILOTS_HZ, shifts))
            best = int(np.argmax(fit))
            if fit[best] >= agree * np.abs(then).sum():
                break
        else:
            self.unsure = True  # a wrong delay makes the noise louder: silence does not
            return
        shift, lag = float(shifts[best]), self._lag_of(middle)
        if abs(shift) > JUMP_SEC:  # believed once two looks in a row agree on it
            seen, self.jump = self.jump, shift
            if seen is None or abs(shift - seen) > JUMP_SEC / 2:
                self.unsure = True
                return
            self.lag, self.jump = lag + shift * self.rate, None
        else:
            self.jump = None
            self.lag = lag + 0.5 * shift * self.rate
            since = middle - self.lag_at
            if since > 0:
                self.drift = float(np.clip(self.drift + 0.01 * shift * self.rate / since, -60e-6, 60e-6))
        self.lag_at, self.unsure = middle, False

    def _learn_again_if_it_fails(self) -> None:
        for tone in self.tones:
            why = "got louder" if tone.worse_sec >= WORSE_SEC else "lost its quiet" if tone.poor_sec >= POOR_SEC else ""
            if not why or tone.path is None:
                continue
            tone.learned = [at for at in tone.learned if self.clock() - at < 60] + [self.clock()]
            if len(tone.learned) > RELEARNS_A_MINUTE:
                tone.path = None
                self.tell(f"{tone.hz:.0f} Hz {why} again and again, so it is left alone")
                continue
            self.tell(f"{tone.hz:.0f} Hz {why}, so it is learned again")
            self._learn()
            return

    def _switch(self) -> None:
        self.on = not self.on
        self.told = -math.inf
        for tone in self.tones:
            tone.worse_sec = tone.poor_sec = tone.louder = 0.0
            tone.guesses = {}
        if not self.on:
            self._silence_commands()
        self.tell("cancelling ON" if self.on else "cancelling OFF")

    def _silence_commands(self) -> None:
        for i, tone in enumerate(self.tones):
            self.anti.set(i, tone.hz, 0.0)

    def silence(self) -> None:
        self.anti.pilots = []
        self._silence_commands()

    def _tell(self) -> None:
        if self.clock() - self.told < TELL_EVERY_SEC:
            return
        self.told = self.clock()
        tones, said = [], []
        for i, tone in enumerate(self.tones):
            level = tone.heard_level
            decibels = 20 * math.log10(max(level, 1e-9))
            gained = None
            if tone.path is not None and self.on and len(tone.quiet):
                gained = 20 * math.log10(max(abs(tone.quiet[-1]), 1e-9) / max(level, 1e-9))
            amplitude = self.anti.tones[i][1]
            tones.append({"tone_dbfs": decibels, "reduction_db": gained, "amplitude": amplitude,
                          "reason": "left alone" if tone.path is None else ""})
            self.levels[f"phone, {tone.hz:.0f} Hz"] = decibels
            if tone.path is None:
                said.append(f"{tone.hz:.0f} Hz: left alone")
            elif gained is None:
                said.append(f"{tone.hz:.0f} Hz off: {decibels:.0f} dB")
            else:
                held = ", speakers at their limit" if amplitude >= 0.98 * LIMIT else ""
                said.append(f"{tone.hz:.0f} Hz: {gained:.0f} dB quieter{held}")
        self.history.append({"t": self.clock(), "on": self.on, "tones": tones, "round_trip_ms": 1000 * self.round_trip,
                             "moved_ms": 1000 * (self._lag_of(self.end) - self.lag_learned) / self.rate,
                             "drift_ppm": 1e6 * self.drift})
        self.tell("; ".join(said))
