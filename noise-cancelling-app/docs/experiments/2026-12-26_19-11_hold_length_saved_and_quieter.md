# Experiment: how short can a hold be, does a saved calibration survive a restart, and a quieter source

## Status
- `done`. 2026-12-26, the phone propped in one spot, nobody touching it. Logs in `runs/ears-tests/20261226-191*`.

## Purpose
axel wants calibration to be much less work.

## Method
150 Hz from the other MacBook, Mac volume 55. A script measured one long hold (22 s, 31 readings, 0.3 s settle instead
of 0.8, cycling silence, left, right), played the anti-tones from it (one 6 s on/off), then solved slices of the same
readings offline and scored each against the whole hold. A second process started straight after and used the saved
speaker paths and noise. Repeated with the source at player volume 30 instead of 60.

## Results
Predicted dB quieter from a slice, median (worst tenth).

| Hold | player 60 | player 30 |
| --- | --- | --- |
| 1-2 s | too few readings to solve | too few |
| 4 s | 29.8 (24.9) | 26.1 (22.6) |
| 5 s | 30.4 (26.7) | 27.6 (24.1) |
| 10 s | 37.0 (33.6) | 29.8 (25.6) |

- A first pass at 60, whose sound stalled afterwards, gave 24.3, 23.9 and 29.9 for 4, 5 and 10 s.
- On the air: 16.2 dB fresh (only 1 reading), 17.4 dB from the saved calibration after a restart, 14.5 dB at player 30.
- The anti-tone needed 0.043 of the 0.06 limit at player 60 and 0.022 at 30.

## Limits
One spot, one pitch, one short on/off each. The slices are scored against the same hold they come from. Reuse was
only tried right away. The level limit was not reached here; at the ears, in axel's runs, it was.

## Decision
`keep`: about 5 s is enough for a hold, and a saved calibration survives a restart.

## Next Step
Find why the air gives 15 dB where the measurement allows 30. Reuse after half an hour.
