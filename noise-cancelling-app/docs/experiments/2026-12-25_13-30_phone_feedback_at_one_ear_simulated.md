# Experiment: phone at one ear corrects the aim while cancelling (simulated)

## Status
- `done`. Simulation only.
- Start time: 2026-12-25:13-30 UTC
- End time: 2026-12-25:13-38 UTC (note written afterwards)

## Purpose
The MacBook microphone's reading of the noise drifted against the ear's today. Does the phone, kept at one
ear, win that back?

## Hypothesis
With the Mac hearing 30% less than when calibrated, feedback from the phone gains 3 dB or more at that ear.
The earlier [fine-tuning study](2026-12-24_22-05_fine_tuning_at_the_ear.md) gained about 1 dB, but it visited
once and assumed the noise at the Mac kept its ratio to the ears.

## Control
The same room with the Mac microphone alone.

## Variable
Drift (none, 30% down at once, over a minute); pitch 100, 200, 400 Hz; reading delay 0, 0.5, 2 s.

## Primary Metric
Median dB quieter at each ear over the second of two minutes, 100 rooms.

## Stop Condition
Under 3 dB gain: stop.

## Setup
`simulate_finetune`'s rooms and `tune_ear` (level only, so the phone's clock does not matter), phone 2 cm
off the ear, correcting only while it hears more than -10 dB of the noise, delay 0.5 s.

## Run Command
`python -m noise_cancelling.simulate_ear_feedback`

## Results
Left (the phone's) / right:

| Case | Mac alone | With the phone |
| --- | --- | --- |
| 100 Hz, 30% at once | 8.3 / 8.0 | 9.5 / 7.7 |
| 200 Hz, no drift | 15.4 / 14.5 | 15.5 / 14.3 |
| 200 Hz, 30% at once | 9.4 / 9.1 | 14.8 / 9.6 |
| 200 Hz, 30% over a minute | 9.4 / 9.2 | 13.0 / 8.9 |
| 400 Hz, 30% at once | 7.9 / 8.4 | 12.4 / 8.2 |

A delay of 0 or 2 s changes the gain by under 1 dB. The other ear gains nothing and is over 1 dB worse in
14 to 27% of rooms.

## Decision
- `iterate`

## Conclusion
It holds up at 200 and 400 Hz for the ear with the phone only, and little at 100 Hz. The readings are
simulated as faster and cleaner than the real phone's may be.

## Next Step
The phone at a fixed spot, for both ears.
