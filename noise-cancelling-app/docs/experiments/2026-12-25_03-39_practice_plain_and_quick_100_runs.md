# Practice runs: the plain run and the quick mode, 100 desks each

## Status
- `done`. Simulation only (`scripts/practice_trials.py`), real reference recordings, no sound played.

## Purpose
Which of the two should be run first in the morning, and what most often stops either from reaching 6 dB.

## Setup
`python scripts/practice_trials.py --runs 100`. What varies per seed is listed at the top of
`noise_cancelling/practice/trials.py`: ear strength, phone noise, how you sit and hold the phone, stalls, and
the hum's pitch, wander and level. The ranges are judged from 2026-12-24's recordings, not fitted to them.

Success means the run reached its end and the simulated truth is 6 dB or more at both ears.

## Results

| | Plain (`--max-tones 1`) | Quick (`--quick left`) |
| --- | --- | --- |
| Reached cancelling | 100 | 100 |
| 6 dB at both ears, truth | 72 | 9 |
| 6 dB at both ears, as the app reports | 82 | 23 |
| Left ear 6 dB or more | 90 | 56 |
| Ended early | 0 | 10 (an ear made louder) |

Reasons for the plain run's 28 failures, found by running each again with one variation taken away (they
overlap):

| Taken away | Failures that then pass |
| --- | --- |
| Weak ears (both at least a quarter of the Mac microphone's) | 23 |
| Hum wander, and hum louder than measured | 17 |
| Phone slips | 4 |
| Phone noise | 4 |
| Sitting differently | 1 |

In most failures the anti-tone was at or near its limit (share 0.9 to 1.0) at volume 40. The limits were left.

The quick mode's 91 failures: 47 only at the right (far) ear, 42 at both, 2 only at the left. Of 27 run again,
taking a variation away rescued at most 1. With nothing varied the desk gives about 8 and 4 dB, so the far ear
is the mode's own limit here. That rests on the desk's guess of how the spot beside the ear relates to the ears.

## Found and fixed
A sound stall during the quick mode's speaker test or hold ended the run. It is now redone (PR 102).

## A mistake on the way
The first count ran several trials in one process, so changes piled up between them (it gave the quick mode 2 of
100). `practice_trials.py` now gives each trial its own process. The numbers above are from the rerun.

## Decision
- Run the plain run first. Try the quick mode after, and only for the near ear (`--near-only`) if the far one fails.
