# Experiment: how near its limit is always-on on recorded hums (simulated)

## Status
- `done` (simulation only)
- Start time: 2026-12-31 about 17:00 UTC
- End time:   2026-12-31 about 17:20 UTC (note written afterwards, from the printed results)

## Purpose
axel asked to keep optimizing until close to the physical limits. Where is always-on farthest from them?

## Setup
`scripts/simulate_always_on_sounds.py`: the recordings in `sounds/` as the room of the made-up Mac, 0.94 s delay,
nothing known from before, aimed at the microphone. Drop in 90 to 160 Hz over the last 30 s of 90. The limit takes the
three loudest tones of each second out with hindsight; a steady tone can beat it. This is at the Mac's microphone:
what the ears get depends on the guess for the ears, which no simulation here can judge.

## Result
| Recording | App | Limit | Within 3 dB of settled at |
|---|---|---|---|
| buzz-150Hz | 45 dB | 33 dB | 26 s before, 14 s after |
| glide 120 Hz | 24 dB | 24 dB | 19 s |
| buzz-pump-100Hz | 9 dB | 10 dB | 14 s |
| transformer-120Hz | 10 dB | 14 dB | 22 s |
| machine-hum-120Hz | 7 dB | 10 dB | 34 s |
| freezer, fridge, fan, vent (little or nothing in the band) | 0 to 2 dB | 3 to 5 dB | - |

## What changed
A hum's own overtones no longer count as other sounds, so one with overtones is taken after 4 s instead of 16 s.

## Next
Time to start on several hums at once, then the depth on the transformer and machine hums.
