# A quieter start on a saved calibration (from saved logs and simulation)

No new sound.

## Why a test is still needed

The speakers' phase at the MacBook microphone, run against run: -1.45, 0.14, -2.29, 0.80, 0.24, 1.13, -0.47,
-1.48, -0.79, 1.35, 1.41 rad. The delay is another one at every start, so a saved anti-tone played unheard could
come out at any phase, up to twice the hum at the ears.

## How short and quiet it can be

The full test's readings at 150 Hz of each run, rebuilt with a quieter and shorter test (same noise, the speakers'
part scaled), against the full test. Share further than the 0.05 allowed for reuse:

| turns (0.7 s each) | a third of the level | half | two thirds | full |
|---|---|---|---|---|
| 5 | 60% | 40% | 24% | 4% |
| 9 | 23% | 7% | 0% | 0% |

## Changed

A start with a calibration saved for the pitch plays 9 turns at two thirds of the level, faded, and asks nothing of
the person. If it does not fit, the ordinary test follows. The user mode's own two-round test, merged meanwhile
(PR 237), is now this one, so it is shared by both modes.

At two thirds the 9 turns came out too far from the full test 0 times in 30; half the level did so 2 times, which
would each cost a loud 9 s test. 5 turns at full level (3.5 s) did so 2 times in 45: the next cut, if speed matters
more than loudness.

Simulation and the rehearsal pass. Not tried with sound. The biggest delay left at the start is the listening for
the hum.
