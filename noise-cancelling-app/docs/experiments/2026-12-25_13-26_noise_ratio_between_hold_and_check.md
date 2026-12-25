# Experiment: does a change in the ear-to-MacBook noise ratio explain the results?

## Status
- `done`. Offline, on saved runs; nothing was played or recorded.
- Date: 2026-12-25, about 13:26 UTC

## Purpose
Find what most limits the ears when the speakers have room to spare.

## Hypothesis
The app aims from the noise at the ear per unit of noise at the MacBook. If that ratio changed by `q` before
the check, the ear can be left with about `|1 - 1/q|` of its noise, and the results should stay under that.

## Control
The saved ear checks of seven runs on an outside 400 Hz tone.

## Variable
The ratio at the check (ear level with anti-tones off, over the MacBook level with nothing played) against
the ratio at the hold.

## Primary Metric
The measured dB against the limit the ratio change allows.

## Stop Condition
All saved runs with an ear check and their audio.

## Setup
Levels only, so a change in timing alone goes unseen. MacBook level from silent windows 20 s before to 4 s
after the check.

## Run Command
`./.venv/bin/python -m noise_cancelling.ratio_change runs/sessions/<run>`

## Results
| Run | MacBook level since calibration | Ratio change | At most | Got |
| --- | --- | --- | --- | --- |
| 10:14, one spot, 14 checks | -3 to +2 dB | +2 to +6 dB | 6 to 13 dB | 3.3 to 13.1 dB, rising and falling with the limit |
| 10:57, right ear | -2 dB | +3.7 dB | 9 dB | 5.7 dB |
| 11:09, both ears | -0.5 to -0.1 dB | -1.6 and +2.4 dB | 14 and 12 dB | 11.3 and 9.9 dB |
| 10:57, left ear | -2 dB | -0.1 dB | 30 dB | 14.7 dB |
| 10:35, speakers at their cap | 0 dB | 0 dB | 30 dB | 3.8 and 3.5 dB |
| three short one-spot runs | -1 to +1 dB | within 1 dB | 21 to 30 dB | 7.6 to 13.1 dB |

## Decision
- `iterate`

## Conclusion
A ratio change explains the low results of the long run and of the right ear at 10:57, and most of the 11:09
run. In the long run the MacBook heard the noise get quieter while the phone did not. Where the ratio held,
the results were 8 to 15 dB unless the speakers were at their cap; the following of the noise then matters
(see `2026-12-25_13-22_following_recorded_noise.md`).

## Next Step
Say after a check how far the ratio had moved since the hold, then try what keeps it: a noise source and
things near the MacBook left still, and a check straight after the hold.
