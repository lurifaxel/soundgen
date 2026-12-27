# Experiment: can always-on pick up a hum that starts during music or talk?

## Status
- `done`, simulated.

## Purpose
Always-on took a hum only if it held still in the whole last 16 s, so talk or music kept new hums out.

## Method
23 recordings of home hums with a low steady tone, 60 s each: alone, and with `flite` speech or made-up music at 0
and +10 dB against the recording. Counted: recordings where a real tone was taken within 60 s, and pitches taken
that the recording does not have. Also 8 runs of 180 s of speech or music with no hum. New: peaks of the 30th
percentile of 4 s spectra, each then read where little else sounded and required to hold as before
(`always_on/take.py`). Throwaway script around `new_hums`; not committed.

## Results
Recordings taken / wrong pitches.

| | alone | speech +0 | speech +10 | music +0 | music +10 | no-hum takes |
| --- | --- | --- | --- | --- | --- | --- |
| before | 16 / 0 | 8 / 0 | 5 / 0 | 10 / 0 | 7 / 0 | 0 |
| after | 19 / 2 | 17 / 1 | 16 / 1 | 17 / 1 | 16 / 1 | 0 |

A first version also took faint leaks 4 Hz beside a clean hum on the made-up Mac; peaks more than 30 dB under the
strongest are now ignored. One look costs about 0.16 s at 4 kHz in the container.

## Limits
Simulated: recorded hums, synthetic talk and music. Counts taking only, not how much quieter. A few wrong pitches
can now be played against.

## Decision
`keep`

## Conclusion
Hums that start during music or talk are now mostly picked up.

## Next Step
Hear it on the Mac with a hum started while music plays.
