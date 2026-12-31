# Experiment: a kept tone starts as soon as its probe passes (simulated)

## Status
- `done` (simulation only; no real hardware, which is away since 2026-12-30)
- Start time: 2026-12-31 about 16:20 UTC
- End time:   2026-12-31 about 16:50 UTC

## Purpose
axel asked to optimize what we have. Real starts with a kept setting took 10 to 11 s to 6 dB.

## Hypothesis
Waiting 1 s after a passed probe and then fading in over 2.5 s is most of the avoidable delay. Playing in full as soon
as the probe passes saves about 3 s.

## Setup
`scripts/simulate_recovery.py start`: made-up Mac, 0.94 s delay, one hum, three noise seeds.

## Result
| Start | 6 dB | 9 dB |
|---|---|---|
| Kept tone, before | 9 s | 9 s |
| Kept tone, after | 6 s | 6 s |
| New tone, unchanged by the first step | 16 s | 17 s |
| New tone, also played at once when its full test is sure | 14 s | 14 to 15 s |

- A first try lost the hum for a second right after starting: the microphone still heard the probe, and the app took
  that as the hum. The hum is now not followed until the probe has died out.
- Trying to find the hum from 1 s of sound instead of 2 gained 1 s but sometimes left only 5 to 9 dB, so it was not
  kept.
- After a check anew the tone still fades in: playing at once made the moved-Mac case end silent.
- The recovery cases are unchanged.

The second step applies the same to a new tone whose full speaker test spread at most 0.15; a less sure one still fades in and is corrected. Recovery times are within 2 s of before.

## Limits
The tone now comes in within 0.1 s instead of over 2.5 s. Loudness limit and runaway stop are unchanged. Whether the
quick onset is audible as a click or thump only a real run can say.

## Next: the one short real test (about 3 minutes, when the hardware is back)
Noise on as usual, Mac where it stood last, then `./.venv/bin/python scripts/always_on.py`.

1. When it says it is playing, is it quieter, and was the onset pleasant (no click or thump)?
2. Move the Mac a hand's width sideways. Listen for 1 minute: it should say it is checking the speakers again, and
   get quiet again by itself.
3. Stop it, start it again. This start uses the kept tone and should be quiet within about 10 s.

The log in `runs/always-on/` gives the start and recovery times, so only the three answers are needed from the listener.
