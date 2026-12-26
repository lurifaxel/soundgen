# Experiment: axel uses the saved calibration, then slides the Mac

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
Does the saved calibration work without the phone, and is a moved Mac noticed?

## Method
`live_cancel.py --ears`, main at c892e71, a 150 Hz tone from the other MacBook at volume 60. Before the last run axel
slid the main Mac about 20 cm on the desk, the noise and the chair left in place.

## Results

| Run (`runs/live-ears/20261226-`) | Mac volume | Saved calibration | Speaker test apart | Cancelling after | Built-in L, R (dB) | `c` L, R (dB) |
| --- | --- | --- | --- | --- | --- | --- |
| `211101` | 55 | | | started before the tone | | |
| `211132` | 55 | reused | 0.015 | 15 s | | |
| `211220` | 70 | refused (volume) | | 40 s | 30, 17 | 17.7, 21.5 |
| `211541` | 70 | reused | 0.020 | 17 s | | |
| `211852`, Mac moved | 70 | refused | **0.084** (limit 0.08) | 47 s | 17, 28 | |

- The move was noticed, but barely. The right speaker's path grew 16% and turned 13 degrees against the left.
- Raising the volume from 55 to 70 made the speaker paths 1.67 times as large, over the 1.25 the check allows, and the
  message blamed a moved Mac.
- No stalls. `211132` had a speaker at its limit in 46% of its readings; the others never.

## Limits
One move, one distance and direction. The reused runs were not checked with `c`, so how much quieter they were rests
on axel's ears.

## Decision
`tune`. Reuse works; the check's limits need work.

## Next Step
Let a volume change keep the calibration, log how far apart a refused one was, and try smaller moves with `c` to see
where the calibration stops helping.
