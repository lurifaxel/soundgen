# Experiment: quick mode for a new low hum, with the phone near one ear (simulated)

## Status
- `done`. Simulation only.
- Start time: 2026-12-25:00-12 UTC
- End time: 2026-12-25:00-25 UTC

## Purpose
The person's suggestion: keep one saved speaker calibration, leave the phone about 10 cm from one ear as a
live microphone, and cancel a hum that was never measured. Is that worth a milestone?

## Hypothesis
At 100 to 300 Hz the noise changes little over 10 cm, so both ears get at least 6 dB.

## Control
A full calibration with the new noise measured at both ears.

## Variable
Aim at the phone only ("silence the phone"), or use the saved speaker paths to the ears and take the noise
there to be what the phone hears ("aim at the ears").

## Primary Metric
dB at each ear, median and worst tenth of 300 rooms.

## Stop Condition
One run.

## Setup
The simulated desk and head of `simulate_ears.py`, the phone 7 cm out and 7 cm forward of the left ear.
Speakers able to play 15 dB louder than the noise. Commit `66c0f66` or later.

## Run Command
`python -m noise_cancelling.simulate_quick_mode`

## Results
Head moved 2 cm since the calibration, phone 1 cm off its spot, saved speaker paths off by 5%. "Aim at the
ears", median dB, left (near the phone) and right:

| Hum | Near ear | Far ear | Far ear made louder in | Full calibration |
| --- | --- | --- | --- | --- |
| 100 Hz | 12 | 8 | 3% of rooms | 16 / 14 |
| 150 Hz | 16 | 7 | 15% | 19 / 20 |
| 200 Hz | 13 | 2 | 36% | 19 / 17 |
| 300 Hz | 12 | 1 | 46% | 19 / 18 |

Worst tenth of rooms: near ear 2 to 6 dB, far ear -7 to 2 dB. With the head moved 5 cm and paths off by
10% the medians fall about 1 dB.

Not modelled: the two clocks, the follower, more than one tone, and whether the MacBook speakers can play
loud enough at 100 Hz (tonight's readings say they are weak there).

## Decision
- `promote`: worth a milestone, stated as 6 dB at both ears up to about 150 Hz, or one ear only up to 300 Hz.

## Conclusion
The hypothesis holds only up to about 150 Hz. The phone on one side says little about the other ear.

## Next Step
After milestone 1, try it on hardware by reusing a calibration (`--reuse`) with a 100 to 150 Hz tone.
