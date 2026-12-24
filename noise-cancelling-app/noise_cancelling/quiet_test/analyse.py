"""Work out the results of a quiet test from its saved folder. Start at `analyse`.

The MacBook microphone and what the speakers were given were saved side by side, sample by sample, so
delay and distortion come straight from the sound. A stopped run gives the results of the steps it did.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

from noise_cancelling.first_run.checks import MAX_LATENCY_SEC
from noise_cancelling.first_run.recording import AUDIO_FILE
from noise_cancelling.first_run.session_log import read_events
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.quiet_test.sounds import WEAK_HZ

SIDES = ("left", "right")
MAX_DELAY_SEC = 0.5
CLEAR_PEAK = 10.0  # times the usual size of the correlation, for a sweep to count as heard
STEADY_SAMPLES = 1.0  # a delay that changes by more than this turns the anti-tones against the noise
HEARD = 5.0  # times the room's own sound at that frequency
MOST_HARMONIC = 0.03  # of the tone: in simulation this halved the reduction in dB
LATE_SEC, EARLY_SEC = 4.0, (1.5, 3.5)  # the end of a stage, and just after its start, allowing for late readings
UNSTEADY = 0.05  # of the tone: the halves of a window differ by more only if something disturbed it
ENOUGH_LOUDER_DB = 10.0  # a smaller step would not show a gain control
SEEN_DB, FINE_DB = 0.5, 1.5  # the smallest gain change to report, and the blurriest reading to trust
ROOM_OFFSETS_HZ = (-25.0, -15.0, 0.0, 15.0, 25.0)  # one reading of a hiss can be small by chance, five hardly
RUMBLE = butter(4, 100.0, "highpass", fs=SAMPLE_RATE, output="sos")  # left out of how loud the phone's sound is
WINDOW = int(0.4 * SAMPLE_RATE)
MAX_CLOCK_PPM = 300


def analyse(folder: Path) -> dict[str, object]:
    events = list(read_events(folder))
    audio = open_audio(folder)
    return {"delay": delay(audio, events), "speakers": speakers(audio, events),
            "gain": gain(folder, audio, events), "ears": ears(events)}


def open_audio(folder: Path) -> np.ndarray:
    """Columns: MacBook microphone, left speaker, right speaker. The file may still be growing."""
    path = folder / AUDIO_FILE
    frames = path.stat().st_size // 12 if path.exists() else 0
    return np.memmap(path, np.float32, "r", shape=(frames, 3)) if frames else np.zeros((0, 3), np.float32)


# Delay

def sweeps(audio: np.ndarray, events: Iterable[dict]) -> list[dict]:
    """When each sweep came back, in samples after it was handed to the sound system."""
    found = []
    for event in (e for e in events if e["kind"] == "sweep"):
        part = np.asarray(audio[event["start_sample"] : event["start_sample"] + int(0.85 * SAMPLE_RATE)], dtype=float)
        lag, clear = _lag(part[:, 0], part[:, 1 + SIDES.index(event["speaker"])])
        found.append({"when": event["when"], "speaker": event["speaker"], "start_sample": event["start_sample"],
                      "delay_samples": lag, "heard": clear > CLEAR_PEAK})
    return found


def _lag(heard: np.ndarray, played: np.ndarray) -> tuple[float, float]:
    """How much later `heard` is than `played`, and how clearly it stands out."""
    if not len(played) or not np.any(played):
        return 0.0, 0.0
    match = np.abs(fftconvolve(heard - heard.mean(), played[::-1]))
    match = match[len(played) - 1 :][: int(MAX_DELAY_SEC * SAMPLE_RATE)]  # from no delay on
    top = int(np.argmax(match))
    if not 0 < top < len(match) - 1:
        return float(top), 0.0
    a, b, c = match[top - 1 : top + 2]
    return top + 0.5 * (a - c) / (a - 2.0 * b + c), float(b / max(np.median(match), 1e-15))


def delay(audio: np.ndarray, events: list[dict]) -> dict | None:
    found = [s for s in sweeps(audio, events) if s["heard"]]
    if not found:
        return None
    changes, times = [], []
    for side in SIDES:
        own = [s for s in found if s["speaker"] == side]
        changes += [s["delay_samples"] - own[0]["delay_samples"] for s in own]
        times += [s["start_sample"] for s in own]
    turns = np.polyfit(times, changes, 1)[0] if np.ptp(times) else 0.0
    seconds = float(np.median([s["delay_samples"] for s in found])) / SAMPLE_RATE
    return {"seconds": seconds, "change_samples": float(np.ptp(changes)), "steady": np.ptp(changes) <= STEADY_SAMPLES,
            "quick_enough": seconds <= MAX_LATENCY_SEC, "slope_ppm": float(turns * 1e6), "sweeps": found,
            "audio_problems": len({e["sample"] for e in events if e["kind"] in ("audio_status", "audio_slip")})}


# Speakers

def speakers(audio: np.ndarray, events: list[dict]) -> list[dict]:
    """For each speaker and tone: does it change when played louder, and what harmonics does it add?"""
    starts = [i for i, e in enumerate(events) if e["kind"] == "speakers_start"]
    events = events[starts[-1] :] if starts else events
    silent = [e for e in events if e["kind"] == "speaker_room"]
    steps = {}
    for event in (e for e in events if e["kind"] == "speaker_step"):
        steps.setdefault((event["speaker"], event["frequency_hz"]), []).append(event)
    found = []
    for (side, hz), own in steps.items():
        rooms = silent or [e for e in own if e["amplitude"] == 0.0]  # the first version had a silent step per tone
        played = [e for e in own if e["amplitude"] > 0.0]
        if rooms and len(played) > 1:
            found.append(_speaker_tone(audio, side, hz, rooms, played))
    return found


def _speaker_tone(audio: np.ndarray, side: str, hz: float, rooms: list[dict], steps: list[dict]) -> dict:
    room = np.min([_room(audio, hz, silent) for silent in rooms], axis=0)  # a noise may have come during one
    levels = []
    for step in steps:
        heard, path = _step(audio, side, hz, step)
        own = np.where(heard[1:] > HEARD * room[1:], heard[1:], 0.0)  # harmonics that are not just the room
        levels.append({"amplitude": step["amplitude"], "path": path, "heard": bool(heard[0] > HEARD * room[0]),
                       "second": own[0] / heard[0], "third": own[1] / heard[0],
                       "smallest_harmonic": HEARD * room[1:].max() / heard[0],  # that would have been seen
                       "disturbed": _halves_differ(audio, hz, step, room)})
    quiet, loud = levels[0], levels[-1]
    return {"speaker": side, "frequency_hz": hz, "heard": quiet["heard"], "levels": levels,
            "disturbed": quiet["disturbed"] or loud["disturbed"],
            "change": abs(loud["path"] - quiet["path"]) / max(abs(quiet["path"]), 1e-12),
            "change_db": 20.0 * math.log10(max(abs(loud["path"]), 1e-12) / max(abs(quiet["path"]), 1e-12)),
            "harmonics": max(loud["second"], loud["third"]),
            "harmonics_clear": bool(max(loud["second"], loud["third"], MOST_HARMONIC) > loud["smallest_harmonic"])}


def _step(audio: np.ndarray, side: str, hz: float, step: dict) -> tuple[np.ndarray, complex]:
    """The levels of the tone and its second and third harmonic, and the path from speaker to microphone."""
    start = step["start_sample"]
    part = np.asarray(audio[start : start + step["samples"]], dtype=float)
    heard = [demodulate(part[:, 0], SAMPLE_RATE, hz * n, start) for n in (1, 2, 3)]
    given = demodulate(part[:, 1 + SIDES.index(side)], SAMPLE_RATE, hz, start)
    return np.maximum(np.abs(heard), 1e-12), heard[0] / given  # a microphone that is off gives plain zeros


def _halves_differ(audio: np.ndarray, hz: float, step: dict, room: np.ndarray) -> bool:
    """What our speakers play stays the same throughout a window. Most other sounds do not."""
    start, half = step["start_sample"], step["samples"] // 2
    first, second = (np.array([demodulate(audio[at : at + half, 0], SAMPLE_RATE, hz * n, at) for n in (1, 2, 3)])
                     for at in (start, start + half))
    return bool(np.any(np.abs(first - second) > np.maximum(UNSTEADY * abs(first[0]), HEARD * room)))


def _room(audio: np.ndarray, hz: float, step: dict) -> np.ndarray:
    """The room's own level at and around the tone and its harmonics."""
    part = np.asarray(audio[step["start_sample"] : step["start_sample"] + step["samples"], 0], dtype=float)
    around = [[abs(demodulate(part, SAMPLE_RATE, hz * n + off)) for off in ROOM_OFFSETS_HZ] for n in (1, 2, 3)]
    return np.sqrt(np.mean(np.square(around), axis=1))


# Gain

def gain(folder: Path, audio: np.ndarray, events: list[dict]) -> dict | None:
    """How a weak, unchanging tone changes at each microphone while a loud one comes and goes."""
    starts = [i for i, e in enumerate(events) if e["kind"] == "gain_start"]
    events = events[starts[-1] :] if starts else []
    stages = {e["stage"]: e["start_sample"] for e in events if e["kind"] == "gain_stage"}
    ends = {e["stage"]: e["start_sample"] for e in events if e["kind"] == "gain_stage_end"}
    if len(ends) < 3:
        return None
    phone = {stage: [] for stage in stages}
    for e in (e for e in events if e["kind"] == "gain_reading"):
        phone[e["stage"]].append((e["sample"], abs(e["phasors"][0])))
    weak = next(e for e in events if e["kind"] == "play")["commands"][0, 0]
    mac = {stage: _mac_levels(audio, stages[stage], ends[stage], abs(weak)) for stage in stages}
    changes = {name: _changes(levels, stages, ends) for name, levels in (("phone", phone), ("mac", mac))}
    louder = _louder_db(folder, events)
    return {"louder_db": louder, **changes, "verdict": _verdict(changes["phone"], changes["mac"], louder),
            "share_undone": _share_undone(changes["phone"], louder)}


def _mac_levels(audio: np.ndarray, start: int, end: int, amplitude: float) -> list[tuple[int, float]]:
    return [(at + WINDOW, abs(demodulate(audio[at : at + WINDOW, 0], SAMPLE_RATE, WEAK_HZ, at)) / amplitude)
            for at in range(start, end - WINDOW, WINDOW // 2)]


def _changes(levels: dict, stages: dict, ends: dict) -> dict:
    """The weak tone in dB against before the loud one: during it, and once it has gone."""

    def pick(stage: str, late: bool) -> np.ndarray:
        since, until = ((ends[stage] - LATE_SEC * SAMPLE_RATE, ends[stage]) if late
                        else (stages[stage] + s * SAMPLE_RATE for s in EARLY_SEC))
        got = [level for at, level in levels[stage] if max(since, stages[stage] + SAMPLE_RATE) <= at <= until]
        return 20.0 * np.log10(np.maximum(got, 1e-9)) if got else np.array([np.nan])

    before = pick("before", late=True)
    result = {name: float(np.median(pick(stage, late)) - np.median(before)) for name, stage, late in (
        ("soon_db", "loud", False), ("held_db", "loud", True), ("just_after_db", "after", False),
        ("later_db", "after", True))}
    result["scatter_db"] = max(_scatter(pick(stage, late)) for stage, late in (
        ("before", True), ("loud", False), ("loud", True), ("after", False)))
    return result


def _scatter(levels: np.ndarray) -> float:
    """How far readings stray from a straight line: a slow gain control follows one, a passing noise does not."""
    if len(levels) < 4:
        return math.nan
    at = np.arange(len(levels))
    return float(np.std(levels - np.polyval(np.polyfit(at, levels, 1), at)))


def _louder_db(folder: Path, events: list[dict]) -> float | None:
    """How much louder everything got at the phone, from its raw recordings."""
    levels = {}
    for event in (e for e in events if e["kind"] == "gain_recording"):
        file = folder / "phone" / f"{event['capture']}_reading.wav"
        if file.exists():
            sound = wavfile.read(file)[1].astype(float)
            sound = sosfilt(RUMBLE, sound)[len(sound) // 2 :]  # past the change
            levels[event["stage"]] = 20.0 * math.log10(max(float(np.std(sound)), 1e-9))
    return levels["loud"] - levels["before"] if {"loud", "before"} <= set(levels) else None


def _worst(change: dict) -> float:
    return max((change[k] for k in ("soon_db", "held_db", "just_after_db")), key=abs)


def _share_undone(phone: dict, louder: float | None) -> float | None:
    """0 for a fixed gain, 1 for one that undoes the whole change in level."""
    if louder is None:
        return None
    came_in = louder - phone["held_db"]  # before the phone's gain acted on it
    return -phone["held_db"] / came_in if came_in > 0.0 else None


def _verdict(phone: dict, mac: dict, louder: float | None) -> str:
    """Whose gain changed: both microphones hear the same speakers."""
    needed = [change[k] for change in (phone, mac) for k in ("soon_db", "held_db", "just_after_db", "scatter_db")]
    if not np.all(np.isfinite(needed)):  # some part was not read, and the slow part matters most
        return "unclear"
    limit = max(SEEN_DB, 3.0 * phone["scatter_db"], 3.0 * mac["scatter_db"])
    at_phone, at_mac = _worst(phone), _worst(mac)
    if abs(at_phone) > limit and abs(at_mac) > limit:
        return "speakers" if abs(at_phone - at_mac) <= limit else "several"
    if abs(at_phone) > limit:
        return "phone"
    if abs(at_mac) > limit:
        return "mac"
    return "steady" if limit <= FINE_DB and louder is not None and louder >= ENOUGH_LOUDER_DB else "unclear"


# Ears

def ears(events: Iterable[dict]) -> dict[str, dict]:
    """How each speaker sounds at each ear, from the latest hold there."""
    held: dict[str, list] = {}
    for event in events:
        if event["kind"] == "ear_start":
            held[event["side"]] = []
        elif event["kind"] == "ear_reading":
            held[event["side"]].append(event)
    return {side: _ear(readings) for side, readings in held.items() if len(readings) > 3}


def _ear(readings: list[dict]) -> dict:
    """Fit the paths, with the phone's clock running a little fast or slow against the Mac's.

    That clock's offset is not known, so the phases hold between the speakers at one ear and not
    from one ear, or one tone, to the next.
    """
    hz = np.array(readings[0]["frequencies_hz"])
    heard = np.array([r["phasors"] for r in readings])  # reading, tone
    commands = np.array([r["command"] for r in readings])  # reading, speaker
    times = np.array([r["time_sec"] for r in readings])
    times = times - times[0]
    size = np.maximum(np.linalg.norm(heard, axis=0), 1e-12)
    best = None
    for ppm in range(-MAX_CLOCK_PPM, MAX_CLOCK_PPM + 1):
        still = heard * np.exp(-2j * math.pi * ppm * 1e-6 * np.outer(times, hz))
        paths, *_ = np.linalg.lstsq(commands, still, rcond=None)
        left = np.linalg.norm(still - commands @ paths, axis=0) / size
        total = float(np.linalg.norm(left))
        if best is None or total < best[0]:
            best = (total, ppm, paths.T, left)
    _, ppm, paths, left = best
    spare = len(times) / (len(times) - commands.shape[1])
    misfits = left * math.sqrt(spare)
    return {"frequencies_hz": hz, "paths": paths, "misfits": misfits, "misfit": float(np.median(misfits)),
            "clock_ppm": ppm}
