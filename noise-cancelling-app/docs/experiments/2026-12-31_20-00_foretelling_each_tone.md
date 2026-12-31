# Experiment: foretell each tone before answering it (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 18:30 to 20:00 UTC. Nothing was played or recorded.

## Purpose
The [limit](2026-12-31_17-40_limits_of_recorded_hums.md) assumes the noise is predicted one round trip ahead.
Continuous following only smooths its readings, so it answers where each tone was. How much does a prediction per
tone win?

## Method
- Envelopes alone, 110 recordings (none with a number dividing by three): each tone's error one round trip
  (0.19 s) ahead, smoothed reading against ridge linear prediction, for several orders, windows and ridges.
- The follower in `simulate_continuous`, 0.19 s loop, before and after: 32 fridge recordings to choose on, then 40
  held-out recordings the continuous follower had been scored on in the limit note.

## Results
Envelopes, mean dB on the tones: smoothed 0.4 s readings 5.35; order 6 on 0.2 s readings 6.51 (other orders,
ridges and windows 6.3 to 6.6). 48 of 110 gain 1 dB or more, 2 lose as much.

The follower, dB(A) off the whole sound at both ears, mean (recordings 1 dB or more quieter; worst):

| Recordings, desk | before | with prediction |
| --- | --- | --- |
| 32 fridges, paths off | 1.43 (15; 0.0) | 1.63 (17; 0.0) |
| 32 fridges, ideal | 1.48 (17) | 1.70 (18) |
| 32 fridges, head moved 4 cm | 1.34 (14) | 1.51 (17) |
| 32 fridges, Mac hears speakers 3 times louder | 0.47 (7; -1.0) | 0.47 (7; -1.0) |
| 40 held out, paths off | 1.72 (15; -1.5) | 2.06 (18; -0.1) |
| 40 held out, head moved 4 cm | 1.61 (15; -1.6) | 1.88 (18; -0.1) |

## Limits
Made-up desk and looped recordings. A real microphone's hiss and a delay that moves are not in it. The prediction is
used only while it has lately been nearer than the plain reading, so it should fall back by itself.

## Decision
`promote`.

## Conclusion
Predicting wins more than any setting did, and cuts the cases where following made it louder.

## Next Step
`compare_following.py` on hardware, as for the delay fix. Then more than five tones, and what the remaining gap to
the limit is made of.

## Added about 20:30 UTC: more tones, a shorter loop, and how far from the limit

Same desk, follower with prediction, mean dB(A) (recordings 1 dB or more; worst):

| Change | 32 fridges | 40 held out | 32 fridges, head moved 8 cm |
| --- | --- | --- | --- |
| as merged (5 tones, 190 ms) | 1.63 (17) | 2.06 (18) | 1.34 (15; 0.0) |
| 8 tones | 1.72 (19) | 2.10 (19) | 1.40 (17; 0.0) |
| 10 tones, 30 dB floor | 1.81 (19) | 2.12 (19) | 1.27 (17; -0.7) |
| 52 ms loop (native audio) | 1.72 (19) | 2.18 (18) | |

Neither is taken up: under 0.1 dB where it is safe, and no native audio path is worth building for following.

Against the limit at 200 ms (measured a little differently: the limit note's method), the 40 held-out recordings are
0.3 dB short on average, and 0.1 without 125064. That one has handling noise 21 dB louder in its first 2 s, which the
limit skips and this desk does not; after it the follower gets about 9 of its 10 dB until the loop repeats the noise.
The 32 fridges are 0.6 dB short.
