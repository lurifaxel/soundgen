"""The live app for some minutes on a made-up Mac. Start at `rehearse`.

    python -m noise_cancelling.always_on.rehearse_live      # needs ffmpeg with flite, about 3 minutes

A hum at 100 Hz and one at 150 Hz, where the made-up Mac has a dead spot. Then music and talk over them, the
listener's keys, and at the end the Mac is moved. The ears are taken to need the profile's guess times
`EARS_DIFFER`, so the decibels show that the right things happen, not what a real room gives.
"""

from __future__ import annotations

import cmath
from collections.abc import Callable

import numpy as np
from scipy.signal import resample_poly

from noise_cancelling import ear_session
from noise_cancelling.always_on.decide import Context
from noise_cancelling.always_on.live import SLOTS, Live
from noise_cancelling.always_on.made_up_mac import WAYS, MadeUpRig
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.simulate_always_on_through import music, speech

MODEL = "MacBookPro18,3"
HUMS = {100.0: 0.01, 150.0: 0.008}
EARS_DIFFER = cmath.rect(1.2, 0.3)


def looped(sound: np.ndarray, level: float) -> Callable[[np.ndarray], np.ndarray]:
    """A sound made at 4 kHz, as `MadeUpRig.other` wants it, at `level` RMS."""
    full = resample_poly(sound, SAMPLE_RATE // 4000, 1)
    full *= level / float(np.std(full))
    return lambda samples: full[samples % full.size]


def made_up(hums: dict[float, float] | None = None, dead_hz: float | None = 150.0, say=lambda words: None) -> Live:
    rig = MadeUpRig(HUMS if hums is None else hums, slots=SLOTS, dead_hz=dead_hz)
    live = Live(rig, ear_session.parse_args([]), MODEL, say=say)
    live.delay_sec = WAYS[0][1] / SAMPLE_RATE
    return live


def at_ears_db(live: Live, hz: float) -> float:
    """The change of one hum at the made-up ears, under what is playing now."""
    tone = next((t for t in live.app.tones if abs(t.played_hz - hz) <= 1.0 and t.command), None)
    if tone is None:
        return 0.0
    now = live.rig.mac.heard_samples / SAMPLE_RATE
    command = tone.command * np.exp(2j * np.pi * (tone.played_hz - hz) * now)
    needed = predicted_knob(MODEL, hz) * EARS_DIFFER * -live.rig.hums[hz] / live.rig.path(hz)
    return float(20 * np.log10(max(abs(1.0 - command / needed), 1e-3)))


def rehearse() -> None:
    live = made_up(say=lambda words: print("   ", words))
    rig = live.rig

    def part(name: str, seconds: int, **context: bool) -> None:
        print(f"{name} ({seconds} s)")
        began = rig.mac.heard_samples
        for i in range(seconds):
            live.step(Context(**{key: value and (key == "off" or i == 0) for key, value in context.items()}))
            if live.stopped:
                break
        spent = (rig.mac.heard_samples - began) / SAMPLE_RATE
        print(f"    at the ears: 100 Hz {at_ears_db(live, 100.0):+.0f} dB, 150 Hz {at_ears_db(live, 150.0):+.0f} dB"
              f"   ({spent:.0f} s of sound)")

    part("the hums alone", 40)
    part("you say it got quieter", 10, quieter=True)
    rig.other = looped(music(60, 1), 0.03)
    part("music", 40)
    rig.other = looped(speech(60, 2), 0.03)
    part("talk", 40)
    rig.other = lambda samples: np.zeros(samples.size)
    part("switched off", 5, off=True)
    part("on again", 10)
    rig.moved = (1.8, 92)
    part("the Mac is moved", 40)


if __name__ == "__main__":
    rehearse()
