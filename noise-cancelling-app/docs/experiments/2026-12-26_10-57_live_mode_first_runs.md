# Experiment: first live-mode runs on the real Mac and phone

Written afterwards, from `runs/live/20261226-105737` and `20261226-110103`. axel ran them.

## Status
- `done`
- Start times: 2026-12-26:10-57-37 and 11-01-03; 124 s and 37 s of corrections.

## Purpose
Whether `live_cancel.py` cancels on real hardware with the phone over Wi-Fi.

## Setup
- MacBook speakers at volume 40, Android phone's browser as the microphone, one tone found at 100 Hz.
- What played the noise, where, and whether the phone was moved are not recorded in the reports.

## Primary Metric
The controller's own dB since it last learned the tone. There was no off period, so this is **not** a measured
reduction against the noise alone.

## Results
| Run | Median dB | Readings at 10 dB or more | Readings while learning again | Speakers at their limit |
| --- | --- | --- | --- | --- |
| 10:57 | 16 | 47% | 19% | 6% |
| 11:01 | 10 | 41% | 18% | 29% |

It reached 25 dB or more for moments (best 45), and lost the quiet and learned again several times.

## Decision
`tune`

## Conclusion
Live mode does cancel at the phone within seconds, but does not hold. The reports cannot say whether that is
the phone moving, the noise source's pitch drifting or the speakers' limit.

## Next Step
`live_series.py`: known noises from the other Mac, the phone still, cancelling on and off.
