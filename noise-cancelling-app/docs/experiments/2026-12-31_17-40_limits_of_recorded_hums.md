# Experiment: how much quieter could each recorded hum get at best? (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 15:30 to 17:40 UTC. Nothing was played or recorded.

## Purpose
A common yardstick for "close to the physical limit" with the MacBook's own speakers and microphone, and how far
ear mode is from it.

## Method
- `python -m noise_cancelling.limit recordings/*/*.mp3` on the 190 recordings in the project's files. It counts
  delay (best linear prediction one round trip ahead, refitted every second), nothing below 90 or above 1000 Hz,
  and a head 2 to 4 cm from where it was measured. The module says what it leaves out. It is generous.
- App scores: `simulate_live_ears` on the 104 recordings with something to gain (ceiling `mid` of
  `score_hums` 1 dB or more), first 4 s skipped, 40 s of cancelling, worse ear, dB(A) off the whole sound.
  Desk with 30 ms to the speakers, the continuous follower as of commit `95af9c1`.
- Held out from tuning: recordings whose number divides by three (`limit.held_out`).
- All figures per recording: [the csv](2026-12-31_17-40_limits_of_recorded_hums.csv).

## Results
At best, of 190 recordings:

| Delay | 1 dB(A) or more | 3 dB(A) or more | Median |
| --- | --- | --- | --- |
| 200 ms (today's sound path) | 74 | 28 | 0.5 dB |
| 52 ms (native audio path) | 83 | 33 | 0.8 dB |
| none | 171 | 121 | 3.9 dB |

Of the 104, ear mode against the 52 ms limit:

| Following | 1 dB or more | 3 dB or more | Short of the limit by 1 dB+ | by 3 dB+ |
| --- | --- | --- | --- | --- |
| steady (the default until today) | 21 | 8 | 68 | 21 |
| continuous | 52 | 14 | 43 | 10 |

The limit itself is 81 of 104 at 1 dB and 33 at 3 dB. Tuned-on and held-out recordings tell the same story.

Also tried, with the steady follower, and worth nothing: listening 8 s instead of 3, taking fainter tones (14 dB
prominence for 20), eight tones instead of five, letting silences move the pitch further. One tone only is much
worse (13 of 104).

Why the steady follower gives up: the pitch after calibration is often 0.1 to 0.9 Hz off (the 3 s listen at the
start of a recording, and the calibration's drift estimate aliases), which its silences may correct by only
0.016 Hz. It then stays silent, or reports the speakers as not heard as calibrated. Bathroom fan 491751, whose
100 Hz jumps in timing, is one of these.

## Limits
Made-up desk, head still, speakers that reach every level. The app scores have a faster sound path than today's
Mac, so they flatter it against the 200 ms row. Recordings of unknown microphones.

## Decision
- `keep` as the yardstick.
- Continuous following is now on in the Quiet window at a desk too.

## Conclusion
Delay costs few recordings for steady hums (74 against 83). What holds most recordings back is the sound itself:
with no delay at all, 171 of 190 would gain, so the rest is noise that cannot be foretold. Within what can be
had, about 40 recordings are still 1 dB or more short.

## Next Step
Close the largest gaps: the runaway guard silencing everything, and hums of which only one tone is taken.

## Added 17:50 UTC: the Quiet window, and a truer delay
With 200 ms to the speakers on the desk and the follower told so (today's Mac), continuous following gives 47 of
104 at 1 dB or more, 19 at 3 dB or more, one louder, 5 stopped. The window tests and 20 rehearsals pass; the two
camera rehearsals fail here with and without the change (the camera does not start in the container).

## Added 18:40 UTC: how close ear mode now is, and what did not help
Continuous following, 200 ms to the speakers, 104 recordings: on average 0.8 dB short of the 200 ms limit (limit
2.5 dB(A), app 1.8). 29 are 1 dB or more short, 5 are 3 dB or more. Of the largest, 268220 is the recording's
noisy first seconds (from 20 s in it gets 7.4 dB), and 535946 and 637546 grow louder than the runaway stop
allows, which is left as it is.

| Tried (all 104; tuned-on / held out) | 1 dB or more | 3 dB or more | Mean dB(A) |
| --- | --- | --- | --- |
| as merged | 47 (29 / 18) | 19 | 1.77 |
| five tones picked by how loud they sound | 49 (31 / 18) | 18 | 1.78 |
| eight tones picked so | 51 (33 / 18) | 18 | 1.88 |
| speakers held back a sixth as much (`caution` .005) | 44 | 17 | 1.65 |
| ears' paths measured 15% off instead of 5% | 43 | 14 | 1.53 |
| the same, and held back less | 43 | 14 | 1.50 |

None is merged: the gains are under what can be heard or gone on the held-out third. How well the ears are
measured matters more (about 0.25 dB and 4 recordings), which only the real Mac can tell.
