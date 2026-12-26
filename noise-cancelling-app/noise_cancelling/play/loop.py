"""Turn a recording of a hum into a loop to play as the noise, and say what the app could do with it.

    python scripts/make_hum_loop.py fridge.mp3                     # writes fridge.loop.wav
    python scripts/make_hum_loop.py fridge.mp3 --out hum.wav --start 5 --seconds 20

The player repeats the file end to end. A tone that jumps at the join is a new tone to the canceller, so
the loop is cut where the sound comes round to how it started, and the join is crossfaded. Start at `make_loop`.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, correlate, sosfiltfilt

from noise_cancelling.listen.hum_check import check, in_words, read

RATE = 48_000
FADE_SEC = 0.5
SEARCH_SEC = 2.0  # the loop may end this much before the length asked for
MATCH_BELOW_HZ = 1000.0  # the join is lined up on the tones, not on the hiss above them
PEAK = 0.9
SHORTEST_SEC = 6.0


def make_loop(samples: np.ndarray, seconds: float, rate: int = RATE) -> np.ndarray:
    """At most `seconds` of `samples`, which joins up with itself when repeated."""
    fade = int(FADE_SEC * rate)
    longest = min(int(seconds * rate), samples.size - fade)
    if longest < (SHORTEST_SEC - SEARCH_SEC) * rate:
        raise ValueError(f"The recording is too short: give at least {SHORTEST_SEC:.0f} seconds.")
    length = _best_length(samples, longest - int(SEARCH_SEC * rate), longest, fade, rate)
    loop = samples[:length].copy()
    ramp = np.linspace(0.0, 1.0, fade, endpoint=False)
    # The loop starts by carrying on from its end, and fades from there into the beginning.
    loop[:fade] = samples[length:length + fade] * (1.0 - ramp) + samples[:fade] * ramp
    return loop


def _best_length(samples: np.ndarray, shortest: int, longest: int, fade: int, rate: int) -> int:
    """The length after which the recording sounds most like its own start."""
    low = sosfiltfilt(butter(4, MATCH_BELOW_HZ, fs=rate, output="sos"), samples)
    start = low[:fade]
    later = low[shortest:longest + fade]
    match = correlate(later, start, mode="valid", method="fft")
    energy = np.convolve(later**2, np.ones(fade), mode="valid")
    return shortest + int(np.argmax(match / np.sqrt(np.maximum(energy, 1e-30))))


def load(path: Path) -> np.ndarray:
    """Any sound file as mono at RATE. Needs ffmpeg, or a Mac's own afconvert."""
    with tempfile.TemporaryDirectory() as folder:
        wav = Path(folder) / "in.wav"
        if shutil.which("ffmpeg"):
            command = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), str(wav)]
        elif shutil.which("afconvert"):
            command = ["afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1", str(path), str(wav)]
        else:
            raise RuntimeError("Install ffmpeg to read this file.")
        subprocess.run(command, check=True)
        samples, _ = read(wav)
    return samples


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recording", type=Path)
    parser.add_argument("--out", type=Path, help="default: beside the recording, as NAME.loop.wav")
    parser.add_argument("--start", type=float, default=0.0, help="seconds to skip at the beginning")
    parser.add_argument("--seconds", type=float, default=30.0, help="the longest loop to make")
    args = parser.parse_args(argv)
    out = args.out or args.recording.with_suffix(".loop.wav")
    try:
        samples = load(args.recording)[int(args.start * RATE):]
        loop = make_loop(samples - samples.mean(), args.seconds)
        loop *= PEAK / max(np.abs(loop).max(), 1e-9)
        wavfile.write(out, RATE, np.round(loop * 32767).astype(np.int16))
        # Judged as it will play: repeated for at least 20 seconds.
        played = np.tile(loop, int(np.ceil(20 * RATE / loop.size)))
        print(f"Wrote {out}, a {loop.size / RATE:.1f} s loop.\n")
        print(in_words(check(played, RATE)))
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as problem:
        print(f"Could not make a loop: {problem}")
        return 1
    return 0
