# Experiment: can a strong tone's phase steer related weak tones? (recordings and today's runs)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 15:28 to 15:30 UTC. Written after the runs.

## Purpose
The weak tones' anti-tones drown their noise at the Mac
([2026-12-27_15-45](2026-12-27_15-45_why_the_first_real_comparison_got_so_little.md)). Many machines' tones share a
source (102 and 153 Hz are 2:3). If their phases stay locked, the loud tone could steer the weak ones.

## Method
Throwaway scripts. 195 recordings (`sounds/`, freesound, home hums), 134 long enough with tones; up to 6 tones of
each, followed over half-second windows. A weak tone is "related" if its pitch is within 0.15% of a ratio of small
whole numbers to the loudest (A-weighted). After the first 10 s, its phase was predicted from the loud tone's, and
from its own pitch held (much as today's follower does). Gain: whole-sound dB(A) with the level and phase offset
learnt in the first 10 s and the loud tone followed. Today's runs: the silent Mac readings.

## Results
77 recordings have a related weak tone (172 pairs). Median error of the predicted phase:

| Apart | From the loud tone | Own pitch held |
| --- | --- | --- |
| 3 s | 17 degrees | 53 |
| 10 s | 35 | 77 |
| 30 s | 58 | 91 |
| 100 s | 84 | 99 |

| Whole sound, against holding | at least 0.5 dB better | at least 1 dB | 0.5 dB worse | mean |
| --- | --- | --- | --- | --- |
| 77 recordings, always linked | 9 | 4 | 2 | +0.19 |
| 77, linked only where it fits the first 10 s | 6 | 3 | 0 | +0.17 |
| 15 fridges and freezers, always linked | 4 | 0 | 0 | +0.25 |

Today's runs (degrees, loud tone / own pitch held):

| Run | 153 from 102 Hz, 7-15 s | 20-45 s | 240 from 120 Hz, 7-15 s | 20-45 s |
| --- | --- | --- | --- | --- |
| 145221 | 13 / 38 | 30 / 33 | 31 / 60 | 67 / 23 |
| 145523 | 39 / 73 | 105 / 83 | 28 / 61 | 76 / 73 |
| 145732 | 15 / 19 | 56 / 36 | 32 / 119 | 59 / 67 |

## Limits
The gain figure never renews the offset between the tones; renewing it at each silence was not tried. 240 Hz is
related to 120 Hz, itself faint at the Mac, so it could not have steered in real use.

## Decision
`drop`: related tones stay together for some seconds and wander apart over 30 to 100 s, and few recordings gain.
Nothing was built.

## Next Step
A microphone place where the Mac hears its own speakers less, or short silences for drowned tones.
