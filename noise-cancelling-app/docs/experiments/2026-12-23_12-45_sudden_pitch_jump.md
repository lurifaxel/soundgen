# Experiment: can the follower tell a sudden pitch jump from one the other way?

## Status
- `done`, in simulation only.
- Date: 2026-12-23.

## Purpose
With 0.6 s between corrections, a jump past 0.83 Hz looked like a jump the other way, and the ears
stayed about 6 dB louder.

## Method
An `EarFollower` with made-up speaker paths and one ear, 500 corrections 0.6 s apart. After 30
corrections the noise's pitch changes by the given amount, at once. `noise` is the error of one
reading as a share of the noise; the late reading's error is 1.7 times that. With the fix, the
follower also gets a reading 0.1 s after each, as the end of the window.
`tests/test_ear_runaway.py` holds the quiet case.

## Results
Level at the ear against nothing playing, over the last 150 corrections, in dB (below 0 is quieter):

| Jump (Hz) | 0.3 | 0.6 | 0.9 | 1.0 | 1.2 | -0.9 | 2.0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| noise 0.05, before | -23 | -23 | +6 | +6 | +6 | +6 | +6 |
| noise 0.05, with the fix | -21 | -24 | -23 | -22 | -1 | -20 | +1 |
| noise 0.15, before | -10 | -14 | +6 | +7 | +6 | +5 | +6 |
| noise 0.15, with the fix | -12 | -12 | -15 | -14 | -1 | -9 | 0 |

`simulate_calibration` hardly changes: 100 to 500 Hz medians 12.7, 15.2, 13.4, 11.9, 10.0 dB.

## Decision
- `promote`.

## Conclusion
Jumps up to the 1 Hz the follower allows are followed. Beyond it the ears gain about nothing.

## Next Step
On hardware, see whether 0.1 s readings are as steady as simulated.
