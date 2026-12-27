# Experiment: can the hum hunter tell that someone is talking? (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. Written after the run.

## Purpose
Both kitchen spots of [the walk](2026-12-27_16-20_hums_found_around_a_home.md) very likely hold speech. Say so
in place of a verdict.

## Method
Measure: the level from 300 to 3400 Hz in 50 ms frames, its 95th less its 20th percentile, per 8 s. The 190
recordings in the project files (first 60 s), alone and with two synthetic voices (ffmpeg `flite`) mixed in at a
level relative to each recording's own in that band. Script not kept.

## Results
| Over | Recordings mostly flagged | 8 s windows flagged | Speech caught at 0 dB | at +6 dB | at +12 dB |
| --- | --- | --- | --- | --- | --- |
| 8 dB | 18 of 190 | 13% | 27% | 100% | 100% |
| 10 dB | 11 of 190 | 9% | 11% | 98% | 100% |
| 12 dB | 10 of 190 | 8% | 7% | 51% | 100% |

## Decision
`keep`, at 9 dB (between the first two rows).

## Conclusion
Talk clearly louder than the background is caught. Talk no louder than it mostly is not. A clatter or a moving
phone is flagged too, so the words say "or another sound".

## Next Step
See at home whether it speaks up when someone talks.

## Notes
Not tried on the real kitchen spots, which are on the other Mac, or on a real voice.
