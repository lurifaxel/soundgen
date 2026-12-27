# Experiment: no phone as a choice in the app, and can saved measurements give a better start by ear?

## Status
- `done`, simulation and saved measurements only. 2026-12-27, about 09:22 to 09:55 UTC. Nothing was played.

## Purpose
axel asked for software-only work. Bring [the way by ear](2026-12-26_22-55_find_the_anti_tone_by_ear.md) into the
user app, and see whether saved ear measurements with the camera's head position need fewer answers or reach
above 200 Hz.

## Built
Where the app asks for the phone there is now "No phone? Do it by ear" (`user_mode/by_ear_screens.py`): 1 (the best
so far) and 2 (the new one) play in turn, 3 s each, and there are two buttons. After 10 answers it stays quiet and
offers 5 more. Not offered in bed mode, as it has none of the night's limits. Rehearsed on the fake desk
(`tests/test_user_mode.py`); the screens have not been looked at on a display.

## Does head position explain what an ear needs?
The 6 saved runs of 26 December at axel's ears with a speaker test and camera events (150 Hz). `k` is what suits
both ears, against cancelling at the MacBook microphone. Head positions from the face points (`see/pose.py`,
uncalibrated).

- `k` was 1.5 to 3.3 times, at 29 to 49 degrees. Runs with the head within 1 cm of each other differed by
  2.4 against 3.3, so position does not explain it.
- With no listener, worse-ear dB from the other runs: their median 8.1 (4 of 6 with 6 dB), the run with the
  nearest head 7.4 (4 of 6), the run's own measurement 18.0.

## Above 200 Hz: two knobs with saved speaker paths (simulated)
A throwaway script, 100 made-up rooms a pitch. The phone measured the speakers' paths to each ear earlier; the
noise is new. The listener tunes what each ear gets, 5 answers at a time, attending to that ear. Paths are off by
10% (25% is about a head 3 cm away). Median worse-ear dB (share of rooms with 6 dB at both):

| Hz | 20 answers | 40 answers | 40, paths off 25% |
| --- | --- | --- | --- |
| 100 | 1.0 (25%) | 2.5 (36%) | 4.1 (41%) |
| 200 | 6.7 (55%) | 10.5 (69%) | 8.3 (65%) |
| 300 | 7.7 (61%) | 9.9 (72%) | 8.2 (63%) |
| 450 | 9.4 (64%) | 13.9 (75%) | 11.3 (72%) |

One knob, for comparison, stops at what its best setting gives: 7.8 dB at 200 Hz, 4.9 at 300, 0.3 at 450. Choosing
the speakers' mix from the saved paths does not raise that.

## Limits
The head comparison is 6 runs, one desk, one pitch. The two-knob listener judges one ear by itself, which a person
may manage less well; judging both gave 1 to 3 dB less. It needs paths measured at that very pitch.

## Decision
`keep` the app choice. `discard` head position as a starting guess. The two-knob way is not built.

## Conclusion
The camera does not give a better start. What was found last time is already offered first. Saved speaker paths
would let a listener reach 6 to 10 dB from 200 to 450 Hz, but only at a pitch the phone has measured before, with
about 20 answers: for a hum that has moved or changed, not for a new one.

## Next Step
The real test of the way by ear at 150 Hz, now in the app: `python scripts/quiet.py --first-time`, choose "No phone".
If it works, offer the two-knob way on "Still hear it?" where ear mode's saved paths fit the pitch.
