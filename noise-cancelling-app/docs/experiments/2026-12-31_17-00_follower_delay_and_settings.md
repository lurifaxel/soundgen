# Experiment: what holds continuous following back on wandering hums? (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 15:30 to 17:00 UTC. Nothing was played or recorded.

## Purpose
axel asked to optimise what there is. For fridges: what would the follower gain from its settings, from a shorter
sound loop (a native Core Audio path), and from being told the loop's delay correctly?

## Method
Throwaway harness round `simulate_continuous` on 32 freesound fridge recordings (odd ones to choose settings on,
even ones to check), 60 s each, dB(A) quieter at both ears, desk "paths off". The loop is simulated as the
reading late by 60% and the sound out by 40% of the round trip.

## Results
The follower assumed 0.1 s from command to microphone. This Mac's default stream measured 0.17 to 0.19 s
([delay and stalls](2026-12-24_19-10_delay_and_stalls.md)). 16 recordings:

| True round trip | assumed 0.1 s | assumed 0.2 s | assumed 0.26 s |
| --- | --- | --- | --- |
| 0.19 s | 0.95 | 1.22 | 1.18 |
| 0.26 s | -0.09 (worst -1.4) | 1.08 | 1.15 |

Loop length, delay assumed right (16 recordings): 0.26 s 1.15, 0.052 s 1.30.

Settings, one at a time (16 recordings, mean; 1.32 as before): 8 tones 1.43, 10 tones with a 30 dB floor 1.51,
pitch gain 0.15 1.35, step 0.05 s 1.36, window 0.6 s 1.10, gain 0.6 1.18, aiming ahead of the noise 0.85 to 1.21.
On the other 16, 10 tones gained 0.1 dB (1.57 to 1.66). With the head moved 4 cm, 10 tones with the low floor lost
(1.18 to 0.77, worst -0.5); 8 tones gained about 0.1.

## Limits
Made-up desk, looped recordings. The sound system's stamps were never logged on the real Mac, so that they give the
round trip there is not yet checked: the followers believe only 0.03 to 0.6 s and otherwise take 0.2 s.

## Decision
`promote`: the delay is taken from the stream's stamps. The tone count and the other settings stay.

## Conclusion
A wrong delay cost more than any setting gives, and may be part of why the
[one real run](2026-12-27_14-52_continuous_following_on_a_real_hum.md) did not come out ahead. A shorter loop is
worth about 0.15 dB to this follower.

## Next Step
On hardware: `python scripts/compare_following.py`, and read the delay the run used.
