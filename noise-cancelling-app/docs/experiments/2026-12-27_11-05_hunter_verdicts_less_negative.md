# Experiment: a less negative verdict in the hum hunter (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 10:58 to 11:05 UTC. Written after the run.

## Purpose
axel found the hunter too negative. Say "worth trying" where a listener would have something to gain, and check how
often that is too hopeful.

## Change
"No" only where there is nothing to notice. A steady drone 6 dB out is "worth trying" even when the whole sound
stays as loud (it was a "no" with a second line). A wandering drone, or one from 450 to 900 Hz, is "maybe". The page
asks for the verdict where the hum bothers you. Whole-sound thresholds are unchanged.

## Method
190 recordings (the [142](2026-12-27_10-30_home_hum_recordings.csv) and the 48 of
[2026-12-27_10-00](2026-12-27_10-00_following_drifting_hums_all_the_time.md), more than the 187 counted there), the
most common verdict over 8 s windows. For each positive one, the desk was run on the drone it points at (the median
loudest one): ear mode today, and continuous following with the paths off as on axel's Mac. "Noticeable": that tone
3 dB down or more, or the whole sound 1 dB(A). Script not kept.

## Results
| Verdict | before | after |
| --- | --- | --- |
| Clearly | 10 | 11 |
| Partly | 30 | 31 |
| Drone worth trying | 0 (54 had the second line under "no") | 58 |
| Maybe | 0 | 15 |
| No | 150 | 75 |

75 verdicts change, all from "no". Behind a made-up wall: 45 clearly, 44 partly, 16 drone, 15 maybe, 70 no.

| After | Recordings | Noticeable today | With new following | Neither (too hopeful) |
| --- | --- | --- | --- | --- |
| Clearly | 11 | 6 | 8 | 2 |
| Partly | 31 | 14 | 27 | 4 |
| Drone | 58 | 22 | 50 | 8 |
| Maybe | 15 | 2 | 8 | 7 |
| All positive | 115 | 44 | 94 | 21 |

With 6 dB on the tone as the bar in place of 3 dB, new following passes 80 of 115 even counting no whole-sound gain.

## Decision
`keep`

## Conclusion
Half as many "no". About 1 in 5 positive verdicts is too hopeful even with the new following, and today's ear mode
gives something noticeable for only 44 of 115. So the words say "could", not "will".

## Next Step
Try it at home. Trying continuous following on the Mac matters most for whether the verdicts come true.

## Notes
Simulation only, with a made-up room, and no person judged "noticeable". The "maybe" verdict is close to a coin toss.
