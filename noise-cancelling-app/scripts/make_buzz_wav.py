"""Write `sounds/buzz-150Hz.wav`, a noise that ear mode can make clearly quieter: nearly all of it steady tones.

150, 300 and 450 Hz over a faint hiss. Higher than the 100 Hz of `make_hum_wav.py`, which laptop speakers play
weakly. The recorded hums in `sounds/` are mostly wandering sound, so they can lose only about 4 dB(A).
"""

import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

RATE = 48_000
TONES = ((150, 1.0), (300, 0.5), (450, 0.3))  # Hz, amplitude
HISS = 0.02  # rms, against the loudest tone's amplitude

n = np.arange(RATE * 10)  # a whole number of cycles of every tone, so it loops
buzz = sum(a * np.sin(2 * np.pi * f * n / RATE + f) for f, a in TONES)
spectrum = np.fft.rfft(np.random.default_rng(7).normal(size=n.size))
hz = np.fft.rfftfreq(n.size, 1 / RATE)
spectrum[(hz < 90) | (hz > 2000)] = 0
hiss = np.fft.irfft(spectrum, n.size)
signal = buzz + hiss * (HISS / hiss.std())
out = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "sounds" / "buzz-150Hz.wav"
wavfile.write(out, RATE, (signal / np.abs(signal).max() * 0.3 * 32767).astype(np.int16))  # as loud as the tone played
