# Experiment: cancel a tone from another device at one spot

## Status
- `done`
- Start time: 2026-12-25:10-06 UTC
- End time: 2026-12-25:10-31 UTC

## Purpose
The first real run against a noise the Mac does not make.

## Hypothesis
The phone gets 6 dB quieter or more, and stays so for 10 minutes.

## Control
The phone with the anti-tones off, in the same run.

## Variable
Run length: three runs of 2 checks, one of 14 checks.

## Primary Metric
dB quieter at the phone.

## Stop Condition
`scripts/unattended_run.py`'s own.

## Setup
MacBook, phone propped where the left ear would be, a second phone playing 400 Hz 2 to 3 m from the Mac
(400.01 Hz at the Mac, about 44 dB above the background), volume 40. One spot, no head, so it does not count
for milestone 1. Main at `02a0d20`. The person used the Mac now and then (typing at about 10:05 and 10:25).

## Run Command
`python3 scripts/unattended_run.py --only repeat --only last`

## Results
| Session | dB at the phone, per check | Anti-tone, share of the cap | Recoveries |
| --- | --- | --- | --- |
| 100604 | 10.1, 7.6 | 0.85, 0.93 | 0 |
| 100853 | 13.1, 12.7 | 0.68, 0.71 | 1 |
| 101201 | 10.7, 10.8 | 0.95, 0.90 (cap warning) | 0 |
| 101452, 10 min | 4.8 5.1 4.7 5.0 5.0 4.1 4.8 3.3 7.7 13.1 5.8 6.0 5.2 5.9 | about 0.5, 0.81 at check 10 | 2 |

In the long run the noise at the Mac's microphone was 7.7e-4 at calibration and about 5.6e-4 at the checks,
while the phone with the anti-tones off stayed at 7.3 to 7.9e-4. At check 10 the Mac read 9.4e-4, the
anti-tone grew and the phone got 13.1 dB quieter. The tone's frequency did not move (400.022 to 400.029 Hz).

## Decision
- `iterate`

## Conclusion
An outside tone is cancelled at one spot, 7.6 to 13 dB in short runs. It did not hold over 10 minutes.
Likely cause (moderately sure): the ratio of noise at the ear to noise at the Mac was measured while the
Mac read high, so the anti-tone was too weak from then on. The stalls alone do not explain it.

## Next Step
Refit the ratio from the checks, where both microphones hear the noise with the speakers off, and replay
this run's numbers against it before changing the app.
