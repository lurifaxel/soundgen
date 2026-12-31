"""Can an iPhone used as the Mac's microphone replace the phone page? One sitting of about 4 minutes. Start at `run`.

It plays hums, listens with the iPhone and the MacBook at once, and answers with pass or fail: are 90 to 160 Hz
heard, at a steady level; how far the two clocks drift; how late the sound arrives; how much quieter a 120 Hz hum
gets at the iPhone; and does the sound keep coming while the iPhone is held at an ear.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.live import Live
from noise_cancelling.phone.mac_mic import WINDOW_SEC, MacMicPhone

HUMS_HZ = (90.0, 120.0, 160.0)
HUM_LEVEL = 0.07  # of full scale, each
OTHER_HZ, OTHER_LEVEL = 700.0, 0.15  # a sudden louder sound, which would make automatic gain duck the hums
BEEP_HZ, BEEP_LEVEL, BEEPS = 1000.0, 0.1, 5
STEADY_SEC, BURST_AT, BURST_SEC = 30.0, 14.0, 3.0
SETTLE_SEC = 3.0
CANCEL_HZ, CANCEL_SEC, CHECK_SEC = 120.0, 40.0, 5.0
EAR_SEC = 30.0

CLEAR_DB = 20.0  # each hum this far above the iPhone's own floor
SPREAD_DB = 1.5  # a steady hum's level may wander this much, and a louder sound move it this much
DRIFT_PPM = 200.0
JITTER_DEG = 6.0  # what is left after the drift: 6 degrees still allows 20 dB
LAG_SEC = 0.4  # the controller allows 0.5 s for this and the speakers
GAINED_DB = 15.0
GAP_SEC = 1.0


@dataclass
class Bench:
    """What the check plays on and listens with: the real Mac and iPhone, or made-up ones."""

    iphone: MacMicPhone
    mac: MacMicPhone
    noise: object  # a ToneSet of 4 tones: the hums and one more
    anti: object  # a ToneSet of 1 tone
    say: Callable[[str], object]
    wait: Callable[[str], object]  # ask for something and go on when it is done
    clock: Callable[[], float]
    sleep: Callable[[float], None]
    elsewhere: bool = False  # the 120 Hz hum for cancelling is played by someone else
    sounds: dict = field(default_factory=dict)  # recordings to keep


def run(bench: Bench, at_ear: bool = True) -> dict:
    """Every question with its numbers and `passed`, and `passed` for them all."""
    bench.iphone.prepare()
    bench.mac.prepare()
    bench.say("Leave the iPhone and the Mac alone and be quiet, about 2 minutes.")
    report: dict = {}
    steady = _steady(bench)
    report["heard"] = _heard(steady)
    report["level"] = _level(steady)
    report["clock"] = _clock(steady)
    report["delay"] = _delay(bench)
    report["cancel"] = _cancel(bench)
    if at_ear:
        report["at_ear"] = _at_ear(bench)
    report["passed"] = at_ear and all(entry["passed"] for entry in report.values())
    return report


def _silence(bench: Bench) -> None:
    for i, hz in enumerate((*HUMS_HZ, OTHER_HZ)):
        bench.noise.set(i, hz, 0.0)


def _levels(mic: MacMicPhone, frequencies) -> list[complex] | None:
    mic.listen_for(list(frequencies))
    bank = mic.tone_bank()
    if bank is None:
        return None
    return [10 ** (t["magnitude_dbfs"] / 20) * np.exp(1j * math.radians(t["reference_phase_deg"]))
            for t in bank["tones"]]


def _db(value: float) -> float:
    return 20 * math.log10(value + 1e-12)


def _steady(bench: Bench) -> dict:
    """The floor with nothing playing, then the hums for half a minute with a louder sound in the middle."""
    _silence(bench)
    bench.sleep(1.0)
    floor = []
    for _ in range(5):
        bench.sleep(WINDOW_SEC)
        floor.append((_levels(bench.iphone, HUMS_HZ), _levels(bench.mac, HUMS_HZ)))
    for i, hz in enumerate(HUMS_HZ):
        bench.noise.set(i, hz, HUM_LEVEL)
    began, readings = bench.clock(), []
    bench.sleep(SETTLE_SEC)
    while (now := bench.clock() - began) < STEADY_SEC:
        burst = BURST_AT <= now < BURST_AT + BURST_SEC
        bench.noise.set(3, OTHER_HZ, OTHER_LEVEL if burst else 0.0)
        iphone, mac = _levels(bench.iphone, HUMS_HZ), _levels(bench.mac, HUMS_HZ)
        if iphone is not None and mac is not None:
            readings.append((now, iphone, mac, bench.iphone.clock_id))
        bench.sleep(0.5)
    _silence(bench)
    return {"floor": floor, "readings": readings}


def _heard(steady: dict) -> dict:
    """Each hum against the floor, at the iPhone, and at the MacBook to tell a deaf iPhone from quiet speakers."""
    entry: dict = {}
    for which, name in ((0, "iphone"), (1, "mac")):
        above = []
        for i in range(len(HUMS_HZ)):
            floor = max((abs(f[which][i]) for f in steady["floor"] if f[which] is not None), default=0.0)
            level = statistics.median(abs(r[1 + which][i]) for r in steady["readings"]) if steady["readings"] else 0.0
            above.append(round(_db(level) - _db(floor), 1))
        entry[f"{name}_above_floor_db"] = above
    entry["passed"] = min(entry["iphone_above_floor_db"]) >= CLEAR_DB
    return entry


def _level(steady: dict) -> dict:
    """Does the iPhone turn a steady hum down, or duck it for a louder sound?"""
    spreads, ducks = [], []
    for i in range(len(HUMS_HZ)):
        quiet = [_db(abs(r[1][i])) for r in steady["readings"]
                 if not BURST_AT - 0.5 <= r[0] < BURST_AT + BURST_SEC + 0.5]
        loud = [_db(abs(r[1][i])) for r in steady["readings"]
                if BURST_AT + 0.5 <= r[0] < BURST_AT + BURST_SEC - 0.5]
        if not quiet or not loud:
            return {"passed": False, "why": "too few readings"}
        spreads.append(round(float(np.percentile(quiet, 95) - np.percentile(quiet, 5)), 2))
        ducks.append(round(statistics.median(loud) - statistics.median(quiet), 2))
    return {"wander_db": spreads, "with_louder_sound_db": ducks,
            "passed": max(spreads) <= SPREAD_DB and max(abs(d) for d in ducks) <= SPREAD_DB}


def _clock(steady: dict) -> dict:
    """The iPhone's phase against the MacBook's: a straight line is drift, what is left is jitter or lost sound."""
    readings = steady["readings"]
    if len(readings) < 10 or len({r[3] for r in readings}) > 1:
        return {"passed": False, "why": "sound was lost" if readings else "too few readings"}
    times = np.array([r[0] for r in readings])
    drifts, jitters = [], []
    for i, hz in enumerate(HUMS_HZ):
        angle = np.unwrap([float(np.angle(r[1][i] / r[2][i])) for r in readings])
        slope, start = np.polyfit(times, angle, 1)
        drifts.append(slope / (2 * math.pi * hz) * 1e6)
        jitters.append(math.degrees(float(np.std(angle - slope * times - start))))
    drift, jitter = statistics.median(drifts), statistics.median(jitters)
    return {"drift_ppm": round(drift, 1), "jitter_deg": round(jitter, 1),
            "passed": abs(drift) <= DRIFT_PPM and jitter <= JITTER_DEG}


def _arrival(bench: Bench, mic: MacMicPhone, after: int, quiet: float) -> float | None:
    """When the first block holding the beep came, of those from sample `after` on."""
    for first, block, when in list(mic.blocks):
        if first >= after and abs(demodulate(block, mic.rate, BEEP_HZ, first)) > max(10 * quiet, 1e-4):
            return when
    return None


def _delay(bench: Bench) -> dict:
    """From asking the speakers for a beep until the program has it from each microphone."""
    lags: dict = {"iphone": [], "mac": []}
    mics = {"iphone": bench.iphone, "mac": bench.mac}
    for _ in range(BEEPS):
        bench.sleep(1.0)
        after = {name: mic.total for name, mic in mics.items()}
        quiet = {name: abs(_levels(mic, [BEEP_HZ])[0]) if mic.streaming else 0.0 for name, mic in mics.items()}
        began = bench.clock()
        bench.noise.set(3, BEEP_HZ, BEEP_LEVEL)
        bench.sleep(1.0)
        bench.noise.set(3, BEEP_HZ, 0.0)
        for name, mic in mics.items():
            if (when := _arrival(bench, mic, after[name], quiet[name])) is not None:
                lags[name].append(when - began)
    if not lags["iphone"]:
        return {"passed": False, "why": "no beep heard"}
    iphone, mac = (statistics.median(lags[name]) if lags[name] else None for name in ("iphone", "mac"))
    return {"iphone_sec": round(iphone, 3), "mac_sec": None if mac is None else round(mac, 3),
            "beeps_heard": len(lags["iphone"]), "passed": iphone <= LAG_SEC and len(lags["iphone"]) == BEEPS}


def _cancel(bench: Bench) -> dict:
    """The real test: the live canceller on the iPhone's readings, then the hum with it on and off."""
    bench.noise.set(1, CANCEL_HZ, 0.0 if bench.elsewhere else HUM_LEVEL)
    bench.sleep(1.0)
    heard, _ = bench.iphone.record("there", 2.0)
    if abs(demodulate(heard, bench.iphone.rate, CANCEL_HZ)) < 3e-4:
        _silence(bench)
        return {"passed": False, "why": "no 120 Hz hum at the iPhone"}
    session = Live(bench.iphone, bench.anti, max_tones=1, tell=bench.say, clock=bench.clock, sleep=bench.sleep)
    try:
        session.listen()
        session.run(CANCEL_SEC, lambda: None)
        session.on = True
        for i, controller in enumerate(session.controllers):
            session._apply(i, controller.command())
        bench.sleep(1.0)
        on, rate = bench.iphone.record("on", CHECK_SEC)
        session.silence()
        bench.sleep(1.0)
        off, _ = bench.iphone.record("off", CHECK_SEC)
    finally:
        session.silence()
        _silence(bench)
    hz = session.frequencies[0]
    gained = _db(_tone(off, rate, hz)) - _db(_tone(on, rate, hz))
    bench.sounds.update(cancel_on=(on, rate), cancel_off=(off, rate))
    return {"hum_hz": round(hz, 2), "quieter_db": round(gained, 1), "passed": gained >= GAINED_DB}


def _tone(audio: np.ndarray, rate: int, hz: float) -> float:
    """The tone's level: the median over short pieces, as the hum may not be exactly at `hz`."""
    size = int(WINDOW_SEC * rate)
    return statistics.median(abs(demodulate(audio[at:at + size], rate, hz)) for at in range(0, len(audio) - size + 1,
                                                                                           size))


def _at_ear(bench: Bench) -> dict:
    """Does the sound keep coming while the iPhone is picked up and held at an ear?"""
    bench.wait("Pick up the iPhone, hold it at your ear and press Enter. Then move and turn it until told to stop.")
    began, clock_at_start = bench.clock(), bench.iphone.clock_id
    last, longest = began, 0.0
    while (now := bench.clock()) - began < EAR_SEC:
        if bench.iphone.streaming:
            last = now
        else:
            longest = max(longest, now - last)
        bench.sleep(0.1)
    lost = bench.iphone.clock_id != clock_at_start
    bench.say("Done: you can put the iPhone down.")
    return {"longest_silence_sec": round(longest, 1), "sound_lost": lost,
            "passed": longest <= GAP_SEC and not lost}
