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

## Built
`python scripts/by_ear.py` (`noise_cancelling/by_ear.py`), its own script: nothing else changes. Space switches
between before and new, y keeps the new one, n goes back. The MacBook microphone follows the noise as in ear mode.
`tests/test_by_ear.py`: in the made-up room, 60 answers give 8 and 13 dB at the two ears. Left alone afterwards,
the anti-tone drifts until the follower moves it: what is left at the ears then swings between about 6 and 2 dB.

## Limits
- The replay takes each run's measurement as the truth: no measuring error, no head movement, one desk, and the
  noise from the other Mac near it. Made-up rooms are harsher; a hum from the kitchen is likely nearer to those.
- How well a person judges "quieter" is assumed (1 dB). One tone at a time; other tones sounding may make it harder.
- A tone that is faint to the person cannot be tuned. Nothing has been heard yet.

## Decision
`promote` to one real try. Off by default: only `scripts/by_ear.py` runs it.

## Conclusion
At 100 and 150 Hz it should work: 6 dB or more at both ears in the median made-up room, and 13 dB on axel's
measured ears, after 20 to 40 answers (1 to 3 minutes a tone). From 200 Hz up it does not reach 6 dB in made-up
rooms. Guessing the ears from other measurements does not get there.

## Next Step
The real test, about 5 minutes, no phone: play `sounds/buzz-150Hz.wav` on the other Mac, run
`python scripts/by_ear.py`, answer about 30 times, then press `o` a few times and say what is heard. If it sounds
clearly quieter, check with the phone at each ear.
