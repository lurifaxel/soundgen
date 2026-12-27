"""Is there a hum here that the app could reduce? Listens, plays nothing. Start at `check`.

    python scripts/hum_check.py               # 20 s from the MacBook microphone
    python scripts/hum_check.py --wav x.wav   # a recording instead
    python scripts/hum_check.py --demo        # a made-up hum, to see what it says

The app only reduces tones that hold their pitch and level
(docs/experiments/2026-12-25_00-20_noise_bands_and_delay.md). The dB ranges are rough: nothing has
been measured at the ears here, and the microphone is not where the ears are.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.listen.tones import find_tones

SAMPLE_RATE = 48_000
PARTS = 4  # a tone is steady if every part of the recording has it
SAME_HZ = 1.0  # how far a steady tone's pitch may differ between parts
LEVEL_RANGE_DB = 6.0
# Up to this pitch, how much quieter a tone may get at the ears: (Hz, low dB, high dB).
# From simulated ears with the head 2 cm off (2026-12-23_05-05_simulated_ears.md), worst tenth of rooms
# to median, cut down where few hardware runs reached the median. Below 90 Hz the speakers are weak.
EXPECTED = ((90.0, 0.0, 6.0), (130.0, 3.0, 10.0), (400.0, 6.0, 15.0), (700.0, 3.0, 12.0), (1000.0, 0.0, 10.0))
SILENT = 1e-6
BAND_HZ = 100.0  # the ear's critical band at low pitches
LIVE_TONES = 5  # the most a live run takes


@dataclass
class Tone:
    frequency_hz: float
    amplitude: float  # of full scale
    steady: bool

    @property
    def expected_db(self) -> tuple[float, float]:
        if not self.steady:
            return 0.0, 0.0
        return next((low, high) for top, low, high in EXPECTED if self.frequency_hz <= top)


@dataclass
class Result:
    tones: list[Tone]
    share: float  # of the sound, as ears weigh it, that is in the steady tones
    overall_db: tuple[float, float]  # how much quieter all of it might get


def check(samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> Result:
    """The tones in a recording of at least a few seconds, and what reducing the steady ones would do."""
    samples = np.asarray(samples, dtype=float)
    if samples.size < PARTS * sample_rate or np.abs(samples).max() < SILENT:
        raise ValueError("Nothing was heard. Give this Terminal access to the microphone and listen for longer.")
    tones = _tones(np.array_split(samples, PARTS), sample_rate)
    total = _weighted_power(samples, sample_rate)
    steady = [(tone, a_weight(tone.frequency_hz) * tone.amplitude**2 / 2.0) for tone in tones if tone.steady]
    share = min(1.0, sum(power for _, power in steady) / total)
    scale = share * total / max(sum(power for _, power in steady), 1e-30)  # tones never exceed the whole
    overall = []
    for end in (0, 1):
        gone = sum(power * scale * (1.0 - 10.0 ** (-tone.expected_db[end] / 10.0)) for tone, power in steady)
        overall.append(float(10.0 * np.log10(total / max(total - gone, total * 1e-3))))
    return Result(tones, float(share), (overall[0], overall[1]))


def _tones(parts: list[np.ndarray], sample_rate: int) -> list[Tone]:
    """Tones found in most parts, the loudest first."""
    seen: list[list[dict]] = []  # one list per tone: what each part that has it found
    for part in parts:
        for found in find_tones(part, sample_rate, max_tones=8):
            same = next((t for t in seen if abs(t[-1]["frequency_hz"] - found["frequency_hz"]) <= SAME_HZ), None)
            if same is None:
                seen.append([found])
            else:
                same.append(found)
    tones = []
    for readings in seen:
        if len(readings) < PARTS - 1:
            continue  # a passing sound
        pitch = [r["frequency_hz"] for r in readings]
        level = [r["magnitude_dbfs"] for r in readings]
        steady = (len(readings) == PARTS and max(pitch) - min(pitch) <= SAME_HZ
                  and max(level) - min(level) <= LEVEL_RANGE_DB)
        amplitude = float(np.sqrt(np.mean(10.0 ** (np.array(level) / 10.0))))
        tones.append(Tone(float(np.median(pitch)), amplitude, steady))
    return sorted(tones, key=lambda tone: -tone.amplitude)


def stands_out_db(samples: np.ndarray, pitch: float, sample_rate: int = SAMPLE_RATE) -> float:
    """A tone's level over what the noise in its critical band would mask; below 0 it is hardly heard.

    After ISO/TS 20065, simplified: the noise is the median of the spectrum near the tone.
    """
    window = np.hanning(samples.size)
    power = np.abs(np.fft.rfft(samples * window)) ** 2 * 2 / np.sum(window**2) / samples.size
    hz = np.fft.rfftfreq(samples.size, 1 / sample_rate)
    off = np.abs(hz - pitch)
    tone = power[off <= 1.0].sum()
    noise = np.median(power[(off > 2.0) & (off <= BAND_HZ / 2)]) / np.log(2) * BAND_HZ * samples.size / sample_rate
    return float(10 * np.log10(tone / max(noise, 1e-30)) + 2.0)


def a_weight(hz):
    """How much ears make of a pitch, as a factor on power (the A curve)."""
    f2 = np.square(np.asarray(hz, dtype=float))
    gain = 12194.0**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194.0**2))
    return np.square(gain * 10.0 ** (2.0 / 20.0))


def _weighted_power(samples: np.ndarray, sample_rate: int) -> float:
    spectrum = np.abs(np.fft.rfft(samples - samples.mean())) ** 2 * 2.0 / samples.size**2
    return float(np.sum(spectrum * a_weight(np.fft.rfftfreq(samples.size, 1.0 / sample_rate))))


def in_words(result: Result) -> str:
    steady = [t for t in result.tones if t.steady]
    low, high = result.overall_db
    if not steady:
        lines = ["No steady hum was found, so the app has nothing to work on here."]
    elif high < 2.0:
        lines = ["There is a steady tone, but it is so small a part of the sound that you would hardly notice it go."]
    elif low >= 3.0:
        lines = ["Yes: there is a hum here worth trying the app on."]
    else:
        lines = ["Maybe: the app could take the hum down, but much of the sound would stay."]
    if steady:
        lines += ["", "Steady tones it could reduce, loudest first (rough quieting at your ears):"]
        lines += [f"  {t.frequency_hz:.0f} Hz: {t.expected_db[0]:.0f} to {t.expected_db[1]:.0f} dB" for t in steady]
        lines += [f"Those tones are about {result.share:.0%} of the sound as ears weigh it.",
                  "With all of them reduced, everything together would be "
                  + (f"about {low:.0f} to {high:.0f} dB" if high >= 1.0 else "less than 1 dB")
                  + " quieter. For scale, 10 dB sounds half as loud.",
                  "A live run works on the loudest tone only"
                  + (f". For these {min(len(steady), LIVE_TONES)}, add --max-tones {min(len(steady), LIVE_TONES)}."
                     if len(steady) > 1 else ".")]
    unsteady = [t for t in result.tones if not t.steady]
    if unsteady:
        lines += ["", "Tones that come and go or wander, which it cannot hold: "
                      + ", ".join(f"{t.frequency_hz:.0f} Hz" for t in unsteady) + "."]
    lines += ["", "It cannot touch rushing or hissing (fans, air vents, traffic), speech, music or sudden sounds.",
              "These are estimates from listening only. A run with the phone at your ears measures the real figure."]
    return "\n".join(lines)


def demo(seconds: float = 20.0) -> np.ndarray:
    """A made-up hum at 100 and 200 Hz under a hiss."""
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    hiss = 0.0005 * np.random.default_rng(1).standard_normal(t.size)
    return 0.01 * np.sin(2 * np.pi * 100.0 * t) + 0.004 * np.sin(2 * np.pi * 200.0 * t) + hiss


def record(seconds: float) -> np.ndarray:
    import sounddevice as sd  # only here, so that a recording can be checked without PortAudio

    from noise_cancelling.play.devices import resolve_input_device

    print(f"Listening for {seconds:.0f} seconds. Nothing is played. Leave things as they usually are, "
          "and do not talk.", flush=True)
    heard = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                   device=resolve_input_device("MacBook"), blocking=True)
    return heard[:, 0]


def read(path: Path) -> tuple[np.ndarray, int]:
    """A WAV file's first channel, with full scale as 1."""
    rate, data = wavfile.read(path)
    full = np.iinfo(data.dtype).max if np.issubdtype(data.dtype, np.integer) else 1.0
    data = data if data.ndim == 1 else data[:, 0]
    return data.astype(float) / full, rate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, default=20.0)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--wav", type=Path, help="check this recording instead of listening")
    source.add_argument("--demo", action="store_true", help="check a made-up hum")
    args = parser.parse_args(argv)
    try:
        if args.wav:
            samples, rate = read(args.wav)
        elif args.demo:
            samples, rate = demo(args.seconds), SAMPLE_RATE
        else:
            samples, rate = record(args.seconds), SAMPLE_RATE
        print(in_words(check(samples, rate)), flush=True)
    except (ValueError, OSError, RuntimeError, SystemExit) as problem:
        print(f"Could not check: {problem}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
