# Experiment: finding a nudged Mac at the short delay (simulated)

## Status
- `done` (simulation only)
- Start time: 2026-12-31 about 18:00 UTC
- End time:   2026-12-31 about 18:45 UTC (note written afterwards, from the printed results)

## Purpose
On the short buffer a slightly moved Mac was not noticed: the path settled, wrong, at 3 to 5 dB.

## Method
`always_on/spot_check.py`: after 15 s, then at most every 60 s, one anti-tone is turned down to 0.8 for about 2 s with
its hum held. The microphone must change by what the path says. Off by more than 0.6 twice running: whole check anew.
It waits while the runaway guard is wary, while a hum is lost and for a while after, and after a stall.

## Result (0.18 s delay, Mac moved by 1.3 in level and 45 degrees at 100 Hz)
| | Before | After |
|---|---|---|
| Kept setting, drop 60 s after the move (4 seeds) | 2 to 7 dB | 17 to 43 dB |
| No kept setting (4 seeds) | 1 to 11 dB | 9 dB |

- Takes up to about 50 s: the check comes once a minute.
- Settled drops with a correct path are unchanged. Recorded hums: no check anew caused by it.
- After any change, a probe that is less than clear is no longer used: the whole speaker test runs. This fixed rechecks
  that replaced one wrong path with another.
- A first version held the hum in a way that also reset the runaway guard. Four tests caught it; the guard now watches
  through a check as before.

## What only the Mac can say
Whether the dip is heard: for 2 s a hum 10 dB quieter is about 6 dB quieter, at most once a minute. And whether real
hums wander too much for the check (it then only costs rechecks of a few seconds).
