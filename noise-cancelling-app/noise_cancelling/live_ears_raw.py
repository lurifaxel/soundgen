"""Measure both ears with a pause of under two seconds at each, from the phone's raw sound. Start at `quick_ears`.

The speakers take short turns at the noise's own pitch while the phone records, and `solve/raw_hold.py` makes
of it what `ear_session.learn_ear` makes of a long hold. The result is for where the head is then: `w` sweeps
the phone for a wider area (`live_ears_sweep.py`).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from noise_cancelling.ear_session import FOLLOW_SETTLE_SEC, FOLLOW_WINDOW_SEC, MAX_MISFIT, _probe
from noise_cancelling.live_ears_hands import seen_at_ear, wait_for
from noise_cancelling.solve.ear_aim import EarResponse, aim
from noise_cancelling.solve.ear_positions import MeasuredPosition
from noise_cancelling.solve.raw_hold import DELAYS, TURN_SEC, TURNS, demodulate, solve_hold

FOLLOW_SEC = FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC  # for the Mac to hear the noise by itself again

RECORD_SEC, LONG_SEC = 2.4, 4.0  # one round of turns and a little; longer where that is not clear
MAC_SEC = 0.25  # of each reading of the noise at the Mac, late in the silent turns
AT_EAR_SEC = 0.4  # the camera sees it there this long, then it records
STREAM_LATE_SEC = 1.5  # beyond the length asked for, before the stream is given up
TRIES = 3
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


def recorder(rig, phone, args, seconds: float = RECORD_SEC, folder: Path | None = None) -> Callable[..., Take]:
    """Record on the phone while the speakers take turns. `tones` is how many tones are played.

    With `folder`, each take is kept in it, so that a poor fit can be replayed: see `load_take`.
    """

    def take(tones: int, long: bool = False) -> Take:
        got: list = []
        began = time.monotonic()
        phone.frequencies = list(rig.frequencies)
        length = max(seconds, LONG_SEC) if long else seconds
        recording = threading.Thread(target=lambda: got.append(_record(phone, length)), daemon=True)
        recording.start()
        switches, commands, mac, turn = [], [], [], 0
        while recording.is_alive() or not mac:
            command = _probe(args, TURNS[turn % len(TURNS)], tones)
            rig.play(command)
            switches.append(time.monotonic() - began)
            commands.append(command)
            turn += 1
            time.sleep(max(0.0, began + turn * TURN_SEC - time.monotonic()))
            if turn % len(TURNS) == 3:  # the third silent turn is ending
                mac.append(rig.mac_tones(MAC_SEC)[0])
        rig.play(_probe(args, (0, 0), tones))
        if isinstance(got[0], Exception):
            raise got[0]
        audio, rate = got[0]
        taken = Take(np.asarray(audio), rate, np.array(switches), np.array(commands), np.array(mac))
        if folder:
            _keep(folder, taken, rig.frequencies)
        return taken

    return take


def _keep(folder: Path, take: Take, frequencies: list[float]) -> None:
    """Uncompressed, which takes milliseconds. A full disk must not end the measurement."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        np.savez(folder / f"take-{time.time_ns() // 1_000_000}.npz", frequencies=np.array(frequencies), **asdict(take))
    except OSError as problem:
        print("could not keep the phone's sound:", problem, flush=True)


def load_take(path: Path) -> tuple[Take, list[float]]:
    """A kept take and the tones it was for, to give to `ear_from`."""
    with np.load(path) as kept:
        values = {name: kept[name] for name in kept.files}
    frequencies = values.pop("frequencies").tolist()
    return Take(**{**values, "rate": int(values["rate"])}), frequencies


def _record(phone, seconds: float):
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
    delays, responses, doubt = DELAYS, [], ""
    for i, frequency in enumerate(frequencies):
        times, heard = demodulate(take.audio, take.rate, frequency)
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
    for start in (0.0, max(0.0, float(times[-1]) - PART_SEC)):
        part = (times >= start) & (times < start + PART_SEC)
        hold = solve_hold(times[part], heard[part], take.switches, take.commands[:, tone],
                          np.array([whole.delay_sec]))
        if hold is None or np.linalg.norm(hold.paths / hold.noise - said) > AGREE * np.linalg.norm(said):
            return "its parts do not agree"
    return ""


def silent_level(session) -> tuple[float, float]:
    """The speakers silent: the noise's size at the phone, at the loudest tone and at all of them together.

    The first is what a reading of the turns must agree with, the second the "off" of the check.
    """
    session.rig.play(np.zeros((len(session.references), 2), dtype=complex))
    session.rig.phone_clock = ""
    heard = session.rig.phone_tones()[0]
    return float(abs(heard[0])), float(np.linalg.norm(heard))


def quieter_db(session, ears: list[EarResponse], off: float | None = None) -> float:
    """Play the anti-tones this measurement asks for, at the ear the phone is still at, against silence.

    `off` is the level there in silence, if it was just read.
    """
    rig, limit = session.rig, session.args.max_anti_amplitude
    silent = np.zeros((len(ears), 2), dtype=complex)
    rig.play(silent)
    if off is None:
        rig.sleep(FOLLOW_SEC)
        off = silent_level(session)[1]
    noise = rig.mac_tones(MAC_SEC)[0]
    rig.phone_clock = ""
    caution = session.follower.caution
    rig.play(np.array([aim([ear], abs(one), limit, caution) * one for ear, one in zip(ears, noise, strict=True)]))
    on = np.linalg.norm(rig.phone_tones()[0])
    rig.play(silent)
    return float(20.0 * np.log10(max(off, 1e-12) / max(on, 1e-12)))


def quick_ears(session) -> list[MeasuredPosition]:
    ears = [_one_ear(session, side, name) for side, name in enumerate(("LEFT", "RIGHT"))]
    seen = session.head.offset() if session.head else None
    pairs = [list(pair) for pair in zip(*ears, strict=True)]
    return [MeasuredPosition(np.zeros(3) if seen is None else seen, pairs)]


def _one_ear(session, side: int, name: str) -> list[EarResponse]:
    """Measure until the anti-tone it asks for really is quieter there, keeping the best."""
    wait_for(session, f"Hold the phone at your {name} ear until you hear got it.", f"Phone at your {name.lower()} ear.",
             seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    best, best_db = [], -np.inf
    for attempt in range(TRIES):
        take = session.take_raw(len(session.references), attempt > 0)
        level, off = silent_level(session)  # after the turns: this is the check's "off" too
        found = ear_from(take, session.rig.frequencies, level)
        ears, doubt = found or ([], "it could not be solved")
        db = quieter_db(session, ears, off) if ears else None
        session.note("raw hold", side=name.lower(), doubt=doubt, quieter_db=db, level=level,
                     misfit=max((ear.misfit for ear in ears), default=None))
        if db is not None and db > best_db:
            best, best_db = ears, db
        if best_db >= CLEARLY_DB and not doubt:  # doubted, it is heard longer even so, and the best is kept
            break
        why = doubt or f"only {db:.0f} dB quieter there"
        if attempt < TRIES - 1:
            session.say(f"your {name.lower()} ear again ({why}). Hold still.")
            session.voice("Once more. Hold still.")
    if best_db < USABLE_DB:
        raise SystemExit(f"the {name.lower()} ear could not be measured well enough to be quieter there. Is the noise "
                         "on, the phone still at the ear and the room quiet?")
    session.say(f"{name.lower()} ear measured: {best_db:.0f} dB quieter there with the phone held")
    session.voice("Got it.")
    return best
