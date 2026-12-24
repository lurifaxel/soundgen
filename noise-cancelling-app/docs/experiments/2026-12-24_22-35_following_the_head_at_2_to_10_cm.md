# Experiment: how much camera aiming wins back after a head move, simulated

## Status
- `done`. Simulation only: nothing was played.
- Start time: 2026-12-24:22-35 UTC
- End time:   2026-12-24:22-50 UTC

## Purpose
[Fine-tuning at the ear](2026-12-24_22-05_fine_tuning_at_the_ear.md) showed that head position is the
limit. How much does aiming by camera win back, from geometry alone or from measured positions, and at
how many positions must the phone be held?

## Hypothesis
With 5 measured positions, blended, a camera 1 to 3 cm off gains at least 3 dB after a 5 cm move at
200 to 500 Hz. Geometry alone does not.

## Control
[`simulate_reaim`](2026-12-23_07-20_blending_measured_positions.md): 100 rooms, two signals, readings
off by 4%.

## Variable
Way of aiming; head move 2, 5, 10 cm; camera error 1 or 3 cm (also on the stored positions).

## Primary Metric
Extra reduction over both ears against keeping the first measurement, median dB.

The measured ears from the person's runs that evening are not in the repo, so the rooms are simulated.

## Run Command
```bash
python -m noise_cancelling.simulate_reaim --frequencies 100 200 300 500 800 --moved-cm 2 5 10 \
    --reading-error 0.04 --camera-error-cm 1 --place-error-cm 0.58
```
And with `--camera-error-cm 3 --place-error-cm 1.73`; `--moved-cm 0` for the no-movement baseline.
About 7 minutes, both at once.

## Results
Gain in dB over keeping the first measurement, median room, blend of 5 positions. Camera off by
1 cm / 3 cm:

| Moved | 100 Hz | 200 Hz | 300 Hz | 500 Hz | 800 Hz |
| --- | --- | --- | --- | --- | --- |
| 2 cm | 1.1 / 0.4 | 5.0 / 2.4 | 3.7 / 1.4 | 3.6 / 2.0 | 3.0 / 0.5 |
| 5 cm | 0.8 / 0.2 | 6.0 / 3.2 | 5.8 / 3.7 | 5.4 / 3.1 | 7.7 / 4.0 |
| 10 cm | 2.5 / 1.9 | 5.0 / 3.8 | 5.4 / 4.9 | 5.2 / 3.6 | 6.5 / 5.5 |

What a move costs without the camera (camera 1 cm case), and what is left:

| | 100 Hz | 200 Hz | 300 Hz | 500 Hz | 800 Hz |
| --- | --- | --- | --- | --- | --- |
| Head not moved, first measurement | 12.8 | 17.5 | 15.9 | 17.2 | 14.5 |
| Moved 5 cm, kept | 10.7 | 13.4 | 10.5 | 8.1 | 4.0 |
| Moved 5 cm, blend of 5 | 11.5 | 19.4 | 16.3 | 13.5 | 11.7 |
| Moved 10 cm, kept | 8.9 | 10.0 | 6.7 | 4.0 | -0.7 |
| Moved 10 cm, blend of 5 | 11.4 | 15.0 | 12.1 | 9.2 | 5.8 |

- **Geometry alone** (one measurement moved by a model of the head) gains nothing: -1.9 to +0.4 dB.
- **Three positions** side by side gain 1.6 dB at most, because the head also moves back and forth.
- **Five positions** are needed: 10 phone holds instead of 2. At 200 to 300 Hz and 5 cm they win back
  all that the move cost (blending also averages out reading errors), at 500 to 800 Hz 60 to 75%. At
  10 cm, about 40 to 70% from 200 Hz up.

## Decision
- `promote`

## Conclusion
The hypothesis holds: 3.1 to 6.0 dB after a 5 cm move at 200 to 500 Hz. Geometry alone does not help.
At 2 cm the gain needs a camera closer to 1 cm than 3 cm, and at 100 Hz there is little to win.

## Next Step
Use what is built: `first_run.py --positions 5` already measures and blends five positions, and has
only run in the made-up room. After milestone 1, check the camera against a ruler, then run it.

## Notes
The 4% reading error is a guess. The camera's error is taken as random, the same size for the stored
positions and the movement, with no delay while moving. The noise must not move between the holds and
the listening.
