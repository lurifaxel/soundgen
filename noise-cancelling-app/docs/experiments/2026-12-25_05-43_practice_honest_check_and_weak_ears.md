# Practice runs: an honest ear check, and can a weak ear be helped?

## Status
- `done`. Simulation only (`scripts/practice_trials.py --modes plain`), no sound played.
- 2026-12-25, about 03:50 to 05:45 UTC. Follows the
  [100 runs note](2026-12-25_03-39_practice_plain_and_quick_100_runs.md).

## 1. Why the app showed more passes than were real
Before: 82 runs shown as 6 dB at both ears, 72 by the simulated truth; of the 82, 67 were real.

The check read each ear once. That reading matched the truth at that moment, but the moment was often much
better than the run's average: 2.3 dB more at the middle, over 10 dB in one case in ten.

Change (PR 110): three readings per ear, each after following anew, levels averaged. Each ear is told as
`passes 6 dB` (every reading at or over it), `too close to call`, or `below 6 dB`.

On 100 runs, both ears together:

| Shown as | Runs | Really 6 dB at both |
| --- | --- | --- |
| passes | 68 | 66 |
| too close to call | 20 | 8 |
| below | 12 | 1 |

The cost is about 20 s on a run of about 176 s. The truth itself rose from 72 to 75, which is likely the longer
steady cancelling being counted, not better cancelling.

## 2. Weak ears
- **The anti-tone level is not the problem.** In 20 of 25 failing runs the calibration allowed 20 dB or more
  at both ears with the chosen aim. An aim that favours the worse ear would differ in only 5.
- **A warning to move the Mac was not shipped.** The desk cannot say how much moving would help, so no gain
  can be shown. As a predictor it is weak too: "speakers under 1.6 times the noise" warns in 24 runs, of
  which 13 fail, and misses 12 failures.
- **Correction settings.** Against the same 25 failing and 25 passing runs: a full step (1.0) changed nothing,
  a longer reading window (0.5 s) broke more than it fixed. On all 100 runs:

| Setting | Seeds 1 to 100 | Seeds 101 to 200 |
| --- | --- | --- |
| as it is | 75 | 73 |
| pitch correction gain 0.15 instead of 0.3 | 79 (5 gained, 1 lost) | 75 (3 gained, 1 lost) |
| step 0.45 instead of 0.7 | 77 (3 gained, 1 lost) | not run |

## Decision
- Ship the honest check. Ship nothing for weak ears: 2 to 4 more runs in 100 is not a clear gain, the best of
  four settings was picked on the first seeds, and the pitch gain also decides how a real drifting hum is
  followed, which the desk only guesses at.

## Next
After a live run, compare the three readings per ear with each other. If they spread as on the desk, try the
pitch gain of 0.15 on the recorded run.
