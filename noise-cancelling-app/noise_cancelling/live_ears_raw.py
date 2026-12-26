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

from noise_cancelling.ear_session import MAX_MISFIT, _probe
from noise_cancelling.live_ears_hands import seen_at_ear, wait_for
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import MeasuredPosition
from noise_cancelling.solve.raw_hold import DELAYS, TURN_SEC, TURNS, demodulate, solve_hold

RECORD_SEC = 1.9  # one round of turns, and the first switch's settling
MAC_SEC = 0.25  # of each reading of the noise at the Mac, at the end of the second silent turn
AT_EAR_SEC = 0.7  # the camera sees it there this long, then it records
TRIES, USABLE_MISFIT = 3, 0.6


@dataclass(frozen=True)
class Take:
    """One recording of the phone, and what the Mac played and heard meanwhile."""

    audio: np.ndarray
    rate: int
    switches: np.ndarray  # when the Mac changed the command, seconds since the recording was asked for
    commands: np.ndarray  # one row a switch: tones by speakers
    mac: np.ndarray  # silent readings of the MacBook microphone: readings by tones


def recorder(rig, phone, args, seconds: float = RECORD_SEC) -> Callable[[int], Take]:
    """Record on the phone while the speakers take turns. `tones` is how many tones are played."""

    def take(tones: int) -> Take:
        got: list = []
        began = time.monotonic()
        phone.frequencies = list(rig.frequencies)
        recording = threading.Thread(target=lambda: got.append(_record(phone, seconds)), daemon=True)
        recording.start()
        switches, commands, mac, turn = [], [], [], 0
        while recording.is_alive() or not mac:
            command = _probe(args, TURNS[turn % len(TURNS)], tones)
            rig.play(command)
            switches.append(time.monotonic() - began)
            commands.append(command)
            turn += 1
            time.sleep(max(0.0, began + turn * TURN_SEC - time.monotonic()))
            if turn % len(TURNS) == 2:
                mac.append(rig.mac_tones(MAC_SEC)[0])
        rig.play(_probe(args, (0, 0), tones))
        if isinstance(got[0], Exception):
            raise got[0]
        audio, rate = got[0]
        return Take(np.asarray(audio), rate, np.array(switches), np.array(commands), np.array(mac))

    return take


def _record(phone, seconds: float):
    try:
        return phone.record("hold", seconds)
    except (RuntimeError, OSError) as problem:
        return problem


def ear_from(take: Take, frequencies: list[float]) -> list[EarResponse] | None:
    """The noise at the ear and each speaker's path to it, for each tone, as `ear_aim.measure_ear` has them."""
    delays, responses = DELAYS, []
    for i, frequency in enumerate(frequencies):
        times, heard = demodulate(take.audio, take.rate, frequency)
        hold = solve_hold(times, heard, take.switches, take.commands[:, i], delays)
        if hold is None:
            return None
        delays = np.array([hold.delay_sec])  # the loudest tone's, for all
        noise = complex(np.mean(take.mac[:, i]))
        responses.append(EarResponse(hold.noise / noise, hold.paths, hold.misfit, np.abs(take.mac[:, i])))
    return responses


def quick_ears(session) -> list[MeasuredPosition]:
    ears = [_one_ear(session, side, name) for side, name in enumerate(("LEFT", "RIGHT"))]
    seen = session.head.offset() if session.head else None
    pairs = [list(pair) for pair in zip(*ears, strict=True)]
    return [MeasuredPosition(np.zeros(3) if seen is None else seen, pairs)]


def _one_ear(session, side: int, name: str) -> list[EarResponse]:
    wait_for(session, f"Hold the phone at your {name} ear for two seconds.", f"Phone at your {name.lower()} ear.",
             seen_at_ear(session.head, side), AT_EAR_SEC, "asked: ")
    best: list[EarResponse] = []
    for _ in range(TRIES):
        found = ear_from(session.take_raw(len(session.references)), session.rig.frequencies)
        worst = max(ear.misfit for ear in found) if found else float("inf")
        session.note("raw hold", side=name.lower(), misfit=worst)
        if found and (not best or worst < max(ear.misfit for ear in best)):
            best = found
        if worst <= MAX_MISFIT:
            break
        session.say(f"that reading of your {name.lower()} ear was unsteady, so once more. Hold still.")
        session.voice("Once more. Hold still.")
    if not best or max(ear.misfit for ear in best) > USABLE_MISFIT:
        raise SystemExit(f"the {name.lower()} ear could not be measured: is the noise on and the phone at the ear?")
    session.voice("Got it.")
    return best
