"""Compare saved and fresh starts on a made-up Mac. Start at `main`.

    ./.venv/bin/python -m noise_cancelling.simulate_saved_start

The live controller hears rendered samples. No audio devices are opened.
"""

from __future__ import annotations

import cmath
from pathlib import Path
from tempfile import TemporaryDirectory

from noise_cancelling import ear_session
from noise_cancelling.always_on import made_up_mac
from noise_cancelling.always_on.decide import Context
from noise_cancelling.always_on.live import SLOTS, Live
from noise_cancelling.always_on.made_up_mac import MadeUpRig
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.always_on.rehearse_live import EARS_DIFFER, MODEL, at_ears_db
from noise_cancelling.always_on.saved import Store
from noise_cancelling.always_on.tune import Tuning
from noise_cancelling.play.mac_audio import SAMPLE_RATE

HZ = 100.0
DELAY_SAMPLES = 45_120  # 0.94 s, from the real-Mac startup notes


def run(folder: Path, size_factor: float | None) -> dict:
    """Run one start, returning the first threshold crossing and test decisions."""
    rig = MadeUpRig({HZ: 0.004, 49.0: 0.0008}, slots=SLOTS, seconds=100)
    live = Live(rig, ear_session.parse_args([]), MODEL, say=lambda words: None)
    live.delay_sec = DELAY_SAMPLES / SAMPLE_RATE
    if size_factor is not None:
        turn = -2j * cmath.pi * HZ / SAMPLE_RATE
        paths = [-1j * gain * cmath.exp(turn * late) for gain, late in made_up_mac.WAYS]
        both = sum(paths)
        split = (paths[0] / both, paths[1] / both)
        knob = predicted_knob(MODEL, HZ) * EARS_DIFFER
        store = Store(folder / f"settings-{size_factor}.json", "desk", MODEL)
        store.put(HZ, (knob, knob), split, abs(both) * size_factor)
        live.known = store.speakers_at
        Tuning(live.app, store)
    crossings, stable, db = {6: None, 10: None}, 0, 0.0
    while rig.mac.heard_samples / SAMPLE_RATE < 40:
        live.step(Context())
        db = at_ears_db(live, HZ)
        now = rig.mac.heard_samples / SAMPLE_RATE
        for threshold in crossings:
            if db <= -threshold and crossings[threshold] is None:
                crossings[threshold] = round(now, 2)
        if db <= -10:
            stable += 1
        else:
            stable = 0
        if stable >= 4 or live.stopped:
            break
    return {"first_below_6_s": crossings[6], "first_below_10_s": crossings[10],
            "end_s": round(now, 2), "end_db": round(db, 2),
            "decisions": [e["kind"] for e in live.history if e["kind"] in ("tested", "probe refused", "test unsure")],
            "probed": [e.get("probed", False) for e in live.history if e["kind"] == "tested"],
            "stopped": bool(live.stopped)}


def main() -> None:
    """Run all three cases with the same simulated delay."""
    made_up_mac.WAYS = ((0.8, DELAY_SAMPLES), (0.7, DELAY_SAMPLES + 60))
    with TemporaryDirectory() as folder:
        for name, factor in (("fresh", None), ("matching", 1.0), ("stale", 3.0)):
            print(name, run(Path(folder), factor), flush=True)


if __name__ == "__main__":
    main()
