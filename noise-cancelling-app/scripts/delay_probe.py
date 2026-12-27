#!/usr/bin/env python3
"""How short can this Mac's delay from speaker to microphone be made? Plays a few quiet sweeps. Start at `main`.

    python scripts/delay_probe.py                          # built-in speakers and microphone
    python scripts/delay_probe.py --mic "USB"              # a wired microphone, by part of its name

For each block size it plays the quiet test's sweep three times and finds it in the recording. About 30 s.
Note the Mac's volume: the sweeps are quiet, at 4% of full scale. The table is also saved in runs/delay_probe/.
This times Python's sound layer; `native_delay_probe.sh` times Core Audio itself.
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.quiet_test.sounds import SAMPLE_RATE, sweep

BLOCKS = (32, 64, 128, 256, 512)
REPEATS = 3
GAP_SEC = 0.6  # longer than any delay expected


def signal_to_play() -> tuple[np.ndarray, list[int]]:
    """The sweeps with silence around them, and where each starts."""
    chirp, gap = sweep(), np.zeros(int(GAP_SEC * SAMPLE_RATE))
    starts = [gap.size + n * (chirp.size + gap.size) for n in range(REPEATS)]
    return np.concatenate([gap, *[part for _ in range(REPEATS) for part in (chirp, gap)]]), starts


def delays_ms(recorded: np.ndarray, starts: list[int]) -> list[float]:
    """For each sweep, how long after it was handed to the sound system it came back; nan if not found."""
    chirp = sweep()
    found = []
    for start in starts:
        part = recorded[start : start + chirp.size + int(GAP_SEC * SAMPLE_RATE)]
        size = part.size + chirp.size
        match = np.fft.irfft(np.fft.rfft(part, size) * np.conj(np.fft.rfft(chirp, size)), size)
        match = np.abs(match[: part.size - chirp.size])
        peak = int(np.argmax(match))
        clear = match[peak] > 8 * np.median(match)
        found.append(1000.0 * peak / SAMPLE_RATE if clear else float("nan"))
    return found


def play_and_record(sd, out: np.ndarray, devices: tuple[int, int], block: int) -> tuple[np.ndarray, list[str]]:
    """`out` played on the left and what the microphone heard meanwhile, with a stream that is closed after."""
    recorded, troubles, at, done = np.zeros(out.size, dtype="float32"), set(), [0], threading.Event()

    def callback(indata, outdata, frames, when, status):
        if status:
            troubles.add(str(status))
        start = at[0]
        count = min(frames, out.size - start)
        outdata.fill(0)
        outdata[:count, 0] = out[start : start + count]
        recorded[start : start + count] = indata[:count, 0]
        at[0] = start + count
        if at[0] >= out.size:
            raise sd.CallbackStop

    with sd.Stream(samplerate=SAMPLE_RATE, device=devices, channels=1, dtype="float32", blocksize=block,
                   latency=0.0, callback=callback, finished_callback=done.set):
        if not done.wait(timeout=out.size / SAMPLE_RATE + 5.0):
            troubles.add("the stream did not finish")
    return recorded, sorted(troubles)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--speakers", default="MacBook")
    parser.add_argument("--mic", default="MacBook")
    args = parser.parse_args(argv)

    import sounddevice as sd

    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device

    mic = resolve_input_device(args.mic)
    speakers, name = resolve_output_device(args.speakers, role="test")
    lines = []

    def say(line: str) -> None:
        print(line, flush=True)
        lines.append(line)

    say(f"speakers: {name}; microphone: {sd.query_devices(mic)['name']}")
    out, starts = signal_to_play()
    say("block   round trip ms (three sweeps)   dropouts")
    saved = APP_ROOT / "runs" / "delay_probe" / f"python-{time.strftime('%Y%m%d-%H%M%S')}.txt"
    saved.parent.mkdir(parents=True, exist_ok=True)
    for block in BLOCKS:
        recorded, dropouts = play_and_record(sd, out.astype("float32"), (mic, speakers), block)
        found = delays_ms(recorded, starts)
        say(f"{block:5d}   " + " ".join(f"{ms:8.1f}" for ms in found) + "      " + (", ".join(dropouts) or "none"))
        saved.write_text("\n".join(lines) + "\n")  # after each, so an interrupted run keeps what it measured
    print(f"saved in {saved}")


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)  # the streams are closed; PortAudio's own shutdown has hung on this Mac after small blocks
