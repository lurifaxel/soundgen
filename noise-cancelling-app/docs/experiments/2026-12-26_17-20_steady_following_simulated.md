# Experiment: a steadier follower for the ear mode, simulated

## Status
- `done`, simulated only. 2026-12-26.

## Purpose
Ear mode at 100 Hz went from 20.2 to 11.9 dB in three minutes (`2026-12-26_16-47_live_ears_100hz.md`), where the
hold test went from 22 to 19 dB (`2026-12-26_16-04_hold_without_the_phone.md`). See what differs, and do the same.

## What differed
The hold test turns a fixed command by the noise's turn, fitted over 10 s. Ear mode's `EarFollower` sets the
level from each reading, plays a ripple and dips, and corrects the speakers' paths from them. The anti-tone is
about 1.7 times louder than the noise at the MacBook microphone, so each misreading moves the command. In the
16:47 run's events the noise worked out at the microphone stayed at 0.0012 to 0.0013, while the command's size
kept moving (about 6% from one reading to the next, and at several moments half). That the fade comes from this
is a likely reading, not shown.

## Change
`solve/steady_follow.py`: after the first try, keep the level heard in silence and the paths, and follow only the
noise's turn, fitted over 10 s. A noise that stays outside 0.6 to 1.6 of that level for 5 readings is listened to
in silence again. `live_cancel.py --ears --adaptive` follows as before. The guided run is unchanged.

## Method
A two-speaker microphone model: anti-tone 1.7 times the noise at the microphone, 500 readings 0.6 s apart,
reading noise and path error added, 8 seeds, median. The figure is how close the command stays to the ideal one,
so it is a ceiling and not what a room gives.

## Results
| Reading noise | Path error | Path creep | `EarFollower` first / last 100 | `SteadyFollower` first / last 100 |
| --- | --- | --- | --- | --- |
| 3% | 0 | 0 | 23.9 / 24.0 dB | 32.5 / 32.9 dB |
| 5% | 5% | 0 | 19.5 / 19.8 dB | 24.0 / 23.7 dB |
| 5% | 10% | 0 | 16.5 / 17.2 dB | 21.0 / 20.9 dB |
| 5% | 5% | 0.3% | 17.1 / 17.5 dB | 22.3 / 25.5 dB |
| 15% | 5% | 0 | 4.3 / 5.6 dB | 18.4 / 19.2 dB |

The model does not reproduce the fade: neither follower gets worse over time in it. It only shows that the steady
one stays closer. The tests of ear mode in the made-up room pass with it.

## Decision
`tune`

## Next Step
On the Macs, at 100 Hz: `python scripts/live_cancel.py --ears --unattended 180 --volume 55 --max-tones 1`, and the
same with `--adaptive` to compare.
