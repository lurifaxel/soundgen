"""How near its limit is always-on on recorded hums, at the microphone? Start at `main`.

Each recording in `sounds/` is the room of the made-up Mac (`always_on/made_up_mac.py`) at the real Mac's delay, with
nothing known from before. The app aims to cancel at the microphone, so the guess at the ears plays no part here.
Per recording: how much quieter 90 to 160 Hz gets, the limit (each second's tones there taken out with hindsight), and
the seconds until it is within 3 dB of where it ends.

    python scripts/simulate_always_on_sounds.py [recording.wav ...]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, find_peaks, resample_poly, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.always_on import decide, made_up_mac, profile, rehearse_live  # noqa: E402

FS, SECONDS, LEVEL = 48000, 90, 0.006
REAL_WAYS = ((0.8, int(os.environ.get("DELAY", "45120"))), (0.7, int(os.environ.get("DELAY", "45120")) + 60))
SOUNDS = Path(__file__).resolve().parents[1] / "sounds"
BAND = butter(6, (88, 162), "bandpass", fs=FS, output="sos")


def main(paths: list[str]) -> None:
    made_up_mac.WAYS = rehearse_live.WAYS = REAL_WAYS
    # Aim at the microphone, not at the guess for the ears.
    decide.predicted_knob = lambda model, hz: 1 + 0j if profile.LOWEST_HZ <= hz <= profile.HIGHEST_HZ else None
    print(f"{'recording':28}{'app dB':>8}{'limit dB':>10}{'within 3 dB at s':>18}  tones played, Hz")
    for path in [Path(p) for p in paths] or sorted(SOUNDS.glob("*.wav")):
        room = load(path)
        each, played = run(room)
        settled = float(np.median(each[-30:]))
        near = next((i for i in range(len(each) - 2) if min(each[i : i + 3]) >= settled - 3), None)
        print(f"{path.stem:28}{total(room, each):8.1f}{limit(room):10.1f}{near if settled > 1 else '-':>18}  "
              f"{' '.join(f'{hz:.1f}' for hz in played)}", flush=True)


def load(path: Path) -> np.ndarray:
    """`SECONDS` of the recording, looped, at 48 kHz and `LEVEL` RMS."""
    rate, sound = wavfile.read(path)
    sound = sound.astype(float).reshape(len(sound), -1)[:, 0]
    sound = resample_poly(sound, FS, rate)
    sound = np.tile(sound, (SECONDS + 60) * FS // sound.size + 2)[: (SECONDS + 60) * FS]
    return sound * LEVEL / sound.std()


def play(room: np.ndarray) -> tuple[np.ndarray, list[float], bool]:
    """What reaches the microphone from the speakers, the pitches it ended up playing, and whether it stopped."""
    live = rehearse_live.made_up({}, dead_hz=None)
    live.rig.other = lambda s: room[s]
    live.app.strength = 1.0  # the whole anti-tone, aimed at the microphone
    while live.rig.mac.heard_samples < SECONDS * FS and not live.stopped:
        live.step()
    count = SECONDS * FS
    ours = np.zeros(count)
    for speaker, gain, late in live.rig.ways():
        ours[late:] += gain * live.rig.played[: count - late, speaker]
    return ours, sorted(t.hum.hz for t in live.app.tones if t.command), bool(live.stopped)


def run(room: np.ndarray) -> tuple[list[float], list[float]]:
    """The drop in each second, and the pitches it ended up playing."""
    ours, played, _ = play(room)
    count = ours.size
    before = sosfiltfilt(BAND, room[:count])
    after = sosfiltfilt(BAND, room[:count] + ours)
    drops = [power_db(before[i : i + FS]) - power_db(after[i : i + FS]) for i in range(0, count, FS)]
    return drops, played


def power_db(sound: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(sound**2) + 1e-20))


def total(room: np.ndarray, drops: list[float]) -> float:
    """Over the last 30 s: the power before against the power after."""
    before = sosfiltfilt(BAND, room[: SECONDS * FS])
    powers = [np.mean(before[i * FS : (i + 1) * FS] ** 2) for i in range(SECONDS - 30, SECONDS)]
    left = [p * 10 ** (-d / 10) for p, d in zip(powers, drops[-30:], strict=True)]
    return float(10 * np.log10(sum(powers) / sum(left)))


def limit(room: np.ndarray, most: int = 3) -> float:
    """The same if the `most` loudest tones of each second were taken out exactly."""
    band = sosfiltfilt(BAND, room[: SECONDS * FS])
    before, after = 0.0, 0.0
    at = np.arange(FS) / FS
    for i in range(SECONDS - 30, SECONDS):
        second = band[i * FS : (i + 1) * FS]
        spectrum = np.abs(np.fft.rfft(second * np.hanning(FS), 8 * FS))
        peaks = find_peaks(spectrum[90 * 8 : 160 * 8], distance=2 * 8)[0]
        rest = second.copy()
        for k in sorted(peaks, key=lambda k: -spectrum[90 * 8 + k])[:most]:
            hz = 90 + k / 8
            basis = np.stack([np.cos(2 * np.pi * hz * at), np.sin(2 * np.pi * hz * at)], axis=1)
            rest -= basis @ np.linalg.lstsq(basis, rest, rcond=None)[0]
        before, after = before + np.mean(second**2), after + np.mean(rest**2)
    return float(10 * np.log10(before / after))


if __name__ == "__main__":
    main(sys.argv[1:])
