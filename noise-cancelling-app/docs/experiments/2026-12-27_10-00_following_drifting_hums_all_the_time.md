# Experiment: following drifting hums all the time (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 09:35 to 10:05 UTC. Written after the runs.

## Purpose
13 of the recorded hums have tones the app could reach but ear mode loses
([2026-12-27_09-30](2026-12-27_09-30_what_holds_the_recorded_hums_back.md)). What follows them?

## Method
The made-up desk of `simulate_live_ears`, the head still, the same score (dB(A) off the whole sound).

## Results
On those 13, throwaway scripts:

- Cutting tones out of the recording with a delayed, causal reading: 1.2 dB mean if updated every 0.6 s as today,
  1.5 to 1.9 dB if every 0.05 to 0.1 s. Today's follower gets 0.6.
- Variants of today's follower (level taken up at each reading, faster readings): at most 0.3 dB more on average,
  with some recordings worse.
- Continuous following (`simulate_continuous.py`): 1.7 dB.

All 48: `python -m noise_cancelling.simulate_continuous recordings/*.mp3`

|recording | ear mode today | ideal | paths off | delay off | mic near noise | speakers 3x|
| --- | --- | --- | --- | --- | --- | --- |
|107213 | -0.0 | 0.3 | 0.2 | 0.2 | 0.3 | -0.2|
|107216 | 1.1 | 3.1 | 2.5 | 2.5 | 3.0 | 0.7|
|124284 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|124285 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|125168 | 0.1 | 0.4 | 0.0 | 0.0 | 0.3 | -0.2|
|144550 | 1.3 | 4.7 | 4.1 | 4.0 | 4.7 | 2.6|
|144559 | -0.1 | 9.2 | 6.1 | 5.5 | 8.6 | 2.5|
|179356 | 0.0 | 0.6 | 0.4 | 0.4 | 0.6 | -0.9|
|209148 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|219247 | 0.0 | 0.4 | 0.4 | 0.4 | 0.4 | 0.3|
|233308 | 0.0 | 0.9 | 0.7 | 0.7 | 0.8 | 0.2|
|336387 | 0.0 | 7.2 | 7.5 | 7.0 | 8.0 | 4.6|
|339980 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|344713 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | -0.0|
|349696 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|365413 | -0.0 | 2.0 | 1.6 | 1.7 | 1.9 | 0.4|
|370935 | 0.5 | 1.2 | -1.6 | -1.5 | 1.0 | -1.7|
|432712 | 0.0 | 0.1 | 0.1 | 0.1 | 0.1 | -0.0|
|433998 | 0.3 | 0.6 | 0.6 | 0.5 | 0.6 | 0.4|
|434344 | 0.0 | 0.9 | 0.8 | 0.8 | 0.9 | -0.2|
|440122 | -0.0 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1|
|452485 | -0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|453445 | 0.1 | 2.7 | 1.2 | 1.7 | 2.5 | -0.8|
|501131 | -0.3 | 1.9 | 2.0 | 1.9 | 1.9 | 1.6|
|515859 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.2|
|524286 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1|
|540305 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|573932 | 0.4 | 0.5 | 0.4 | 0.4 | 0.5 | -0.0|
|573933 | 0.3 | 0.8 | 0.7 | 0.7 | 0.8 | -0.1|
|587617 | 0.9 | 3.1 | 2.4 | 2.5 | 3.0 | -0.7|
|593986 | 1.3 | 2.8 | 2.5 | 2.5 | 2.8 | 0.8|
|616829 | 0.3 | 0.5 | 0.5 | 0.5 | 0.5 | 0.1|
|641208 | 1.8 | 3.5 | 1.3 | 1.3 | 3.1 | -1.1|
|648726 | 2.0 | 3.3 | 2.9 | 2.9 | 3.2 | 2.0|
|649260 | -0.2 | 0.5 | 0.4 | 0.4 | 0.5 | 0.3|
|688898 | 0.3 | 0.4 | 0.3 | 0.3 | 0.4 | 0.2|
|703671 | 2.6 | 3.2 | 2.1 | 2.1 | 3.1 | -1.5|
|717437 | 1.5 | 1.6 | 1.3 | 1.3 | 1.5 | 0.5|
|721812 | 0.5 | 0.9 | 0.1 | 0.1 | 0.8 | -0.1|
|721813 | 1.0 | 6.9 | 4.9 | 4.8 | 6.4 | 2.6|
|753296 | -0.1 | 0.5 | 0.5 | 0.6 | 0.5 | 0.6|
|753297 | -0.2 | 1.3 | 1.0 | 1.0 | 1.3 | 0.4|
|753298 | -0.0 | 1.1 | 0.7 | 0.7 | 1.1 | -1.0|
|754556 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0|
|804956 | 0.0 | 1.4 | 0.9 | 1.1 | 1.4 | -1.6|
|828770 | 0.1 | 0.5 | 0.5 | 0.5 | 0.5 | 0.1|
|855983 | 2.0 | 2.4 | 2.1 | 2.1 | 2.3 | 1.5|
|870769 | -0.0 | -0.0 | 0.0 | 0.0 | -0.0 | -0.0|
|mean | 0.37 | 1.5 | 1.1 | 1.09 | 1.45 | 0.26|
|at least 1 dB | 9 | 19 | 16 | 17 | 19 | 7|
|at least 3 dB | 0 | 9 | 4 | 4 | 9 | 1|

"paths off": the speakers' paths differ between the speaker test and an anti-tone's level, as measured on axel's Mac.
"delay off": the sound's way out assumed 50 ms wrong. "mic near noise": the Mac hears its speakers 0.3 times as
loud. "speakers 3x": it hears them 3 times as loud.

## Limits
- A simulation: the desk has exact delays of a few ms, no lost audio and no room echo. Looped recordings.
- **Where the Mac hears the speakers 3 times louder, it is worse than today and sometimes louder than nothing.**
  On axel's Mac faint tones are heard 2 to 10 times louder, so this needs a microphone near the noise (the Mac
  or the phone beside it), or a check at the speaker test that keeps today's follower.
- No runaway guard in the simulation beyond a cap on each tone's level.

## Decision
`keep`; not in the app yet.

## Next Step
In ear mode behind a switch, only where the speaker test shows the microphone hears the speakers no louder than
the noise, with the runaway guard kept.

## Added about 10:15 UTC: in ear mode behind a switch

`live_cancel.py --ears --continuous` runs `solve/continuous_follow.py`, and the table's later columns are now the
app's own loop with its runaway guard (`simulate_continuous` calls it). Two things were set from the recordings:

- **Fallback:** where an anti-tone is heard at the MacBook more than 6 times as loud as the noise, ear mode follows
  as today. 3.5 lost most of the gain (13 and 4 recordings at 1 and 3 dB instead of 19 and 9); "speakers 3x" (about 8)
  made things louder without the fallback. The usual desk has about 3.
- **Level:** the loudest heard in 3 s of silence at the start, not one reading, as the runaway guard stops at 1.6
  times it and a swelling hum tripped it. The most an anti-tone may play is unchanged.

Not run on a Mac: its delay is assumed to be 0.1 s (50 ms off cost little in simulation), and its real speakers' paths
may be further off than tried here. This replaces "not in the app yet" and the worse-than-today limit above.

| recording | ear mode today | ideal | paths off | delay off | mic near noise | speakers 3x |
| --- | --- | --- | --- | --- | --- | --- |
| 107213 | -0.0 | 0.3 | 0.2 | 0.1 | 0.3 | 0.0 |
| 107216 | 1.1 | 3.1 | 2.5 | 2.5 | 3.0 | 0.8 |
| 124284 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 124285 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 125168 | 0.1 | 0.4 | 0.0 | 0.1 | 0.4 | 0.1 |
| 144550 | 1.3 | 4.3 | 3.3 | 1.9 | 4.6 | -0.3 |
| 144559 | -0.1 | 9.3 | 7.1 | 4.9 | 8.7 | -0.1 |
| 179356 | 0.0 | 0.6 | 0.4 | 0.4 | 0.6 | -0.0 |
| 209148 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 219247 | 0.0 | 0.4 | 0.3 | 0.3 | 0.4 | 0.2 |
| 233308 | 0.0 | 0.9 | 0.7 | 0.7 | 0.8 | 0.0 |
| 336387 | 0.0 | 7.5 | 7.4 | 6.9 | 7.7 | 0.0 |
| 339980 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 344713 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | -0.0 |
| 349696 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 365413 | -0.0 | 1.9 | 1.8 | 1.8 | 1.8 | -2.5 |
| 370935 | 0.5 | 1.1 | 0.7 | 0.7 | 1.0 | 0.1 |
| 432712 | 0.0 | 0.1 | 0.1 | 0.1 | 0.1 | -0.0 |
| 433998 | 0.3 | 0.6 | 0.4 | 0.3 | 0.6 | 0.3 |
| 434344 | 0.0 | 0.9 | 0.8 | 0.8 | 0.9 | 0.0 |
| 440122 | -0.0 | 0.1 | 0.1 | 0.1 | 0.1 | -0.1 |
| 452485 | -0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 453445 | 0.1 | 2.6 | 0.2 | 1.2 | 2.5 | -0.0 |
| 501131 | -0.3 | 1.8 | 1.7 | 1.9 | 1.8 | -0.1 |
| 515859 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.2 |
| 524286 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| 540305 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 573932 | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | -0.3 |
| 573933 | 0.3 | 0.8 | 0.7 | 0.7 | 0.8 | 0.2 |
| 587617 | 0.9 | 3.1 | 2.4 | 2.4 | 3.0 | 1.0 |
| 593986 | 1.3 | 2.5 | 2.3 | 2.3 | 2.7 | 1.3 |
| 616829 | 0.3 | 0.5 | 0.4 | 0.4 | 0.5 | 0.3 |
| 641208 | 1.8 | 3.6 | 2.0 | 2.0 | 2.2 | 1.6 |
| 648726 | 2.0 | 3.2 | 2.8 | 2.7 | 3.2 | 2.4 |
| 649260 | -0.2 | 0.6 | 0.5 | 0.3 | 0.6 | -0.4 |
| 688898 | 0.3 | 0.4 | 0.3 | 0.3 | 0.4 | 0.3 |
| 703671 | 2.6 | 3.2 | 1.5 | 1.5 | 2.9 | 2.3 |
| 717437 | 1.5 | 1.3 | 1.1 | 1.1 | 1.3 | 1.5 |
| 721812 | 0.5 | 0.9 | 0.7 | 0.7 | 0.8 | 0.7 |
| 721813 | 1.0 | 6.9 | 4.9 | 3.0 | 6.4 | 2.0 |
| 753296 | -0.1 | 0.6 | 0.6 | 0.6 | 0.5 | -0.6 |
| 753297 | -0.2 | 1.4 | 1.0 | 1.0 | 1.3 | -0.2 |
| 753298 | -0.0 | 1.1 | 0.7 | 0.7 | 1.0 | -0.2 |
| 754556 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 804956 | 0.0 | 1.5 | 1.1 | 0.8 | 1.5 | -0.7 |
| 828770 | 0.1 | 0.5 | 0.4 | 0.4 | 0.5 | -0.0 |
| 855983 | 2.0 | 2.4 | 2.1 | 2.1 | 2.3 | 2.1 |
| 870769 | -0.0 | 0.0 | 0.0 | -0.0 | 0.0 | 0.0 |
| mean | 0.37 | 1.48 | 1.12 | 1.01 | 1.42 | 0.25 |
| at least 1 dB | 9 | 19 | 16 | 16 | 19 | 8 |
| at least 3 dB | 0 | 9 | 4 | 3 | 7 | 0 |

The whole app was rehearsed with `--continuous` on the made-up desk (`tests/rehearsal.py`), with real timing: passed.
