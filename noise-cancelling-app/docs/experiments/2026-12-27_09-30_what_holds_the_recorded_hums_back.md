# Experiment: what holds the recorded hums back (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 09:23 to 09:35 UTC. Written after the runs.

## Purpose
The hum hunter gave 1 of 50 recordings a clear yes. What keeps the others from getting quieter?

## Method
`python -m noise_cancelling.score_hums recordings/*.mp3` on 48 freesound recordings (the project files'
`recordings/freesound/`, not in the repo). The score is the hum hunter's rule, unchanged: dB(A) off the whole sound
at both ears, 3 "clearly", 1 "partly". `now` is ear mode on the made-up desk; the other columns are ceilings, with
tones cut from the recording afterwards (see the module). This table is the baseline for the threads that follow.

## Results
Ear mode today: 0 of 48 clearly quieter, 9 at least partly.

| First cause that keeps it under 1 dB | Recordings |
| --- | --- |
| tones above 450 Hz | 14 |
| the tones are there, following loses them | 13 |
| airy noise: under 1 dB even with every tone-like thing gone | 10 |
| too many tones | 3 |
| changes too fast | 2 |
| already cancels | 6 |

Even with everything tone-like removed, about half (24 or so) stay under 3 dB: those need the airy part.

| Recording | Cause | Now | 5 low | Low | To 1500 | Any | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 107213 | changes too fast | -0.0 | 0.1 | 0.1 | 0.9 | 2.1 | 0.1 |
| 107216 | cancels | 1.1 | 1.4 | 1.4 | 5.4 | 7.5 | 1.3 |
| 124284 | airy noise | 0.0 | 0.5 | 0.5 | 0.5 | 0.4 | 0.0 |
| 124285 | airy noise | 0.0 | 0.7 | 0.8 | 0.8 | 0.4 | 0.0 |
| 125168 | tones above 450 Hz | 0.1 | 0.1 | 0.1 | 1.2 | 5.8 | 0.1 |
| 144550 | cancels | 1.3 | 0.4 | 0.4 | 11.6 | 11.8 | 0.3 |
| 144559 | tones above 450 Hz | -0.1 | 0.1 | 0.1 | 21.5 | 26.5 | 0.1 |
| 179356 | too many tones | 0.0 | 0.8 | 1.1 | 2.5 | 3.0 | 0.8 |
| 209148 | following loses it | 0.0 | 1.3 | 1.6 | 2.9 | 0.9 | 0.0 |
| 219247 | tones above 450 Hz | 0.0 | 0.8 | 0.8 | 2.0 | 1.1 | 0.4 |
| 233308 | tones above 450 Hz | 0.0 | 0.6 | 0.7 | 1.8 | 1.8 | 0.0 |
| 336387 | tones above 450 Hz | 0.0 | 0.9 | 0.9 | 17.6 | 17.8 | 0.8 |
| 339980 | airy noise | 0.0 | 0.2 | 0.2 | 0.2 | 0.2 | 0.0 |
| 344713 | airy noise | 0.0 | 0.1 | 0.1 | 0.1 | 0.2 | 0.0 |
| 349696 | tones above 450 Hz | 0.0 | 0.0 | 0.1 | 2.2 | 6.7 | 0.0 |
| 365413 | tones above 450 Hz | -0.0 | 0.0 | 0.0 | 9.5 | 7.6 | 0.0 |
| 370935 | following loses it | 0.5 | 1.0 | 1.1 | 3.3 | 4.5 | 0.7 |
| 432712 | airy noise | 0.0 | 0.2 | 0.3 | 0.5 | 0.3 | 0.1 |
| 433998 | tones above 450 Hz | 0.3 | 0.7 | 0.8 | 1.0 | 1.2 | 0.5 |
| 434344 | too many tones | 0.0 | 0.8 | 1.1 | 1.7 | 1.7 | 0.8 |
| 440122 | tones above 450 Hz | -0.0 | 0.4 | 0.5 | 1.0 | 1.2 | 0.1 |
| 452485 | changes too fast | -0.0 | 0.0 | 0.0 | 0.2 | 6.2 | 0.0 |
| 453445 | tones above 450 Hz | 0.1 | 0.7 | 0.7 | 4.6 | 5.1 | 0.6 |
| 501131 | following loses it | -0.3 | 5.1 | 5.2 | 5.5 | 8.4 | 3.3 |
| 515859 | airy noise | 0.3 | 0.3 | 0.3 | 0.6 | 0.5 | 0.2 |
| 524286 | airy noise | 0.1 | 0.4 | 0.4 | 0.5 | 0.4 | 0.1 |
| 540305 | airy noise | 0.0 | 0.2 | 0.2 | 0.3 | 0.4 | 0.0 |
| 573932 | too many tones | 0.4 | 0.9 | 1.2 | 2.8 | 2.6 | 0.1 |
| 573933 | following loses it | 0.3 | 1.2 | 1.3 | 1.9 | 1.3 | 0.9 |
| 587617 | following loses it | 0.9 | 3.8 | 3.9 | 4.8 | 3.7 | 3.0 |
| 593986 | following loses it | 1.3 | 3.3 | 3.4 | 3.9 | 4.0 | 2.4 |
| 616829 | following loses it | 0.3 | 1.0 | 1.2 | 2.1 | 2.0 | 0.9 |
| 641208 | cancels | 1.8 | 1.9 | 1.9 | 8.7 | 16.4 | 1.6 |
| 648726 | following loses it | 2.0 | 3.6 | 3.6 | 5.1 | 6.6 | 3.0 |
| 649260 | tones above 450 Hz | -0.2 | 0.1 | 0.1 | 1.0 | 1.1 | 0.0 |
| 688898 | tones above 450 Hz | 0.3 | 0.4 | 0.4 | 4.9 | 4.9 | 0.3 |
| 703671 | following loses it | 2.6 | 3.5 | 5.8 | 6.1 | 6.3 | 3.1 |
| 717437 | cancels | 1.5 | 2.1 | 2.2 | 4.1 | 7.2 | 1.2 |
| 721812 | tones above 450 Hz | 0.5 | 0.2 | 0.2 | 5.2 | 21.3 | 0.2 |
| 721813 | cancels | 1.0 | 0.0 | 0.0 | 12.4 | 26.8 | 0.0 |
| 753296 | following loses it | -0.1 | 1.6 | 1.6 | 1.8 | 1.6 | 0.9 |
| 753297 | following loses it | -0.2 | 2.1 | 2.8 | 3.1 | 2.9 | 1.7 |
| 753298 | following loses it | -0.0 | 1.6 | 1.8 | 1.9 | 1.7 | 1.1 |
| 754556 | airy noise | 0.0 | 0.1 | 0.1 | 0.1 | 0.2 | 0.0 |
| 804956 | following loses it | 0.0 | 1.0 | 1.0 | 3.4 | 3.5 | 0.4 |
| 828770 | tones above 450 Hz | 0.1 | 0.5 | 0.5 | 2.3 | 1.8 | 0.2 |
| 855983 | cancels | 2.0 | 2.5 | 2.5 | 2.7 | 16.8 | 2.1 |
| 870769 | airy noise | -0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## Limits
The ceilings know the whole recording in advance, so no live way reaches them. The desk has a still head and nearly
exact paths, and its speakers play any pitch. Recordings of unknown microphones; low rumble is as they caught it.

## Decision
`keep` as the common score.

## Next Step
Follow drifting tones better (this thread); airy noise, tones above 450 Hz and more recordings (their own threads).
