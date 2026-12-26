# Experiment: can the ears be quieted with no phone at all, the listener saying what is quieter?

## Status
- `done`, simulation and replay of saved measurements. 2026-12-26, about 22:45 to 23:10 UTC. Nothing was played.

## Purpose
axel asked for new things to investigate. The first: cancel a low hum without ever measuring with the phone.
[With nothing but assumptions](2026-12-26_19-10_sweep_built_and_no_phone.md) that gave 0 to 3 dB.

## Hypothesis
If the listener turns the anti-tone's level and timing and keeps what sounds quieter, both ears get 6 dB quieter
in the median case, because at low pitches one anti-tone from both speakers can suit both ears.

## Method
- `python -m noise_cancelling.simulate_by_ear`: 200 made-up rooms a pitch, noise anywhere at least 1 m from the
  head. Two knobs (one signal on both speakers), `solve/by_ear_search.py`. The made-up listener compares each
  change with the best so far, both ears together, misjudges by 1 dB (standard deviation), hears no difference
  30 dB under the noise; the noise creeps 2 degrees a comparison.
- `python -m noise_cancelling.replay_by_ear RUN...`: the same listener on the noise and speaker paths that 19 runs
  of 26 December with the phone at axel's ears had saved (ear mode and the user app; 14 of them at 150 Hz had a
  measurement). Saved runs come from `runs/live-ears/` and `runs/user/`; which were at a real ear is read from the
  notes, as no run logs it.

## Results, simulated rooms
dB at the worse ear, median (share of rooms with 6 dB at both ears):

| Hz | Mac microphone alone | Best setting there is | 20 answers | 40 answers | 80, four knobs |
| --- | --- | --- | --- | --- | --- |
| 100 | 0.7 (2%) | 10.1 (70%) | 7.3 (56%) | 7.6 (59%) | 7.7 (57%) |
| 150 | 0.0 (1%) | 12.5 (74%) | 6.1 (50%) | 7.5 (54%) | 6.7 (52%) |
| 200 | -0.9 (0%) | 7.8 (57%) | 4.1 (42%) | 4.5 (43%) | 4.3 (42%) |
| 300 | -1.0 (0%) | 4.9 (44%) | 2.7 (26%) | 2.5 (29%) | 4.1 (38%) |

At 40 answers, 100 / 150 / 200 / 300 Hz:
- Misjudging by 0.5 dB: 8.1 / 8.0 / 4.2 / 3.0. By 2 dB: 6.5 / 6.1 / 3.5 / 1.8. By 3 dB: 5.2 / 2.7 / 2.6 / 0.7.
- Creep of 8 degrees a comparison: 5.6 / 4.7 / 3.7 / 2.0, and more answers then make it worse.
- Speakers only 6 dB above the noise (not 15): 2.4 / 4.5 / 4.2 / 2.3.

## Results, replayed on axel's measured ears
| | 150 Hz (14) | 300 Hz (3) | 450 Hz (2) |
| --- | --- | --- | --- |
| 20 answers | 13.2 dB (99%) | 11.5 dB (99%) | 6.6 dB (52%) |
| 40 answers | 14.1 dB (100%) | 11.7 dB (100%) | 7.1 dB (52%) |
| 40 answers, misjudging by 3 dB | 12.9 dB (93%) | 10.7 dB (91%) | 5.9 dB (47%) |

With nobody answering, over the 9 of these runs that had their own speaker test (10 tones):
- Cancel at the Mac microphone: 1.7 dB, no run with 6 dB at both ears.
- Use what the other runs measured at the same pitch (same desk and noise source): 5.7 dB, 44% with 6 dB.

The best setting of the two knobs, with no listener, gets 15 to 19 dB at 150 and 300 Hz at the worse ear in the three
runs with the three-tone buzz and axel's ears.

## Fewer answers (23:00 to 23:45 UTC)
axel's coordinator thread asked how few answers it can take; 30 to 40 is too many. The same made-up listener,
compared with a throwaway script (not kept), on a first version of the new search. dB at the worse ear at 5 / 10 /
20 / 40 answers; for steering by hand (two directions, one swept at a time), at 10 / 20 / 40 / 80 s:

| Way | axel's ears | rooms 100 Hz | rooms 150 Hz | rooms 200 Hz |
| --- | --- | --- | --- | --- |
| step search (the first version) | 5.7 / 12.6 / 14.7 / 13.7 | 4.0 / 6.7 / 7.6 / 7.6 | 1.5 / 4.0 / 5.8 / 7.6 | 1.9 / 3.4 / 4.0 / 4.6 |
| step search, step 3 times larger | 7.5 / 9.2 / 13.8 / 14.5 | 5.0 / 6.6 / 8.2 / 8.4 | 3.0 / 6.3 / 8.9 / 8.7 | 0.1 / 2.9 / 4.4 / 4.8 |
| quietest of three at a time | 8.0 / 12.8 / 14.8 / 14.8 | 5.8 / 7.7 / 8.4 / 8.3 | 4.9 / 7.4 / 8.2 / 8.6 | 2.4 / 4.4 / 4.6 / 4.0 |
| most telling question (Bayesian) | 9.0 / 13.4 / 15.1 / 14.2 | 6.0 / 8.1 / 8.2 / 8.3 | 4.7 / 7.8 / 7.9 / 7.7 | 3.1 / 4.8 / 4.9 / 4.8 |
| steering by hand | 3.9 / 13.2 / 14.7 / 14.8 | 2.9 / 8.0 / 8.1 / 8.2 | 1.5 / 8.0 / 8.6 / 8.9 | 0.6 / 4.9 / 5.7 / 5.0 |

- The best setting is far from where the first version started: several times the one that cancels at the MacBook
  microphone (1.5 to 6 times on axel's ears; median 3 to 5 in made-up rooms, sometimes 20).
- A quietest-of-three answer takes longer than a yes or no. Steering by hand needs a window and rests on a guess
  of how a person steers. The Bayesian question needs neither.
- Starting from what other runs measured (axel's desk): 12.0 dB after 5 yes or no answers. That needs the same
  noise on the same desk, so the app now keeps what was found and offers it first next time.
- Asking only about timing or level first was not tried: the Bayesian search chooses that itself.

`solve/by_ear_search.py` is now the Bayesian search, with places up to 30 times the Mac's setting. Final numbers,
`simulate_by_ear` (dB at the worse ear, share of rooms with 6 dB at both), judging by 1 dB:

| Hz | 5 answers | 10 | 20 | 40 |
| --- | --- | --- | --- | --- |
| 100 | 5.2 (45%) | 8.6 (67%) | 8.2 (66%) | 8.2 (64%) |
| 150 | 4.8 (40%) | 8.7 (66%) | 9.4 (66%) | 8.9 (66%) |
| 200 | 3.3 (24%) | 5.3 (45%) | 5.4 (46%) | 4.9 (45%) |
| 300 | 2.2 (20%) | 3.3 (33%) | 3.5 (34%) | 3.2 (30%) |

Judging by 3 dB:

| Hz | 5 answers | 10 | 20 | 40 |
| --- | --- | --- | --- | --- |
| 100 | 4.0 (34%) | 6.4 (53%) | 7.4 (58%) | 8.3 (62%) |
| 150 | 2.9 (29%) | 5.0 (44%) | 7.3 (56%) | 8.7 (62%) |
| 200 | 1.3 (17%) | 2.7 (32%) | 4.0 (42%) | 5.0 (46%) |
| 300 | 0.7 (14%) | 1.4 (21%) | 2.1 (30%) | 2.2 (30%) |

`replay_by_ear` on the 9 runs with their own speaker test (9 tones at 150 Hz, 1 at 300 Hz): at 150 Hz 7.4, 13.4,
16.0 and 15.4 dB after 5, 10, 20 and 40 answers (99% with 6 dB from 10); judging by 3 dB, 5.9, 12.2, 14.9, 14.6.

## Built
`python scripts/by_ear.py` (`noise_cancelling/by_ear.py`), its own script: nothing else changes. Space switches
between the best so far and the new one, y says the new one is quieter, n that it is not. The MacBook microphone follows the noise as in ear mode.
`tests/test_by_ear.py`: in the made-up room, 15 answers give 7 and 15 dB at the two ears. Left alone afterwards,
the anti-tone drifts until the follower moves it: what is left at the ears then swings between about 6 and 2 dB.

## Limits
- The replay takes each run's measurement as the truth: no measuring error, no head movement, one desk, and the
  noise from the other Mac near it. Made-up rooms are harsher; a hum from the kitchen is likely nearer to those.
- How well a person judges "quieter" is assumed (1 dB). One tone at a time; other tones sounding may make it harder.
- A tone that is faint to the person cannot be tuned. Nothing has been heard yet.

## Decision
`promote` to one real try. Off by default: only `scripts/by_ear.py` runs it.

## Conclusion
About 10 answers, half a minute to a minute, do what 40 to 80 did: 6 dB or more at both ears in the median
made-up room at 100 and 150 Hz, and 13 dB on axel's measured ears. From 200 Hz up made-up rooms stay under 6 dB.
The tables above "Fewer answers" are the first version's. Guessing the ears from other measurements alone does
not get there.

## Next Step
The real test, about 2 minutes, no phone: a 150 Hz tone from the other Mac (the noise player's "Other pitch"),
`python scripts/by_ear.py`, about 10 answers, then `o` a few times and say what is heard. If it is clearly
quieter, check with the phone at each ear.
