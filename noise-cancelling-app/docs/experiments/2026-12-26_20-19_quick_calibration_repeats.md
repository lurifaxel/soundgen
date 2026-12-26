# Experiment: repeating the 2 s calibration, before and after its fixes

## Status
- `done`. 2026-12-26, the phone propped in one spot, 150 Hz from the other MacBook at volume 60, Mac volume 55.

## Purpose
The first check (20:08 note) had one run that came out louder. Find why, and repeat on the fixed versions.

## Why the earlier run was louder
`20261226-201410-108299`: the raw hold had no bump, and its level with our speakers silent was the same as in the good
runs. The left and right test turns were equally strong and both cancelled the noise to 0.04, so the solve could take
them for the silent pair (the delay half a round out). The noise it reported, 0.039, is that leftover, and the later
re-hold's factor of -2.3 says the same. axel did bump the phone, but that shows later, during the checks.

## Method
`live_cancel.py --ears --unattended <10 or 30> --volume 55`, repeatedly. Checks are of the left ear.

## Results
dB quieter on the left: 10 s, later (10 or 30 s), aimed again. "Built-in" is the check made while measuring, L and R.

| Run (`runs/live-ears/20261226-`) | Version | Built-in | Checks |
| --- | --- | --- | --- |
| `201923` | before PR 212 | | 16.7, 15.6, 9.2 |
| `202159` (`--pause 3`) | before PR 212 | | 17.7, 11.7, 7.4 |
| `202452` | PR 212 | 21, 21 | 6.5, 13.0, 14.4 |
| `202734` | PR 212 | 24, 24 | 10.1, 9.6, 6.8 |
| `203037` | PR 212 | 22, 13 | 9.0, 9.1, 11.1 (one stall) |
| `203319` | PR 212 | 24, 19 | 9.4, 10.4, 5.5 |
| `203602` | PR 212 | 19, 24 | 20.8, 19.1, 8.4 |
| `203857` | PR 213 | 27, 33 | 13.2, then the tone stopped |
| `204334` | PR 214 | 28, 25 | 10.8, 20.1, 23.4 |
| `204620` | PR 214 | 19, 10 | 18.2, 10.6, 10.6 |

- No fixed-version run came out louder while the tone played. The -12 dB at the end of `203857` and the two runs
  after it are invalid: the player on the other Mac had quit (an idle hour again).
- Later checks are often 10 dB or more below the built-in one. The two rounds within a check differ by up to 14 dB.

## Limits
One spot, one pitch, left ear only. Two runs on PR 214 are too few to say it is better. A moved phone was not tried.

## Decision
`keep` the fixed measuring. `tune` the following.

## Next Step
Trace the follower's phase and level in the seconds after the built-in check. Try a moved phone with axel.
