"""Where is a hum now, when other sound may cover it? Start at `Hum.hear`.

The hum is one phasor at a pitch, `Re(z * exp(2j*pi*hz*t))`, kept from reading to reading. Each half second is
a reading, trusted by how little else sounds at the pitches beside it, so music and talk count for little and
their gaps for a lot. With no good reading the hum carries on at its last pitch and timing and grows less sure.
A reading far from what was expected is left out, unless the hum has plainly gone (quieter, three in a row)
or plainly moved (the same surprise for `MOVED_SEC`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

WINDOW_SEC = 0.5
BESIDE_HZ = (6.0, 8.0, 10.0, 12.0)  # where the other sound is weighed, to either side
DRIFT = 0.3   # how much of itself a hum is expected to change in a second
SURPRISE = 5.0  # standard deviations
GONE_AFTER = 3  # surprising quiet readings
MOVED_SEC = 6.0  # longer than a note or a syllable
# The pitch follows a drift this fast, but no reading moves it further than `PITCH_STEP`: a jolt is not a new pitch. At
# the real Mac's delay a slower one trailed a gliding hum by 30 to 70 degrees of timing, and more the longer it took.
PITCH_GAIN, PITCH_STEP = 0.6, 0.01
LOST, FOUND = 0.6, 0.4  # standard deviation as a share of the hum: fade out above, back in below


@dataclass
class Hum:
    hz: float
    z: complex
    variance: float
    surprised: int = 0  # readings in a row
    quiet: int = 0
    lost: bool = False

    def hear(self, noise: np.ndarray, first_sample: int, rate: int, most: float = 1.0) -> None:
        """Take in the latest sound at the microphone, the Mac's own taken off."""
        size = int(WINDOW_SEC * rate)
        for start in range(noise.size % size, noise.size, size):
            self._predict(WINDOW_SEC)
            before = self.hz
            self._correct(*reading(noise[start : start + size], first_sample + start, rate, self.hz), most)
            middle = (first_sample + start + size / 2) / rate  # the same wave, told at the new pitch
            self.z *= np.exp(2j * np.pi * (before - self.hz) * middle)
        share = np.sqrt(self.variance) / max(abs(self.z), 1e-12)
        self.lost = bool(share > (FOUND if self.lost else LOST))

    def follow_phase(self, heard: complex, others: float, seconds: float, middle: float, most: float) -> None:
        """Follow a gradual timing change without aging the estimate on rejected test readings."""
        if not self.z or not heard or abs(np.angle(heard / self.z)) > 2 * np.pi * PITCH_STEP * seconds:
            return
        self._predict(seconds)
        before, level = self.hz, abs(self.z)
        self._correct(heard, others, most)
        if abs(self.z):
            self.z *= level / abs(self.z)
        self.z *= np.exp(2j * np.pi * (before - self.hz) * middle)

    def _predict(self, seconds: float) -> None:
        self.variance += (DRIFT * abs(self.z)) ** 2 * seconds

    def _correct(self, heard: complex, others: float, most: float) -> None:
        error = heard - self.z
        total = self.variance + others
        if abs(error) ** 2 > SURPRISE**2 * total:
            self.surprised += 1
            self.quiet = self.quiet + 1 if abs(heard) < 0.5 * abs(self.z) else 0
            if self.quiet >= GONE_AFTER or self.surprised * WINDOW_SEC >= MOVED_SEC:
                self.z, self.variance, self.surprised, self.quiet = heard, others, 0, 0
            return
        self.surprised = self.quiet = 0
        gain = min(most, self.variance / total if total > 0 else 1.0)
        if abs(self.z) > 0 and abs(heard) > 0:  # a slow turn of the readings is a pitch a little off
            turn = np.angle(heard / self.z)
            by = PITCH_GAIN * gain * turn / (2 * np.pi * WINDOW_SEC)
            self.hz += float(np.clip(by, -PITCH_STEP, PITCH_STEP))
        self.z += gain * error
        self.variance *= 1.0 - gain


def follow_playing(app, tones, window, rate: int, seconds: float, gain: float) -> None:
    """Follow established tones during a full speaker test."""
    heard, start = window
    for tone in tones:
        if tone.frozen or tone.held_sec or tone.hum.lost:
            continue
        before = replace(tone.hum)
        observed, others = reading(heard, start, rate, tone.hum.hz)
        source = observed - app.path(tone.played_hz) * tone.command
        middle = (start + heard.size / 2) / rate
        tone.hum.follow_phase(source, others, seconds, middle, gain)
        if not app.path(tone.hum.hz):
            tone.hum = before
            continue
        tone.played_hz = tone.hum.hz
        app._command(tone)


def reading(sound: np.ndarray, first_sample: int, rate: int, hz: float) -> tuple[complex, float]:
    """The phasor at `hz` in a short stretch of sound, and the power of what else is around it."""
    phasors, others = readings(sound, first_sample, rate, hz, sound.size, sound.size)
    return complex(phasors[0]), float(others[0])


def readings(sound: np.ndarray, first_sample: int, rate: int, hz: float, size: int,
             hop: int) -> tuple[np.ndarray, np.ndarray]:
    """The same for each stretch of `size` samples, `hop` apart, all at once."""
    starts = np.arange(0, sound.size - size + 1, hop)
    window = np.hanning(size)
    at = np.array([hz, *(hz + side * off for off in BESIDE_HZ for side in (-1, 1))])
    basis = np.exp(-2j * np.pi * np.outer(at, np.arange(size) / rate)) * window
    turned = np.exp(-2j * np.pi * np.outer(at, (first_sample + starts) / rate))
    frames = sound[starts[:, None] + np.arange(size)]
    phasors = 2.0 * turned * (basis @ frames.T) / window.sum()
    return phasors[0], np.median(np.abs(phasors[1:]) ** 2, axis=0)
