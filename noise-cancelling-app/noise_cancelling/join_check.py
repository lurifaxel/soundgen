"""Can another device join as a speaker? Is it loud enough, and does its clock hold still? Start at `main`.

    python -m noise_cancelling.join_check --speaker "JBL Flip"    # any output the Mac lists; plays, 63 s
    python -m noise_cancelling.join_check --listen --tone 300     # a phone or another computer plays the tone

The MacBook's microphone listens. A speaker the Mac plays gets quiet tones at 150, 300 and 450 Hz and a pilot at
18.5 kHz, which few adults hear. With `--listen`, another device plays one steady tone (any tone generator on it)
12 cm from the microphone, as far as it would be from an ear.

An anti-tone from that device must stay within `ENOUGH_DEG` of where it was aimed, or it does more harm than good.
Said for each tone: how its angle moves against the MacBook's clock, what is left of that once a constant rate is
allowed for (the rate learnt in the first third), and what is left once the pilot is followed.
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import sounddevice as sd

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device

APP = Path(__file__).resolve().parents[1]
RATE = 48_000
TONES_HZ = (150.0, 300.0, 450.0)
PILOT_HZ = 18_500.0
LEVEL = 0.02  # of full scale, each tone and the pilot: quiet at any speaker's volume
QUIET_SEC, PLAY_SEC, SETTLE_SEC, FADE_SEC = 2.0, 60.0, 1.0, 0.3
WINDOW_SEC, PILOT_WINDOW_SEC = 0.5, 0.1
ENOUGH_DEG = 10.0
HEARD = 4.0  # times the room's own sound at that pitch
# The buzz at the MacBook's microphone in the runs of 2026-12-26: half of it is enough from a device by an ear.
BUZZ_AT_MAC = {150.0: 1.2e-3, 300.0: 2.0e-4, 450.0: 1.1e-4}


def stimulus(tones: tuple, seconds: float = PLAY_SEC) -> np.ndarray:
    """The tones and the pilot, faded in and out, the same on both channels."""
    n = np.arange(int(seconds * RATE))
    ramp = np.minimum(1.0, np.minimum(n, n[::-1]) / (FADE_SEC * RATE))
    wave = sum(LEVEL * np.sin(2 * np.pi * hz * n / RATE) for hz in (*tones, PILOT_HZ))
    return np.repeat((ramp * wave)[:, None], 2, axis=1).astype(np.float32)


def phasors(heard: np.ndarray, hz: float, window_sec: float) -> tuple[np.ndarray, np.ndarray]:
    """The tone in each window, all on one clock, and the middle of each window in seconds."""
    size = int(window_sec * RATE)
    starts = np.arange(0, heard.size - size + 1, size)
    found = np.array([demodulate(heard[s: s + size], RATE, hz, s) for s in starts])
    return (starts + size / 2.0) / RATE, found


def _worst(angles: np.ndarray) -> float:
    return float(np.degrees(np.max(np.abs(angles))))


def judge(heard: np.ndarray, hz: float, room: np.ndarray, pilot: tuple | None) -> dict:
    """One tone: its level, and how far its angle strays in three ways, in degrees (the worst window)."""
    times, found = phasors(heard, hz, WINDOW_SEC)
    level = float(np.median(np.abs(found)))
    floor = float(np.median(np.abs(phasors(room, hz, WINDOW_SEC)[1])))
    angle = np.unwrap(np.angle(found))
    early = times < times[0] + (times[-1] - times[0]) / 3.0
    slope, start = np.polyfit(times[early], angle[early], 1)
    row = {"hz": hz, "level": level, "over_room": level / max(floor, 1e-12),
           "ppm": float(slope / (2 * np.pi * hz) * 1e6),
           "as_is": _worst(angle - angle[0]), "constant_rate": _worst(angle - (start + slope * times))}
    if pilot:
        at, turned = pilot
        left = angle - np.interp(times, at, turned) * hz / PILOT_HZ
        row["pilot"] = _worst(left - np.median(left[early]))
    return row


def pilot_angle(heard: np.ndarray, room: np.ndarray) -> tuple | None:
    """The pilot's angle over time, or None if it does not arrive."""
    times, found = phasors(heard, PILOT_HZ, PILOT_WINDOW_SEC)
    floor = np.median(np.abs(phasors(room, PILOT_HZ, PILOT_WINDOW_SEC)[1]))
    if np.median(np.abs(found)) < HEARD * max(float(floor), 1e-12):
        return None
    return times, np.unwrap(np.angle(found))


def analyse(heard: np.ndarray, tones: tuple, with_pilot: bool) -> list[dict]:
    """`heard` starts with `QUIET_SEC` of the room alone, or for `--listen` is all the tone."""
    room = heard[: int(QUIET_SEC * RATE)]
    playing = heard[int((QUIET_SEC + SETTLE_SEC) * RATE): int((QUIET_SEC + PLAY_SEC - SETTLE_SEC) * RATE)]
    pilot = pilot_angle(playing, room) if with_pilot else None
    return [judge(playing, hz, room, pilot) for hz in tones]


def said(row: dict) -> str:
    hz, need = row["hz"], BUZZ_AT_MAC.get(row["hz"])
    if row["over_room"] < HEARD:
        return f"{hz:4.0f} Hz: not heard over the room"
    loud = f", {row['level'] / need:.2f} times the buzz" if need else ""
    held = min(row["constant_rate"], row.get("pilot", float("inf")))
    pilot = f", following the pilot {row['pilot']:.0f}" if "pilot" in row else ", pilot not heard"
    return (f"{hz:4.0f} Hz: {row['over_room']:.0f} times the room{loud}; clock {row['ppm']:+.1f} ppm; strays "
            f"{row['as_is']:.0f} degrees as is, {row['constant_rate']:.0f} at a constant rate{pilot}: "
            f"{'holds' if held <= ENOUGH_DEG else 'DOES NOT HOLD'}")


def record(speaker: str | None, tones: tuple) -> np.ndarray:
    """What the MacBook's microphone hears: the room, then the device."""
    mic = resolve_input_device("MacBook Pro Microphone")
    output = None if speaker is None else resolve_output_device(speaker, role="test")[0]
    got: list[np.ndarray] = []
    with sd.InputStream(device=mic, channels=1, samplerate=RATE, dtype="float32",
                        callback=lambda data, *_: got.append(data[:, 0].copy())):
        time.sleep(QUIET_SEC)
        if output is None:
            input("Room recorded. Start the tone on the other device, then press Enter.")
            got[:] = got[: int(QUIET_SEC * RATE / len(got[0]))]
            time.sleep(PLAY_SEC)
        else:
            sd.play(stimulus(tones), RATE, device=output, blocking=True)
            time.sleep(0.5)  # a Bluetooth speaker is late
    return np.concatenate(got).astype(float)


def main(argv: list[str] | None = None, recorder: Callable = record) -> list[dict]:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--speaker", help="an output device of this Mac, by name")
    which.add_argument("--listen", action="store_true", help="another device plays the tone")
    parser.add_argument("--tone", type=float, default=300.0, help="with --listen, the tone that device plays")
    parser.add_argument("--out", type=Path, default=APP / "runs" / "join_check")
    args = parser.parse_args(argv)
    tones = (args.tone,) if args.listen else TONES_HZ
    heard = recorder(args.speaker, tones)
    args.out.mkdir(parents=True, exist_ok=True)
    saved = args.out / f"{time.strftime('%Y%m%d-%H%M%S')}.npz"
    np.savez_compressed(saved, heard=heard.astype(np.float32), rate=RATE, tones=tones)
    rows = analyse(heard, tones, with_pilot=not args.listen)
    print("\n".join(said(row) for row in rows), f"\nsaved in {saved}")
    return rows


if __name__ == "__main__":
    main()
