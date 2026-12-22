"""Keep cancelling while listening, in the background, for tones that appear."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from noise_cancelling.listen.tones import find_tones
from noise_cancelling.track.anti_tones import AntiTones
from noise_cancelling.track.follow import control_tones


def watch(
    phone,
    anti_tones: AntiTones,
    args,
    started: float,
    expected: list[float],
    *,
    stop: Callable[[], bool] = lambda: False,
    on_step: Callable[[list[dict]], None] = lambda tones: None,
) -> dict:
    """Run until `--watch-sec` after `started`, or until `stop()`.

    `expected` are test tones switched on at `started`, so their lock time can be reported.
    """

    def listen() -> list[dict]:
        return find_tones(*phone.record("watch", args.listen_sec), max_tones=args.max_tones,
                          min_prominence_db=args.min_prominence_db)

    result: dict = {"steps": [], "added": [], "locked_after_sec": {}}
    with ThreadPoolExecutor(max_workers=1) as pool:
        job = None
        while time.monotonic() - started < args.watch_sec and not stop():
            job = job or pool.submit(listen)
            offset = time.monotonic() - started
            steps = control_tones(anti_tones.controllers, phone.tone_bank, anti_tones.apply,
                                  margin_sec=args.margin_sec, duration_sec=args.watch_sec - offset,
                                  stop=_either(job.done, stop), on_step=on_step)
            if not anti_tones.controllers:
                time.sleep(0.5)
            for entry in steps:
                entry["t"] += offset
                _note_locks(entry, anti_tones.frequencies, expected, result["locked_after_sec"])
            result["steps"] += steps
            if job.done():
                found, job = job.result(), None
                added = _take_on(found, anti_tones, args.max_tones, time.monotonic() - started)
                result["added"] += added
                if added:
                    phone.listen_for(anti_tones.frequencies)
    return result


def _either(first: Callable[[], bool], second: Callable[[], bool]) -> Callable[[], bool]:
    return lambda: first() or second()


def new_tones(found: list[dict], frequencies: list[float], limit: int, min_spacing_hz: float = 8.0) -> list[float]:
    """Frequencies in `found` that no controller covers yet, as many as there is room for."""
    fresh = [t["frequency_hz"] for t in found
             if all(abs(t["frequency_hz"] - f) >= min_spacing_hz for f in frequencies)]
    return fresh[: max(0, limit - len(frequencies))]


def _take_on(found: list[dict], anti_tones: AntiTones, max_tones: int, elapsed_sec: float) -> list[float]:
    """Give each new tone a controller, reusing the slot of a stopped one when full."""
    # A tone that has a controller is never new, even if it had stopped: if it
    # returns, that controller still knows the speaker path and picks it up.
    gone = anti_tones.gone()
    fresh = new_tones(found, anti_tones.frequencies, max_tones + len(gone))
    for frequency in fresh:
        print(f"new tone at {frequency:.2f} Hz, {elapsed_sec:.1f} s in", flush=True)
        if gone and len(anti_tones.frequencies) >= max_tones:
            anti_tones.replace(gone.pop(0), frequency)
        else:
            anti_tones.add(frequency)
    return fresh


def _note_locks(entry: dict, frequencies: list[float], expected: list[float], locked: dict) -> None:
    """Record when each expected test tone first read 15 dB down."""
    for frequency, tone in zip(frequencies, entry.get("tones") or [], strict=False):
        if (tone["reduction_db"] or 0.0) < 15.0:
            continue
        for wanted in expected:
            if abs(frequency - wanted) < 2.0 and wanted not in locked:
                locked[wanted] = entry["t"]
                print(f"{wanted:.0f} Hz 15 dB down {entry['t']:.1f} s after it started", flush=True)
