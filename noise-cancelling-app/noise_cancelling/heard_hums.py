"""Would a person hear a recorded hum get quieter, and what would a wall in between change? Start at `heard`.

    python -m noise_cancelling.heard_hums recordings/*.mp3 --json heard.json   # pip install mosqito

The steady and drifting tones from 90 to 450 Hz are taken down 10 dB (`score_hums.without_tones`, so it is
what cancelling could do, not what ear mode does today), and three things are compared before and after: the
hum hunter's verdict, loudness (ISO 532-1, the sound taken to be 35 dB(A)) and how far the loudest tone stands
out of the noise around it. "wall" repeats this with 6 dB more taken off per octave above 100 Hz, a crude wall
that adds no noise of its own.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from noise_cancelling import score_hums
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.hunt.hums import TAKEN_DOWN_DB, judge
from noise_cancelling.listen.hum_check import check
from noise_cancelling.simulate_home_hums import RATE as LOUD_RATE
from noise_cancelling.simulate_home_hums import SCALE_DBA, dba, sones, stands_out_db

RATE = desk.RATE


def through_wall(noise: np.ndarray) -> np.ndarray:
    """A wall's mass law: 6 dB more is lost per octave above 100 Hz."""
    hz = np.fft.rfftfreq(noise.size, 1.0 / RATE)
    return np.fft.irfft(np.fft.rfft(noise) * np.minimum(1.0, 100.0 / np.maximum(hz, 1.0)), noise.size)


def compare(noise: np.ndarray) -> dict:
    """The verdict over the whole sound, and seconds 10 to 18 before and after for the ear's measures."""
    window = 8 * RATE
    verdicts = [judge(noise[i : i + window].astype(np.float32), RATE).get("quieter_db", 0.0)
                for i in range(0, noise.size - window + 1, window)]
    noise = noise - noise.mean()
    left = score_hums.without_tones(noise, *score_hums.CEILINGS["low5"])
    after = noise - (1.0 - 10.0 ** (-TAKEN_DOWN_DB / 20.0)) * (noise - left)
    part = slice(10 * RATE, 18 * RATE)
    found = {"verdict_db": float(np.median(verdicts)), "lessloud": 0.0, "tone_hz": 0.0,
             "tone_before_db": None, "tone_after_db": None,
             "low5_db": desk.scores(noise[RATE:-RATE], left[RATE:-RATE], 100.0)["whole_a"]}
    if np.abs(noise[part]).max() < 1e-5:
        return found
    b, a = (resample_poly(x[part], LOUD_RATE // RATE, 1) for x in (noise, after))
    gain = 10.0 ** ((SCALE_DBA - dba(b)) / 20.0)
    b, a = b * gain, a * gain
    loud = sones(b)
    if loud is None:
        raise SystemExit("pip install mosqito")
    found["lessloud"] = 1.0 - sones(a) / max(loud, 1e-6)
    tones = [t.frequency_hz for t in check(noise[part], RATE).tones if t.steady and 88 <= t.frequency_hz <= 455]
    if tones:
        before, hz = max((stands_out_db(b, hz), hz) for hz in tones[:5])
        found |= {"tone_hz": hz, "tone_before_db": before, "tone_after_db": stands_out_db(a, hz)}
    return found


def heard(path: Path) -> dict:
    noise = desk.load(path)
    noise = np.resize(noise, max(30 * RATE, min(noise.size, 40 * RATE)))
    return {"recording": path.stem, "as_is": compare(noise), "wall": compare(through_wall(noise))}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(heard, args.recordings))
    for where in ("as_is", "wall"):
        found = [row[where] for row in rows]
        standing = [f for f in found if (f["tone_before_db"] or -99) >= 6.0]
        print(f"{where}: {len(rows)} recordings; verdict partly or better {sum(f['verdict_db'] >= 1 for f in found)}, "
              f"clearly {sum(f['verdict_db'] >= 3 for f in found)}; a tone stands 6 dB out in {len(standing)}, "
              f"{sum(f['verdict_db'] < 1 for f in standing)} of them told no")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
