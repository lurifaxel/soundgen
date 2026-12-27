# Experiment: correcting the speaker paths before following all the time (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 10:12 to 10:30 UTC. Written after the runs.

## Purpose
Continuous following got 9 recorded hums 3 dB quieter with exact paths and 4 with them off as on axel's Mac
([2026-12-27_10-00](2026-12-27_10-00_following_drifting_hums_all_the_time.md)). Close that gap.

## Method
Before following, the anti-tones about to be played are switched on and off a few times, and the MacBook's paths are
corrected by what is heard against the silences around it, as far as the tries agree (`measure_paths`, about 10 s,
once per calibration). `simulate_continuous` on the 48 recordings; "random": paths off by 15% and 0.2 rad at random.

## Results
Recordings at least 1 dB / 3 dB quieter:

| Tries | ideal | paths off | random |
| --- | --- | --- | --- |
| none | 19 / 9 | 16 / 4 | 14 / 3 |
| 3 | 18 / 8 | 18 / 8 | 16 / 8 |
| **5, weighted more by agreement (kept)** | 19 / 9 | 19 / 8 | 17 / 8 |

With the tones up to 900 Hz and the guard that turns the high ones down when the head leaves (both in the app), and
the head moved 4 or 8 cm from where the ears were measured (noise and speaker paths turned at random accordingly):

| recording | ear mode today | ideal | paths off | delay off | mic near noise | speakers 3x | head 4 cm | head 8 cm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 107213 | -0.0 | 0.3 | 0.3 | 0.3 | 0.3 | 0.0 | 0.0 | 0.0 |
| 107216 | 1.1 | 3.0 | 3.0 | 3.0 | 3.0 | 0.8 | 2.8 | 2.3 |
| 124284 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 124285 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 125168 | 0.0 | 0.4 | 0.1 | 0.1 | 0.3 | 0.1 | 0.1 | 0.0 |
| 144550 | 1.3 | 4.4 | 4.4 | 3.6 | 4.8 | -0.3 | 3.0 | 1.2 |
| 144559 | -0.1 | 9.2 | 6.2 | 4.0 | 8.6 | -0.1 | 4.6 | 1.1 |
| 179356 | 0.0 | 0.6 | 0.5 | 0.5 | 0.6 | -0.1 | 0.5 | 0.5 |
| 209148 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 219247 | 0.0 | 0.4 | 0.3 | 0.3 | 0.4 | 0.2 | 0.3 | 0.3 |
| 233308 | -0.0 | 0.8 | 0.8 | 0.8 | 0.8 | 0.0 | 0.8 | 0.7 |
| 336387 | 0.0 | 7.8 | 7.7 | 7.0 | 8.3 | 0.0 | 7.6 | 7.5 |
| 339980 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 344713 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | -0.0 | 0.0 | 0.0 |
| 349696 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 365413 | -0.0 | 1.9 | 1.7 | 1.8 | 1.8 | -2.6 | 1.2 | 0.6 |
| 370935 | 0.5 | 1.1 | 1.1 | 1.0 | 1.0 | 0.0 | 0.9 | 0.9 |
| 432712 | 0.0 | 0.1 | 0.1 | 0.1 | 0.1 | -0.0 | 0.1 | 0.1 |
| 433998 | 0.3 | 0.6 | 0.5 | 0.5 | 0.6 | 0.2 | 0.5 | 0.5 |
| 434344 | -0.1 | 0.9 | 0.9 | 0.9 | 0.9 | 0.0 | 0.9 | 0.9 |
| 440122 | -0.0 | 0.1 | 0.1 | 0.0 | 0.1 | -0.1 | 0.1 | 0.1 |
| 452485 | -0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 453445 | 0.1 | 2.6 | 2.4 | 0.8 | 2.7 | -0.3 | 0.2 | -0.2 |
| 501131 | -0.3 | 1.8 | 1.7 | 1.8 | 1.8 | -0.1 | 1.8 | 1.8 |
| 515859 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.2 | 0.3 | 0.3 |
| 524286 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| 540305 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 573932 | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | -0.2 | 0.4 | 0.4 |
| 573933 | 0.3 | 0.8 | 0.6 | 0.7 | 0.8 | 0.3 | 0.6 | 0.6 |
| 587617 | 1.0 | 3.1 | 2.8 | 2.9 | 3.0 | 1.0 | 2.8 | 2.7 |
| 593986 | 1.3 | 2.5 | 2.5 | 2.5 | 2.7 | 1.2 | 2.5 | 2.3 |
| 616829 | 0.3 | 0.5 | 0.5 | 0.5 | 0.5 | 0.3 | 0.5 | 0.5 |
| 641208 | 1.8 | 3.6 | 3.6 | 3.6 | 3.6 | 1.6 | 3.4 | 2.6 |
| 648726 | 2.0 | 3.2 | 3.1 | 3.2 | 3.2 | 2.4 | 3.1 | 3.1 |
| 649260 | -0.1 | 0.6 | 0.6 | 0.6 | 0.6 | -0.3 | 0.5 | 0.3 |
| 688898 | 0.3 | 0.4 | 0.4 | 0.4 | 0.4 | 0.3 | 0.4 | 0.3 |
| 703671 | 2.6 | 3.2 | 3.2 | 3.2 | 3.2 | 2.3 | 3.1 | 3.0 |
| 717437 | 1.5 | 1.3 | 1.3 | 1.3 | 1.3 | 1.5 | 1.3 | 1.2 |
| 721812 | 0.5 | 0.9 | 0.9 | 0.9 | 0.9 | 0.7 | 0.9 | 0.7 |
| 721813 | 1.0 | 6.9 | 6.8 | 6.4 | 6.9 | 2.0 | 3.9 | 1.1 |
| 753296 | -0.1 | 0.5 | 0.5 | 0.5 | 0.5 | -0.6 | 0.5 | 0.4 |
| 753297 | -0.1 | 1.4 | 1.3 | 1.3 | 1.3 | -0.2 | 1.3 | 1.1 |
| 753298 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | -0.2 | 1.0 | 1.0 |
| 754556 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 804956 | 0.0 | 1.5 | 1.5 | 1.4 | 1.4 | -0.6 | 1.4 | 1.1 |
| 828770 | 0.1 | 0.5 | 0.4 | 0.4 | 0.5 | -0.0 | 0.4 | 0.3 |
| 855983 | 2.0 | 2.4 | 2.4 | 2.4 | 2.4 | 2.1 | 2.4 | 2.4 |
| 870769 | -0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| mean | 0.38 | 1.48 | 1.38 | 1.26 | 1.48 | 0.24 | 1.17 | 0.91 |
| at least 1 dB | 10 | 19 | 19 | 18 | 19 | 8 | 17 | 16 |
| at least 3 dB | 0 | 9 | 8 | 8 | 9 | 0 | 7 | 3 |

## The one real test
`python scripts/compare_following.py`, playing `sounds/machine-hum-120Hz.wav` (freesound 587617, chosen for gaining on
every desk above: 1.0 to about 3 dB(A), simulated, whole sound). The phone's check reads the tones only, so its dB are
larger than these.

## Limits
"paths off" differs from ideal only in the Mac's paths, by a fixed factor per tone, which this correction is made for.
Why the real paths differ by loudness is not known. The head model is random phases, not a room.

## Decision
`keep`

## Next Step
The one real test, when axel wants real tests again.

## The 142 new recordings (added about 10:35 UTC)
The same code on the recordings in the project files' `recordings/home-hums/`, `--desks ideal "paths off"`:

| 142 recordings | ear mode today | ideal | paths off |
| --- | --- | --- | --- |
| mean dB(A) | 0.37 | 0.82 | 0.78 |
| at least 1 dB | 11 | 28 | 27 |
| at least 3 dB | 3 | 10 | 9 |
