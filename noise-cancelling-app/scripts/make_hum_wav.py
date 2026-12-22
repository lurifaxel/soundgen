"""Write the test noise used in the experiments: a 100 Hz hum with harmonics over quiet hiss."""

import sys

import numpy as np
from scipy.io import wavfile

rate = 44_100
n = np.arange(rate * 10)  # ten seconds, a whole number of cycles of every harmonic, so it loops
rng = np.random.default_rng(7)
hum = sum(a * np.sin(2 * np.pi * f * n / rate + f) for f, a in
          [(100, 1.0), (200, 0.7), (300, 0.5), (400, 0.35), (500, 0.25)])
spectrum = np.fft.rfft(rng.normal(size=n.size))
frequency = np.fft.rfftfreq(n.size, 1 / rate)
spectrum[(frequency < 50) | (frequency > 2000)] = 0
hiss = np.fft.irfft(spectrum, n.size)
signal = hum + hiss * (0.12 / hiss.std())
wavfile.write(sys.argv[1] if len(sys.argv) > 1 else "hum.wav", rate,
              (signal / np.abs(signal).max() * 0.9).astype(np.float32))
