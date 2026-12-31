"""Measure both ears with a pause of under two seconds at each, from the phone's raw sound. Start at `quick_ears`.

The speakers take short turns at the noise's own pitch while the phone records, and `solve/raw_hold.py` makes
of it what `ear_session.learn_ear` makes of a long hold. The result is for where the head is then: `w` sweeps
the phone for a wider area (`live_ears_sweep.py`).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.ear_session import FOLLOW_SETTLE_SEC, FOLLOW_WINDOW_SEC, MAX_MISFIT, _probe
from noise_cancelling.live_ears_hands import seen_at_ear, wait_for
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.ear_positions import MeasuredPosition
from noise_cancelling.solve.raw_hold import DELAYS, TURN_SEC, TURNS, demodulate_all, solve_hold

FOLLOW_SEC = FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC  # for the Mac to hear the noise by itself again

RECORD_SEC, LONG_SEC = 2.4, 4.0  # one round of turns and a little; longer where that is not clear
MAC_SEC = 0.25  # of each reading of the noise at the Mac, late in the silent turns
AT_EAR_SEC = 0.4  # the camera sees it there this long, then it records
STREAM_LATE_SEC = 1.5  # beyond the length asked for, before the stream is given up
TRIES = 3
TONE_DB = 6.0  # a tone that does not get this much quieter at each ear is left out: its anti-tone would be heard
# A reading of the turns counts when the next best one fits this much worse, and its first and last parts
# (PART_SEC each) say the same of the speakers against the noise, to this share.
CLEAR, AGREE, PART_SEC = 1.25, 0.25, 1.9
CLEARLY_DB, USABLE_DB = 6.0, 3.0  # quieter at the ear, anti-tone on against off, to be taken at once or at all


@dataclass(frozen=True)
class Take:
    """One recording of the phone, and what the Mac played and heard meanwhile."""

    audio: np.ndarray
    rate: int
    switches: np.ndarray  # when the Mac changed the command, seconds since the recording was asked for
    commands: np.ndarray  # one row a switch: tones by speakers
    mac: np.ndarray  # silent readings of the MacBook microphone: readings by tones
    late_sec: float = 0.0  # how much later than usual the speakers are heard


def recorder(rig, phone, args, seconds: float = RECORD_SEC) -> Callable[..., Take]:
    """Record on the phone while the speakers take turns. `tones` is how many tones are played."""

    def take(tones: int, long: bool = False) -> Take:
        got: list = []
        began = time.monotonic()
        phone.frequencies = list(rig.frequencies)
        late = getattr(rig, "late_sec", 0.0)
        length = (max(seconds, LONG_SEC) if long else seconds) + late
        recording = threading.Thread(target=lambda: got.append(record_sound(phone, length)), daemon=True)
        recording.start()
        switches, commands, mac, turn, due = [], [], [], 0, []
        while recording.is_alive() or not mac:
            command = _probe(args, TURNS[turn % len(TURNS)], tones)
            rig.play(command)
            switches.append(time.monotonic() - began)
            commands.append(command)
            turn += 1
            ends = began + turn * TURN_SEC
            if turn % len(TURNS) == 3:  # the third silent turn is ending, and is heard that much later
                due.append(ends + late)
            while due and due[0] <= ends:
                time.sleep(max(0.0, due.pop(0) - time.monotonic()))
                mac.append(rig.mac_tones(MAC_SEC)[0])
            time.sleep(max(0.0, ends - time.monotonic()))
        rig.play(_probe(args, (0, 0), tones))
        if isinstance(got[0], Exception):
            raise got[0]
        audio, rate = got[0]
        return Take(np.asarray(audio), rate, np.array(switches), np.array(commands), np.array(mac), late)

    return take


def record_sound(phone, seconds: float):
    """The sound at the phone from now on: as it comes, or else recorded there and uploaded afterwards."""
    try:
        return _listen(phone, seconds) or phone.record("hold", seconds)
    except (RuntimeError, OSError) as problem:
        return problem


def _listen(phone, seconds: float) -> tuple[np.ndarray, int] | None:
    """Take the sound from the phone's stream, which saves the upload.

    None if the phone does not stream, as before its page and server have been started anew, or if blocks
    were lost or stopped coming.
    """
    if not hasattr(phone, "stream"):
        return None
    deadline = time.monotonic() + seconds + STREAM_LATE_SEC
    try:
        clock, rate, start, kept = phone.stream("", 0)  # what is there now, to begin after it
        first, pieces, have = start + len(kept), [], 0
        while clock and len(kept) and have < seconds * rate and time.monotonic() < deadline:
            now, _, at, samples = phone.stream(clock, first + have)
            if now != clock or at != first + have:
                return None
            pieces.append(samples)
            have += len(samples)
    except OSError:
        return None
    return (np.concatenate(pieces), int(rate)) if pieces and have >= seconds * rate else None


def ear_from(take: Take, frequencies: list[float], level: float | None = None) -> tuple[list[EarResponse], str] | None:
    """The noise at the ear and each speaker's path to it, for each tone, as `ear_aim.measure_ear` has them.

    With it, why the recording is not to be trusted, or "". None if it cannot be solved.
    """
    delays, responses, doubt = DELAYS + take.late_sec, [], ""
    times, every = demodulate_all(take.audio, take.rate, frequencies)
    for i, heard in enumerate(every):
        hold = solve_hold(times, heard, take.switches, take.commands[:, i], delays, level if i == 0 else None)
        if hold is None:
            return None
        if i == 0:  # the loudest tone says for all when the turns were heard
            doubt = _doubt(take, i, times, heard, hold, level)
            delays = np.array([hold.delay_sec])
        noise = complex(np.mean(take.mac[:, i]))
        responses.append(EarResponse(hold.noise / noise, hold.paths, hold.misfit, np.abs(take.mac[:, i])))
    return responses, doubt


def _doubt(take: Take, tone: int, times: np.ndarray, heard: np.ndarray, whole, level: float | None) -> str:
    if whole.misfit > MAX_MISFIT:
        return f"{whole.misfit:.0%} unexplained"
    if whole.rival < CLEAR:
        return "it could be read two ways"
    said = whole.paths / whole.noise
    long = PART_SEC + take.late_sec  # the first turns are heard that much later, so a part must reach further
    for start in (0.0, max(0.0, float(times[-1]) - long)):
        part = (times >= start) & (times < start + long)
        hold = solve_hold(times[part], heard[part], take.switches, take.commands[:, tone],
                          np.array([whole.delay_sec]))
        if hold is None or np.linalg.norm(hold.paths / hold.noise - said) > AGREE * np.linalg.norm(said):
            return "its parts do not agree"
    return ""


def silent_level(session) -> np.ndarray:
    """The speakers silent: each tone's size at the phone.

    The loudest one's is what a reading of the turns must agree with, and all of them are the "off" of the check.
    """
    session.rig.play(np.zeros((len(session.references), 2), dtype=complex))
    session.rig.phone_clock = ""
    return np.abs(session.rig.phone_tones()[0])


def quieter_db(session, ears: list[EarResponse]) -> float:
    """How much quieter all the tones together get, as `quieter_by_tone`."""
    return quieter_by_tone(session, ears)[0]


def quieter_by_tone(session, ears: list[EarResponse], off: np.ndarray | None = None) -> tuple[float, np.ndarray]:
    """Play the anti-tones this measurement asks for, at the ear the phone is still at, against silence.

    All of them together, and each tone by itself. `off` is each tone's level there in silence, if it was just read.
    """
    rig, limit = session.rig, session.args.max_anti_amplitude
    silent = np.zeros((len(ears), 2), dtype=complex)
    rig.play(silent)
    if off is None:
        rig.sleep(FOLLOW_SEC)
        off = silent_level(session)
    noise = rig.mac_tones(MAC_SEC)[0]
    caution = session.follower.caution
    commands = np.array([aim([ear], abs(one), limit, caution) * one for ear, one in zip(ears, noise, strict=True)])
    commands[list(session.left_out)] = 0.0

    def played() -> np.ndarray:
        rig.phone_clock = ""
        rig.play(commands)
        on = np.abs(rig.phone_tones()[0])
        rig.play(silent)
        return on

    def gained(off: np.ndarray, on: np.ndarray) -> np.ndarray:
        return 20.0 * np.log10(np.maximum(off, 1e-12) / np.maximum(on, 1e-12))

    on = played()
    if any(db < TONE_DB for i, db in enumerate(gained(off, on)) if i not in session.left_out):
        # One reading hit by another noise is enough to fail a tone: read both again, and keep the better.
        off_again = silent_level(session)
        on_again = played()
        better = gained(off_again, on_again) > gained(off, on)
        off, on = np.where(better, off_again, off), np.where(better, on_again, on)
    each = gained(off, on)
    session.note("tone check", off=off.tolist(), on=on.tolist(), mac=np.abs(noise).tolist(),
                 commands=np.abs(commands).tolist(), quieter_db=each.tolist())
    together = 20.0 * np.log10(max(np.linalg.norm(off), 1e-12) / max(np.linalg.norm(on), 1e-12))
    return float(together), each


def quick_ears(session) -> list[MeasuredPosition]:
    sides = getattr(session, "sides", (0, 1))  # bed mode measures the upper ear alone
    found = [_one_ear(session, side, ("LEFT", "RIGHT")[side]) for side in sides]
    _leave_out(session, [each for _, each in found])
    seen = session.head.offset() if session.head else None
    pairs = [list(pair) for pair in zip(*(ears for ears, _ in found), strict=True)]
    pairs = [pair * (2 // len(sides)) for pair in pairs]  # one ear stands for both
    return [MeasuredPosition(np.zeros(3) if seen is None else seen, pairs)]


def _leave_out(session, gains: list[np.ndarray]) -> None:
    """Leave out every tone that did not get clearly quieter at both ears, and say which."""
    worst = np.min(gains, axis=0)
    session.left_out = {i for i, db in enumerate(worst) if db < TONE_DB}
    for i in sorted(session.left_out):
        each = " and ".join(f"{one[i]:.0f}" for one in gains)
        session.say(f"{session.rig.frequencies[i]:.0f} Hz is left out: its anti-tone did not make it clearly "
                    f"quieter at {'both ears' if len(gains) > 1 else 'your ear'} ({each} dB)")
    session.note("tones", frequencies_hz=list(session.rig.frequencies), quieter_db=[list(one) for one in gains],
                 left_out=sorted(session.left_out))
    if len(session.left_out) == len(worst):
        raise SystemExit("the ears could not be measured well enough to be quieter there. Is the noise on, the "
                         "phone at each ear and the room quiet?")


def leave_out(session, followers: list) -> None:
    """Nothing is played on the tones that were left out."""
    for i in session.left_out:
        followers[i].aim = np.zeros(2, dtype=complex)
        followers[i].mute()


def _keep(session, take: Take, name: str) -> None:
    """Save what the phone recorded, so that a poor measurement can be worked on again."""
    if session.takes:
        np.savez_compressed(session.takes / f"take-{name}-{time.time_ns()}.npz", audio=take.audio, rate=take.rate,
                            switches=take.switches, commands=take.commands, mac=take.mac,
                            frequencies=np.array(session.rig.frequencies))


def _try_at_ear(session, name: str, long: bool) -> tuple[list[EarResponse], np.ndarray, float | None, str]:
    """One recording, solved and tried: the ear's responses, what each tone gained, what the kept ones gained
    together, and why the recording is not to be trusted, or ""."""
    take = session.take_raw(len(session.references), long)
    _keep(session, take, name)
    off = silent_level(session)  # after the turns: this is the check's "off" too
    found = ear_from(take, session.rig.frequencies, float(off[0]))
    ears, doubt = found or ([], "it could not be solved")
    together, each = quieter_by_tone(session, ears, off) if ears else (None, np.zeros(0))
    kept = each >= TONE_DB
    if np.any(kept):  # the others are left out, so they do not count for or against
        on = off[kept] * 10.0 ** (-each[kept] / 20.0)
        together = float(20.0 * np.log10(np.linalg.norm(off[kept]) / max(np.linalg.norm(on), 1e-12)))
    session.note("raw hold", side=name, doubt=doubt, quieter_db=together,
                 misfit=max((ear.misfit for ear in ears), default=None), unexplained=[ear.misfit for ear in ears])
    return ears, each, together, doubt


def _one_ear(session, side: int, name: str) -> tuple[list[EarResponse], np.ndarray]:
    """Measure until each anti-tone it asks for really is quieter there, keeping the best."""
    if not getattr(session, "phone_lies", False):  # beside the head (`live_ears_beside.py`), it is there already
        wait_for(session, f"Hold the phone at your {name} ear until you hear got it.",
                 f"Phone at your {name.lower()} ear.", seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    best, best_each, best_score = [], np.zeros(0), (0, -np.inf)  # tones that are quieter, and by how much together
    for attempt in range(TRIES):
        ears, each, db, doubt = _try_at_ear(session, name.lower(), attempt > 0)
        if db is not None and (score := (int(np.sum(each >= TONE_DB)), db)) > best_score:
            best, best_each, best_score = ears, each, score
        clear = best_score[0] == len(best_each) > 0
        # Doubted, or with a tone not clear yet, it is heard longer once, and the best is kept.
        if best_score[1] >= CLEARLY_DB and not doubt and (attempt or clear):
            break
        if attempt < TRIES - 1:
            session.say(f"your {name.lower()} ear again ({doubt or _short_of(db)}). Hold still.")
            session.voice("Once more. Hold still.")
    if best_score[1] < USABLE_DB:
        raise SystemExit(f"the {name.lower()} ear could not be measured well enough to be quieter there. Is the noise "
                         "on, the phone still at the ear and the room quiet?")
    session.say(f"{name.lower()} ear measured: {best_score[1]:.0f} dB quieter there with the phone held")
    _warn_of_misfit(session, name.lower(), best)
    session.voice("Got it.")
    return best, best_each


def _short_of(db: float) -> str:
    return "one tone is not clearly quieter yet" if db >= CLEARLY_DB else f"only {db:.0f} dB quieter there"


def _warn_of_misfit(session, name: str, ears: list[EarResponse]) -> None:
    for frequency, ear in zip(session.rig.frequencies, ears, strict=True):
        if ear.misfit > MAX_MISFIT:
            session.say(f"warning: the {name} ear's reading at {frequency:.0f} Hz fits poorly ({ear.misfit:.0%} "
                        "unexplained), so it may not hold. Type c to check what you get.")
