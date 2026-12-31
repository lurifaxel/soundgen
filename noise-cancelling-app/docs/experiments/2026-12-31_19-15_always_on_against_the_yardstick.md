# Experiment: how near is always-on to the common yardstick? (simulated)

## Status
- `done` (cloud container, no sound)
- Start time: 2026-12-31 about 18:45 UTC
- End time:   2026-12-31 about 19:15 UTC (note written afterwards, from the printed results)

## Purpose
Score always-on against `noise_cancelling/limit.py`, and say whether what is left can be heard.

## Method
`DELAY=8640 python scripts/score_always_on_limit.py <recordings>`: the 74 recordings for which the yardstick says
1 dB(A) or more can be had at a 200 ms delay, each as the room of the made-up Mac with a 0.18 s delay, 150 s, nothing
kept from before. Scored over the last 30 s as the yardstick scores. The anti-tone is taken as perfectly aimed at the
microphone, so this is generous, as the yardstick is. The yardstick was also recomputed counting nothing above 160 Hz
and above 300 Hz (throwaway script).

## Result (mean dB(A) off the whole sound)
| | Recordings with 1 dB or more | 3 dB or more | Mean |
|---|---|---|---|
| Yardstick, 90 to 1000 Hz | 74 | 28 | 3.41 |
| Yardstick, 90 to 300 Hz | 36 | 9 | 1.48 |
| Yardstick, 90 to 160 Hz (always-on's range) | 12 | 2 | 0.48 |
| Always-on | 8 | 2 | 0.30 |

Held out (25): 0.50 against a full yardstick of 3.51. Tuned on (49): 0.20 against 3.35. One recording louder by
0.5 dB or more, none stopped.

## What it means
- In its own range always-on is 0.2 dB short on average, which cannot be heard. The largest gaps are about 2 dB, on
  two recordings.
- The rest, about 3 dB on average and clearly audible, is above 160 Hz. There the app has no guess of what the ears
  get, so it plays nothing. That takes a measurement at the ears (ear mode, the phone or the sliders), not a better
  always-on.
- Nothing here says what the ears get between 90 and 160 Hz. Only a person can.
