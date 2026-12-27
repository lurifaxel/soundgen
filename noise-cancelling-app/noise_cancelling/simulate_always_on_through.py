"""Does a hum stay quiet while music plays or someone talks over it? Start at `main`.

    python -m noise_cancelling.simulate_always_on_through recordings/*/*.mp3   # needs ffmpeg with flite

Each recorded home hum with a low steady tone plays for 90 s at the made-up MacBook microphone: 30 s alone, then
with speech (`flite` voices) or made-up music mixed in. `always_on/decide.py` follows it. The ears are taken to
need the profile's guess times `EARS_DIFFER`, about 10 dB of quieting when all is well, and each second the
command is held against the hum itself, without the other sound.

"plain" is the same app reading each second afresh instead of `always_on/follow.py`. "Mac's music, taken off" is
the app being given the music it plays itself, known to within -20 dB.
"""

from __future__ import annotations

import argparse
import cmath
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.always_on import follow
from noise_cancelling.always_on.decide import TRUSTED, AlwaysOn, Context
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.simulate_always_on import low_tones

RATE = 4000
ALONE_SEC, SECONDS, STOPS_AT = 30, 90, 60
PATH = cmath.rect(0.8, 1.9)
EARS_DIFFER = cmath.rect(1.2, 0.3)
LEVELS_DB = (0.0, 10.0, 20.0)  # of the other sound against the whole hum recording
TAKEN_OFF_DB = -20.0
TALK = ("So I was thinking we could move the meeting to Thursday, if that works for you. "
        "The numbers came in late, and nobody has had a chance to read them properly. "
        "Could you send me the draft when you get home? I will look at it over dinner. ")


def speech(seconds: int, seed: int) -> np.ndarray:
    voice = ("slt", "rms", "awb", "kal16")[seed % 4]
    with tempfile.TemporaryDirectory() as folder:
        text = Path(folder) / "talk.txt"
        text.write_text(TALK * 3)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"flite=textfile={text}:voice={voice}",
                              "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
    return np.resize(np.roll(np.frombuffer(raw, np.float32).astype(float), seed * 7919), seconds * RATE)


def music(seconds: int, seed: int) -> np.ndarray:
    """A bass line, a melody and held chords of 2 to 8 s, each note with overtones."""
    rng = np.random.default_rng((5, seed))
    sound = np.zeros(seconds * RATE)
    voices = ((36, 52, 0.25, 2.0, 1.0, 1), (55, 79, 0.2, 1.0, 0.6, 1), (48, 64, 2.0, 8.0, 0.3, 3))
    for low, high, short, long, loud, notes in voices:
        at = 0
        while at < sound.size:
            size = min(int(rng.uniform(short, long) * RATE), sound.size - at)
            times = np.arange(size) / RATE
            fade = np.minimum(1.0, np.minimum(times, times[::-1]) / 0.02)
            for key in rng.integers(low, high, notes):
                pitch = 440.0 * 2.0 ** ((key - 69) / 12)
                for n in (1, 2, 3, 4):
                    if n * pitch < 0.45 * RATE:
                        wave = np.cos(2 * np.pi * n * pitch * times + rng.uniform(0, 2 * np.pi))
                        sound[at : at + size] += loud / n * fade * wave
            at += size
    return sound


def phasor(sound: np.ndarray, second: int, hz: float) -> complex:
    times = second + np.arange(RATE) / RATE
    window = np.hanning(RATE)
    part = sound[second * RATE : (second + 1) * RATE]
    return complex(2.0 * np.sum(part * window * np.exp(-2j * np.pi * hz * times)) / window.sum())


def run(hum: np.ndarray, other: np.ndarray, known: np.ndarray | None = None) -> list[dict[float, complex]]:
    """The app over `hum + other`: for each second, what it was playing then, as heard at the microphone."""
    app = AlwaysOn(path=lambda hz: PATH, largest=1e9, strength=TRUSTED, rate=RATE)
    commands, playing = {}, []
    for second in range(hum.size // RATE):
        part = slice(second * RATE, (second + 1) * RATE)
        times = second + np.arange(RATE) / RATE
        own = sum((np.real(PATH * c * np.exp(2j * np.pi * hz * times)) for hz, c in commands.items()), np.zeros(RATE))
        playing.append({hz: c * PATH for hz, c in commands.items()})
        commands = app.step(hum[part] + other[part] + own, Context(mac_sound=None if known is None else known[part]))
    return playing


def left(hum: np.ndarray, second: int, hz: float, anti: complex) -> float:
    """The power left at the ears of the hum's tone at `hz`, as a factor."""
    true = phasor(hum, second, hz)
    estimated = -anti / predicted_knob("stand-in", hz)
    return float(abs(true - estimated / EARS_DIFFER) ** 2 / max(abs(true) ** 2, 1e-20))


def near(commands: dict[float, complex], hz: float) -> tuple[float, complex] | None:
    found = min(commands, key=lambda f: abs(f - hz), default=None)
    return None if found is None or abs(found - hz) > 1.0 else (found, commands[found])


def followed(hum: np.ndarray, playing: list, tones: list[float], seconds: range) -> np.ndarray:
    """For each tone and second, the power left; 1 when nothing was played."""
    rows = []
    for second in seconds:
        for tone in tones:
            match = near(playing[second], tone)
            rows.append(1.0 if match is None else left(hum, second, *match))
    return np.array(rows)


def chased(playing: list, real: list[float]) -> int:
    """Pitches played that are not in the hum."""
    played = {round(hz) for commands in playing for hz, c in commands.items() if abs(c) > 0}
    return sum(all(abs(hz - tone) > 1.5 for tone in real) for hz in played)


def one(job: tuple[int, Path, list[float]]) -> dict | None:
    number, path, pitches = job
    hum = np.resize(resample_poly(desk.load(path), 1, desk.RATE // RATE), SECONDS * RATE)
    hum *= 0.01 / max(float(np.std(hum)), 1e-12)
    silent = np.zeros(hum.size)
    alone = run(hum, silent)
    held = [t for t in pitches if near(alone[ALONE_SEC - 1], t)]
    found = {"held": len(held), "tones": len(pitches), "cases": {}}
    if not held:
        return found
    mixed = range(ALONE_SEC, SECONDS)
    real = pitches + [t["frequency_hz"] for t in find_tones(hum, RATE, max_tones=20, low_hz=80, high_hz=170,
                                                            min_prominence_db=10)]
    found["alone"] = followed(hum, alone, held, mixed)
    for kind, make in (("speech", speech), ("music", music)):
        other = make(SECONDS, number)
        other[: ALONE_SEC * RATE] = 0.0
        other *= 0.01 / max(float(np.std(other[ALONE_SEC * RATE :])), 1e-12)
        for level in LEVELS_DB:
            loud = other * 10.0 ** (level / 20.0)
            ways = {f"{kind} {level:+.0f} dB": run(hum, loud)}
            if kind == "music":
                noisy = loud * (1.0 - 10.0 ** (TAKEN_OFF_DB / 20.0))
                ways[f"Mac's music, taken off {level:+.0f} dB"] = run(hum, loud, noisy)
            keep, follow.Hum.hear = follow.Hum.hear, plain
            ways[f"plain, {kind} {level:+.0f} dB"] = run(hum, loud)
            follow.Hum.hear = keep
            for name, playing in ways.items():
                found["cases"][name] = (followed(hum, playing, held, mixed), chased(playing, real))
    stopping = hum.copy()
    stopping[STOPS_AT * RATE :] *= 0.01
    playing = run(stopping, other * 10.0 ** (10.0 / 20.0))
    size = [[abs(match[1]) if (match := near(playing[s], t)) else 0.0 for s in range(SECONDS)] for t in held]
    found["after_stop"] = [sum(now > 0.3 * row[STOPS_AT - 1] for now in row[STOPS_AT:])
                           for row in size if row[STOPS_AT - 1] > 0]
    return found


def plain(self: follow.Hum, noise: np.ndarray, first_sample: int, rate: int, most: float = 1.0) -> None:
    """In place of `Hum.hear`: the latest second's reading, whatever else is in it."""
    self.z = follow.reading(noise, first_sample, rate, self.hz)[0]


def table(rows: list[dict]) -> str:
    lines = [f"  {'':34}{'dB':>6}{'3 dB quieter':>14}{'1 dB louder':>13}{'3 dB louder':>13}{'notes chased':>14}"]
    names = ["alone", *rows[0]["cases"]]
    for name in names:
        power = np.concatenate([r["alone"] if name == "alone" else r["cases"][name][0] for r in rows])
        notes = 0 if name == "alone" else sum(r["cases"][name][1] for r in rows)
        db = 10 * np.log10(np.maximum(power, 1e-6))
        lines.append(f"  {name:34}{10 * np.log10(np.mean(np.minimum(power, 4.0))):6.1f}{np.mean(db <= -3):>14.0%}"
                     f"{np.mean(db >= 1):>13.0%}{np.mean(db >= 3):>13.0%}{notes:>14d}")
    return "\n".join(lines)


def no_hum(seed: int) -> tuple[str, int]:
    """Pitches taken in three minutes of speech or music with only a faint room noise."""
    kind, make = (("speech", speech), ("music", music))[seed % 2]
    other = make(180, seed)
    other *= 0.01 / float(np.std(other))
    floor = 2e-4 * np.random.default_rng(seed).standard_normal(other.size)
    return kind, chased(run(floor, other), [])


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        tones = list(pool.map(low_tones, args.recordings))
        jobs = [(i, path, [hz for hz, _ in t]) for i, (path, t) in enumerate(zip(args.recordings, tones, strict=True))
                if t]
        found = list(pool.map(one, jobs))
        nothing = list(pool.map(no_hum, range(40)))
    rows = [r for r in found if r["held"]]
    print(f"{len(jobs)} recordings with a low steady tone; the app had taken one after {ALONE_SEC} s alone in "
          f"{len(rows)} ({sum(r['held'] for r in rows)} of {sum(r['tones'] for r in found)} tones)")
    print(f"the {SECONDS - ALONE_SEC} s after, at the tones held\n{table(rows)}")
    stops = np.array([s for r in rows for s in r["after_stop"]])
    print(f"hum stops under music +10 dB: still played {np.median(stops):.0f} s later (median), "
          f"{np.mean(stops <= 3):.0%} gone within 3 s, worst {stops.max()} s of {SECONDS - STOPS_AT}")
    for kind in ("speech", "music"):
        takes = [n for k, n in nothing if k == kind]
        print(f"no hum, {kind}: {sum(takes)} pitches taken in {3 * len(takes)} minutes, "
              f"in {sum(n > 0 for n in takes)} of {len(takes)} runs")


if __name__ == "__main__":
    main()
