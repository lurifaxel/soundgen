# Softer sweeps, one command, and a rehearsal at real levels

Simulated only. Follows `2026-12-27_18-32_predicting_the_waveform_at_two_ears.md`. Written after the runs.

**Question:** how soft and short can `predict_ears.py`'s sweeps be and still measure the ears, at the levels of the
real runs?

## Levels, from today's runs (volume 70)

Read from the phone takes and Mac readings of the runs of `2026-12-27_14-52_*` and `..._18-05_first_real_*`, both
with `machine-hum-120Hz.wav` played by the other Mac at volume 60: the hum is about 0.0035 rms at the MacBook
microphone, which hears its speakers at about a tenth of what they are given; under the hum the room is about a
quarter of it at the phone. The Mac's own floor was not recorded and is taken as 8% of the hum. The desk
(`simulate_predict_ears.py`) now uses these: speakers 8 times weaker than before.

No real level of the fridge loop was logged, so it is played at the machine hum's.

## Sweeps

Softer above 400 Hz (6 dB an octave) and eased in and out, in all rows. 6 recordings for the first rows: the fridge,
freezer, machine and transformer loops, 451164 and 616829.

| Sweep, level, quiet part | Result |
|---|---|
| 4 s, 0.05, 6 s | fridge loop fine (3.3/3.9 dB), 5 of 6 others louder at one ear, up to -2.3 dB |
| 8 s, 0.05, 12 s | as with the true paths |
| 8 s, 0.035, 12 s | 2 louder at one ear |
| **6 s, 0.07, 12 s** | as with the true paths, within 0.7 dB at each ear |

On all 30 recordings, 6 s at 0.07 against 8 s at 0.1: mean 1.73 and 1.76 dB, no ear louder in either, 2 and 3 stopped
by the guard. With head 4 cm, echo and delay changed: 1.52 and 1.49. So the softer one is used.

The tilt and level were tuned with the phone floor and Mac floor above; a noisier room may need more.

## Result with the fridge loop (`sounds/fridge-hum-195Hz.wav`)

- `python -m noise_cancelling.simulate_predict_ears sounds/fridge-hum-195Hz.wav`: left 3.6, right 3.9 dB; changed 3.3
  and 3.6.
- The whole session (`tests/test_predict_ears.py`), with the fridge starting 8 s late: waits, calibrates, 3.4 to 5.1
  dB at the ears, no stop. A fridge that stopped during a measurement was measured again.

At real levels the average over 30 fridges is 1.73 dB, less than the 2.35 reported with the stronger speakers; the
tone follower's 1.56 is from a simpler, kinder desk, so which is better on real fridges is open.

## What changed

One command (`python scripts/predict_ears.py`) starts the phone's page and waits for the phone; it waits for a
steady tone before measuring; an ear is measured again if the noise stopped, the phone did not record, or (both
ears) the sound stalled.

## Next step

The real try, with `c` to measure at an ear.
