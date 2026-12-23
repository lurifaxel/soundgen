# Experiment: can the anti-tones spilling onto each other be caught before cancelling?

## Status
- `done`, in simulation only.
- Date: 2026-12-23.

## Purpose
Speakers that turn part of one tone into its harmonic made the ears much louder
([independent check](2026-12-23_11-15_runaway_fix_check.md)). How much the MacBook's distort is not
known, so the session measures it rather than assuming a size.

## Method
After the ear holds, every tone's anti-tone but one plays at the level cancelling will use, and
whatever that tone gains at the MacBook microphone, against the silence either side, is spill. Over
0.2 of the tone's noise, the cap on every anti-tone is halved from the loudest one and it is measured
again, at most twice. Anti-tones already under the cap keep their level, as they will when cancelling.

Tried in the rehearsal room (150 and 300 Hz, 6 seeds) with `rehearsal.HARMONIC` of the lower tone
coming out an octave up at level `HARMONIC_AT`, growing with the level, and the noise level
(`rehearsal.NOISE_LEVEL`) varied. Run through `cancel_at_ears`, keeping unsteady readings.

## Results
Reduction at the worse ear, in dB (below 0 is louder than nothing playing):

| Noise level | Harmonic | Without the check | With the check |
| --- | --- | --- | --- |
| 0.004 | 0 | 18 to 22 | 18 to 22 |
| 0.004 | 0.1 | -9 to -8 | 5 to 6, turned down |
| 0.004 | 0.3 | -16 | stops before cancelling |
| 0.012 | 0 | 8 | 8 |
| 0.012 | 0.1 | -3 to -2 | 3, turned down |
| 0.03 | 0.1 | 3 to 4 | 2, turned down |

At 0.012 and 0.3 the ear holds already stop the run, as the test tones are answered differently at
different levels.

## Decision
- `promote`.

## Conclusion
It turns a louder result into a smaller gain or a stop. It can cost a little where the distortion
would not have mattered. It only sees distortion that lands on another tone being cancelled.

## Next Step
On hardware, read `spill` in the report to learn how much the MacBook speakers really distort.
