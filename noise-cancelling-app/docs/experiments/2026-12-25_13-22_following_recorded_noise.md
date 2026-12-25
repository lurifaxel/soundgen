# Experiment: would another way of following the noise cancel more?

## Status
- `done`. Offline, on saved recordings; nothing was played or recorded.
- Date: 2026-12-25, about 13:22 UTC

## Purpose
The run of 11:09 got 11 and 10 dB at the ears where 20 or more was forecast. See how much of that the
following of the noise costs, and whether a change to the follower would help.

## Hypothesis
If the follower predicts the noise better (longer or shorter reading, averaging, a fitted linear
predictor), the miss a second ahead falls, because the app now assumes a steady pitch from the last reading.

## Control
The same recorded noise: the stretches of saved runs with nothing played, and the two 60 s recordings in
`runs/reference_sounds`.

## Variable
The predictor; then the settings of the real `EarFollower`.

## Primary Metric
Median miss as a share of the noise level, 0.3, 0.6 and 1.2 s ahead; dB with the follower in the loop.

## Setup
MacBook microphone only, 48 kHz. Speaker paths taken as exact. The microphone stands in for the ear.

## Run Command
`./.venv/bin/python -m noise_cancelling.follow_recorded` (add `--window`, `--step`, `--drift-gain` to try others).

## Results
The app's predictor, miss at 0.3 / 0.6 / 1.2 s ahead, beside the broadband level next to the tone:

| Noise | Miss (%) | Broadband (%) |
| --- | --- | --- |
| 100 Hz hum, run 22:05 on 24th | 9 / 10 / 11 | 11 |
| 100 Hz, bathroom | 9 / 9 / 9 | 10 |
| 100 Hz, hum of unknown origin | 9 / 10 / 10 | 11 |
| 47 Hz, same recording, faint | 56 / 50 / 55 | 32 |
| 100 Hz, fan | 15 / 13 / 15 | 21 |
| 42 Hz, fan | 10 / 12 / 12 | 11 |
| 200 and 800 Hz, own tones | 3 to 6 | 9 |
| 400 Hz, five runs | 5 to 19 | 8 to 14 |

- Averaging 2, 4 or 8 readings, windows of 0.1, 0.2 and 0.4 s, and no smoothing: mostly within 2 points of
  the app, or worse. Linear predictors and a fixed pitch are far worse when the pitch wanders. Only the faint
  47 Hz tone preferred them.
- The real follower on 98 stretches: 15.8 dB while playing (100 Hz 14.0, 150 Hz 17.8, 200 Hz 22.6,
  400 Hz 15.0, 600 Hz 24.5, 800 Hz 16.2). Window 0.2 or 0.4 s, step 0.4 or 1.0, and drift gain 0.1 or 0.6 all
  stay within 0.4 dB of that overall.

## Decision
- `discard`: no change to the follower.

## Conclusion
With faultless speaker paths, following alone holds these 400 Hz runs to about 15 dB, so a forecast of 20 dB
is too high. The miss is near the broadband level beside the tone, which no predictor can beat.

## Next Step
Make the forecast count this, and look at why the noise level at an ear, compared with the MacBook, changes
between a hold and its check.

## Notes
The MacBook's own background noise is part of the target as well as of the reading, so the miss overstates
what reaches an ear.
