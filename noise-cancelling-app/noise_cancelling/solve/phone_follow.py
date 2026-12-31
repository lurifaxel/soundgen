"""Follow the noise from a phone lying beside it, for the tones the MacBook cannot hear. `PhoneFollower`.

The MacBook hears its own anti-tones far louder than some tones of the noise, so it cannot tell what those are
doing. A phone by the noise hears the noise well and those tones' speakers hardly. The ears are measured first, as
always; then the phone is put by the noise, and behind `live_cancel.py --ears --phone-by-noise`, once:

1. In silence both microphones listen, which gives each tone's way from the phone's reading to the MacBook's.
2. The anti-tones play and stop a few times, which shows how much of each the phone hears, to be taken away from
   then on, and how the MacBook hears those it follows itself.
3. The noise is followed as `continuous_follow` does: a tone the MacBook hears well from the MacBook's microphone,
   one it drowns from the phone's readings, which reach it over Wi-Fi.

Following goes on from there. Space only silences the anti-tones and brings them back: nothing is set up again.
Every change to what plays, that one too, is spread over a few tenths of a second.

The phone counts samples on its own clock, which drifts a little against the Mac's and would turn its tones away
within minutes. It is taken to run as axel's did; and each time the anti-tones are off for a few seconds, both
microphones hear the bare noise, so they are linked anew and the clock's rate is measured.

Simulated in `2026-12-27_15-35` and `2026-12-27_16-19` in the experiments. If the phone stops reporting, the tones
that need it fall silent, and it says so.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable

import numpy as np

from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.continuous_follow import (
    CORRECTIONS_APART,
    GAIN,
    MOST,
    PATHS_TRUST,
    PITCH_RANGE,
    SETTLE_SEC,
    SLIPPED,
    STEP_SEC,
    WINDOW_SEC,
    ContinuousFollower,
    _Loop,
    delay_of,
)
from noise_cancelling.solve.ear_follow import FOLLOWING, SILENT

LINK_SEC = 3.0  # of silence on both microphones
TRIES = 3  # of the anti-tones on and off, to hear how much of them the phone picks up
LATE_SEC = 1.0  # more than a phone's reading is behind, over what a change takes to settle
STALE_SEC = 1.5  # without a new reading from the phone, before the tones that need it fall silent
MAC_MOST = 2.0  # times the noise: a tone whose anti-tone the MacBook hears no louder than this is followed there
LEAK_MOST = 6.0  # times the noise: a phone hearing more of an anti-tone than this is too near the speakers
PHONE_PITCH_GAIN = 0.02  # lower than `continuous_follow`: a late reading makes a jumpy pitch
RAMP = 0.2  # of a tone's full anti-tone, the most it changes by in one step
CLOCK_RATE = -15e-6  # seconds a second the phone gains: axel's phone against the Mac, in the run of 27 Dec
CLOCK_MOST = 60e-6
RELINK_SEC = 1.5  # of both microphones in silence, after `SWITCHED_SEC` of it, to link them anew
RATE_SPAN_SEC = 20.0  # between two links before their difference says anything about the clock
SWITCHED_SEC = 1.5  # after the anti-tones stop, readings that still hold some of them
PROMPT = ("Now put your phone by the noise, away from the MacBook, and leave it there, awake. "
          "Press Enter when it lies still. Then about 20 s of setting up, and it says when it is quiet.")
SETTING_UP = ("Setting up, about 20 s: tones come and go, and it is NOT quiet yet. Keep the phone where it is "
              "and wait for QUIET NOW.")
QUIET = ("QUIET NOW. Space switches the anti-tones off and on, q stops. Leaving them off for 5 s now and then lets "
         "it tune itself again.")
OFF = "anti-tones OFF (space brings them back)"
ON = "anti-tones ON"
GONE = "The phone stopped answering, so its tones are silent. Wake it and open its page; do not move it."
BACK = "The phone is back."
ASLEEP = ("The phone is NOT answering. Wake it, open its page and tap Start, and set it not to lock. "
          "Waiting for it...")
AWAKE = "The phone answers."
ANSWER_SEC = 3.0  # without a fresh reading before it is said not to answer
GIVE_UP_SEC = 90.0


def wait_until_answering(phone, say: Callable[[str], object], sleep: Callable[[float], None] = time.sleep,
                         clock: Callable[[], float] = time.monotonic) -> None:
    """Before anything is measured: say at once and plainly if the phone is not there."""
    phone.listen_for([100.0])
    began, first, told = clock(), None, False
    while True:
        bank = phone.tone_bank() or {}
        window = bank.get("window_start_sample")
        if window is not None and first is not None and window != first:  # a fresh one, not left from before
            break
        first = window if first is None else first
        if not told and clock() - began > ANSWER_SEC:
            told = True
            say(ASLEEP)
        if clock() - began > GIVE_UP_SEC:
            raise SystemExit("the phone never answered, so nothing was started")
        sleep(0.2)
    if told:
        say(AWAKE)


class PhoneFollower(ContinuousFollower):
    prompt = PROMPT  # `LiveEars` says this and waits before the first following
    switched_off = False  # by space, while following goes on
    say: Callable[[str], object] = print

    @classmethod
    def announce(cls, say: Callable[[str], object]) -> None:
        cls.say = staticmethod(say)

    @classmethod
    def takes_key(cls, line: str, say: Callable[[str], object]) -> bool:
        """Space, or Enter alone: the anti-tones off and on, with everything else as it was."""
        if line not in ("", TOGGLE):
            return False
        cls.switched_off = not cls.switched_off
        say(OFF if cls.switched_off else ON)
        return True

    @classmethod
    def loop(cls, rig, followers: list, seconds: float, reaim: Callable[[list], object]) -> bool:
        """Follow for `seconds` from the phone, the speakers being silent at the start."""
        cls.switched_off = False
        cls.say(SETTING_UP)
        loop = _PhoneLoop(rig, followers, cls)
        cls.say(QUIET)
        for step in range(int(seconds / STEP_SEC)):
            if any(f.lost for f in followers):
                break
            loop.step()
            if step % CORRECTIONS_APART == CORRECTIONS_APART - 1:
                reaim(followers)
        return True


class _PhoneLoop(_Loop):
    """`_Loop`, with the drowned tones read at the phone and its readings put on the Mac's clock."""

    def __init__(self, rig, followers: list, kind: type[PhoneFollower]) -> None:  # not `_Loop`'s: a longer start
        self.rig, self.followers, self.delay, self.kind = rig, followers, delay_of(rig, kind.delay_sec), kind
        self.sent: deque = deque(maxlen=60)  # longer than the Mac's: a phone's reading is older
        self.before: np.ndarray | None = None
        self.last: tuple[np.ndarray, np.ndarray] | None = None  # commands and drifts as last played
        self.stale, self.read_at, self.told_gone = 0, None, False
        self.quiet_steps, self.residuals = 0, []  # while switched off: for how long, and mac against phone
        rig.sleep(1.0)  # for what played before to die away
        rig.phone_tones()  # tells the phone which tones to report
        loudness = np.array([abs(f.aim @ f.paths.now) for f in followers])
        self.on_phone = loudness > MAC_MOST
        self.link, mid = self.listen()
        self.rate, self.turned = CLOCK_RATE, 0.0  # of the phone's clock, and the seconds it has gained since the link
        self.ticked, self.linked = mid, mid
        self.leak = np.zeros(len(followers), dtype=complex)
        self.send(self.measure_leak(mid))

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
            raise RuntimeError("the phone is not answering: wake it, open its page and tap Start")
        self.clock_offset = float(np.median(behind))  # from the phone's time to the Mac's, its delay included
        ratios = np.array([mac / self.on_mac_clock(*reading) for mac, reading in zip(macs, phones, strict=True)])
        for follower, level in zip(self.followers, loudest, strict=True):
            follower.level = max(follower.level, float(level))
        self.held = macs[-1]
        return np.median(ratios.real, axis=0) + 1j * np.median(ratios.imag, axis=0), mid

    def on_mac_clock(self, phasors: np.ndarray, time_sec: float) -> np.ndarray:
        """The phone's reading turned back by each tone's drift, with its time as the Mac counts it."""
        return np.where(phasors == 0, 1e-12, phasors) * np.exp(-1j * self.drifts() * (time_sec + self.clock_offset))

    def play(self, commands: np.ndarray) -> None:
        self.rig.play(commands, self.drifts())
        self.last = (commands, self.drifts())

    def both_after(self, commands: np.ndarray) -> tuple[np.ndarray, np.ndarray, float] | None:
        """What the MacBook and the phone hear once `commands` have played long enough for both."""
        self.play(commands)
        self.rig.sleep(SETTLE_SEC + 2.0 * WINDOW_SEC + self.delay + LATE_SEC)
        latest = self.phone()
        heard, mid = self.rig.mac_tones(WINDOW_SEC)
        if latest is None:
            return None
        return heard * np.exp(-1j * self.drifts() * mid), self.on_mac_clock(*latest) * self.link, mid

    def measure_leak(self, mid: float) -> float:
        """How much of each anti-tone the phone hears, and how the MacBook hears those it follows."""
        for follower, level in zip(self.followers, self.held, strict=True):
            follower._play(follower.aim * level)
        commands = np.array([f.commands(0.0) for f in self.followers])
        silent = np.zeros_like(commands)
        expected = np.array([c @ f.paths.now for c, f in zip(commands, self.followers, strict=True)])
        expected = np.where(expected == 0, 1, expected)
        before = self.both_after(silent)
        leaks, paths, sizes = [], [], []
        for _ in range(TRIES):
            during, after = self.both_after(commands), self.both_after(silent)
            if None in (before, during, after):
                before = after
                continue
            between = [first * np.sqrt(last / np.where(first == 0, 1, first))
                       for first, last in zip(before[:2], after[:2], strict=True)]
            paths.append((during[0] - between[0]) / expected)
            leaks.append((during[1] - between[1]) / expected)
            sizes.append(np.abs(between[1]))
            before = after
        if before is None:
            return mid
        self.held = before[0]
        if leaks:
            leak = _middle(np.array(leaks))
            apart = np.median(np.abs(np.array(leaks) - leak), axis=0)
            believed = (np.abs(leak) > apart) & (np.abs(leak * expected) <= LEAK_MOST * np.median(sizes, axis=0))
            self.leak = np.where(believed, leak, 0.0)
            for follower, ratio, phone in zip(self.followers, _middle(np.array(paths)), self.on_phone, strict=True):
                if not phone and abs(ratio - 1.0) <= PATHS_TRUST:
                    follower.paths.now = follower.paths.now * ratio
        return before[2]

    def step(self) -> None:
        self.rig.sleep(STEP_SEC)
        heard, mid = self.rig.mac_tones(WINDOW_SEC)
        if getattr(self.rig, "slips", 0) or not np.all(np.isfinite(heard)):
            for follower in self.followers:
                follower.stop(SLIPPED)
            self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))
            return
        self.quiet_steps = self.quiet_steps + 1 if self.kind.switched_off else 0
        if not self.quiet_steps:
            self.residuals = []
        latest = self.phone()
        self.stale = 0 if latest is not None else self.stale + 1
        gone = self.stale * STEP_SEC >= STALE_SEC
        if gone != self.told_gone and (gone or latest is not None):
            self.told_gone = gone
            self.kind.say(GONE if gone else BACK)
        self.take((heard - self.ours(mid)) * np.exp(-1j * self.drifts() * mid), latest, mid)
        self.send(mid)

    def take(self, mac: np.ndarray, latest: tuple[np.ndarray, float] | None, mid: float) -> None:
        """Move each tone towards what its microphone now says the noise is."""
        drift, frequencies = self.drifts(), np.array(self.rig.frequencies)
        noise, when = mac, np.full(len(self.followers), mid)
        fresh = ~self.on_phone
        self.turned += self.rate * (mid - self.ticked)
        self.ticked = mid
        if latest is not None:
            time_sec = latest[1] + self.clock_offset
            turn = np.exp(2j * np.pi * frequencies * self.turned)  # what the phone's clock has put on all it hears
            read = self.on_mac_clock(*latest) * self.link / turn
            if self.quiet_steps * STEP_SEC > SWITCHED_SEC:
                read = self.relink(mac, read, mid)
            read = read - self.leak * self.ours(time_sec) * np.exp(-1j * drift * time_sec)
            noise = np.where(self.on_phone, read, mac)
            when = np.where(self.on_phone, time_sec, mid)
            fresh = np.ones(len(self.followers), dtype=bool)
        if self.before is not None:  # noise that keeps turning means the pitch is off
            base = np.array([f.reference.drift for f in self.followers])
            change = np.where(fresh, PHONE_PITCH_GAIN * np.angle(noise * np.conj(self.before)) / STEP_SEC, 0.0)
            trimmed = np.clip(drift + change, base - PITCH_RANGE, base + PITCH_RANGE)
            # what plays is `held` turned by the drift up to now, so that is where it must not jump
            self.held = self.held * np.exp(-1j * (trimmed - drift) * mid)
            noise = noise * np.exp(-1j * (trimmed - drift) * when)
            drift = trimmed
        self.before = noise if self.before is None else np.where(fresh, noise, self.before)
        self.held = np.where(fresh, self.held + GAIN * (noise - self.held), self.held)
        for i, follower in enumerate(self.followers):
            self.held[i] *= min(1.0, MOST * follower.level / max(abs(self.held[i]), 1e-12))
            follower.drift, follower.why = float(drift[i]), "phone"  # `why` is for the log: which way it was followed
            if fresh[i]:
                gone = abs(noise[i]) <= follower.gone_share * follower.level
                follower.state = SILENT if gone else FOLLOWING
                follower.heard_level = float(abs(noise[i]))
                follower.previous = (float(when[i]), complex(self.held[i]))

    def relink(self, mac: np.ndarray, read: np.ndarray, mid: float) -> np.ndarray:
        """With the anti-tones off, both hear the bare noise: once a silence, link them anew and time the clock."""
        if self.residuals is None:  # done for this silence
            return read
        self.residuals.append(mac / np.where(read == 0, 1e-12, read))
        if len(self.residuals) * STEP_SEC < RELINK_SEC:
            return read
        off, self.residuals = _middle(np.array(self.residuals)), None
        span = mid - self.linked
        if span >= RATE_SPAN_SEC:  # what the old link is off by has built up since, at the clock's error
            frequencies = np.array(self.rig.frequencies)
            gained = -float(np.median(np.angle(off) / (2.0 * np.pi * frequencies)))
            self.rate = float(np.clip(self.rate + gained / span, -CLOCK_MOST, CLOCK_MOST))
        # the new link holds whatever the clock had gained by now, so the count starts over
        read = read * off
        self.link = self.link * off * np.exp(-2j * np.pi * np.array(self.rig.frequencies) * self.turned)
        self.turned, self.linked = 0.0, mid
        return read

    def send(self, mid: float) -> None:
        """Play what is held, moving there from what plays now a step at a time."""
        sounding = np.array([f.state == FOLLOWING for f in self.followers])
        sounding &= ~(self.on_phone & self.told_gone)
        for follower, held in zip(self.followers, np.where(sounding, self.held, 0.0), strict=True):
            follower._play(follower.aim * held)  # within the speakers' limit, and a muted tone silent
        wanted = np.array([f.commands(0.0) for f in self.followers])
        if self.kind.switched_off:
            wanted = np.zeros_like(wanted)
        drifts = self.drifts()
        if self.last is None:
            before = np.zeros_like(wanted)
        else:  # the same sound as is playing, as counted at the new drifts
            before = self.last[0] * np.exp(1j * (self.last[1] - drifts) * mid)[:, None]
        most = RAMP * np.array([np.abs(f.aim).max() * f.level for f in self.followers])[:, None]
        change = wanted - before
        commands = before + change * np.minimum(1.0, most / np.maximum(np.abs(change), 1e-12))
        commands = np.where((wanted == 0) & (np.abs(commands) <= 1e-9), 0.0, commands)
        self.play(commands)
        self.sent.append((mid + WINDOW_SEC / 2.0 + self.delay, commands, drifts))


def _middle(ratios: np.ndarray) -> np.ndarray:
    return np.median(ratios.real, axis=0) + 1j * np.median(ratios.imag, axis=0)
