"""Make matched PCM sources for the remote player. Start at `main`.

The default output lives in ignored runs/. Copy the selected files into the remote player's sounds/ directory.
Use --check-timing for a silent simulation of the glide with the timed secondary.
"""

import argparse
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

from noise_cancelling.always_on import speaker_test
from scripts.simulate_glide_full_test import make_live, observe_tests, run_live

SOURCE = Path("sounds/glide-120-to-120.2Hz.wav")
DEFAULT_OUTPUT = Path("runs/glide-fixtures")
# The simulated source runs six seconds ahead of the controller clock.
SOURCE_OFFSET = 6.0
SECONDARY_SHARE = 1 / 14
PRIMARY_PEAK = 0.9


def primary_sources() -> tuple[int, np.ndarray, np.ndarray]:
    """Read the existing glide and make a steady tone of the same peak."""
    with wave.open(str(SOURCE)) as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2:
            raise ValueError("The glide must be mono 16-bit PCM")
        rate = source.getframerate()
        glide = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(float)
    glide *= PRIMARY_PEAK / np.max(np.abs(glide))
    steady = PRIMARY_PEAK * np.sin(2 * np.pi * 120 * np.arange(glide.size) / rate)
    return rate, steady, glide


def secondary(rate: int, count: int, hz: float, onset: float) -> np.ndarray:
    """A one-second cosine ramp avoids a click at the onset and loop boundary."""
    t = np.arange(count) / rate
    up = np.clip(t - onset, 0, 1)
    down = np.clip((count / rate - t), 0, 1)
    envelope = (0.5 - 0.5 * np.cos(np.pi * up)) * (0.5 - 0.5 * np.cos(np.pi * down))
    return PRIMARY_PEAK * SECONDARY_SHARE * envelope * np.sin(2 * np.pi * hz * t)


def write_wave(path: Path, rate: int, sound: np.ndarray) -> None:
    if np.max(np.abs(sound)) >= 1:
        raise ValueError("The fixture would clip")
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        target.writeframes(np.rint(sound * 32767).astype("<i2").tobytes())


def check_timing(
    rate: int, glide: np.ndarray, extra: np.ndarray, two_rounds: bool, secondary_enabled: bool
) -> None:
    """Run the actual controller against the fixture at the simulated microphone."""
    live = make_live(0.2, secondary_enabled, two_rounds)
    intervals = observe_tests(live)
    from noise_cancelling.play.mac_audio import SAMPLE_RATE

    def room(samples: np.ndarray) -> np.ndarray:
        positions = (samples / SAMPLE_RATE + SOURCE_OFFSET) * rate
        indices = np.floor(positions).astype(int) % glide.size
        fraction = positions % 1
        following = (indices + 1) % glide.size
        sound = glide + (extra if secondary_enabled else 0)
        return (sound[indices] * (1 - fraction) + sound[following] * fraction) * (0.0028 / PRIMARY_PEAK)

    live.rig.other = room
    if two_rounds:
        with patch.object(speaker_test, "_judge_quickly", lambda *args: None):
            run_live(live)
    else:
        run_live(live)
    print(
        f"secondary={secondary_enabled} two_rounds={two_rounds} "
        f"intervals={intervals} stopped={live.stopped}",
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--secondary-hz", type=int, choices=(93, 107), default=93)
    parser.add_argument(
        "--onset", type=float, default=24.0,
        help="secondary onset on the source clock; controller time is onset minus 6 s",
    )
    parser.add_argument("--check-timing", action="store_true")
    args = parser.parse_args()
    rate, steady, glide = primary_sources()
    if not 1 <= args.onset <= len(glide) / rate - 2:
        parser.error("onset must leave at least two seconds before the loop ends")
    extra = secondary(rate, glide.size, args.secondary_hz, args.onset)
    controller_onset = args.onset - SOURCE_OFFSET
    print(
        f"secondary={args.secondary_hz}Hz source_onset={args.onset:.1f}s "
        f"controller_onset={controller_onset:.1f}s",
        flush=True,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    for label, primary in (("steady", steady), ("glide", glide)):
        for suffix, sound in (("alone", primary), (f"plus-{args.secondary_hz}Hz", primary + extra)):
            path = args.output / f"fixture-{label}-{suffix}.wav"
            write_wave(path, rate, sound)
            print(path, flush=True)
    if args.check_timing:
        for secondary_enabled in (False, True):
            for two_rounds in (False, True):
                check_timing(rate, glide, extra, two_rounds, secondary_enabled)


if __name__ == "__main__":
    main()
