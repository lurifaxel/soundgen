# Experiment: blending measurements from a few head positions

## Status
- `done`
- Date: 2026-12-23. Simulation only.

## Purpose
[Re-aiming after one measurement](2026-12-23_06-05_reaiming_after_one_measurement.md) showed that
the camera helps once the ears are measured at several places, and picked the nearest. Is it better
to blend them, and does that survive measurement errors?

## Hypothesis
A straight line through the measurements along each direction beats the nearest one.

## Control
As in that experiment: 100 rooms, two signals, camera errors included. "With errors": each level and
phase read at an ear is off by 4%, and each measured position by 2 cm in each direction.

## Variable
Nearest or blend; 3 positions (start, 8 cm left, 8 cm right) or 5 (also 8 cm forward and back).

## Primary Metric
Reduction over both ears in dB, median.

## Run Command
```bash
python -m noise_cancelling.simulate_reaim
python -m noise_cancelling.simulate_reaim --reading-error 0.04 --place-error-cm 2
```

## Results
With errors. "Exact" is measured where the head is, without errors.

| Moved | Hz | Keep | Nearest of 5 | Blend of 3 | Blend of 5 | Exact |
| --- | --- | --- | --- | --- | --- | --- |
| 0 cm | 200 | 14.7 | 14.7 | 17.3 | 19.3 | 31.6 |
| 0 cm | 300 | 13.2 | 13.2 | 15.3 | 17.5 | 32.4 |
| 5 cm | 200 | 12.2 | 12.1 | 12.7 | 15.9 | 32.7 |
| 5 cm | 300 | 9.5 | 10.7 | 9.6 | 13.8 | 25.0 |
| 10 cm | 200 | 9.2 | 12.6 | 9.9 | 13.1 | 33.2 |
| 10 cm | 300 | 6.6 | 9.7 | 6.6 | 11.1 | 22.6 |
| 10 cm | 500 | 3.5 | 6.5 | 3.8 | 7.5 | 27.9 |
| 15 cm | 300 | 4.1 | 6.8 | 5.1 | 8.4 | 31.8 |

Another seed gave the same order for blend of 5 over nearest of 5 at 5 to 15 cm, by 0.8 to 3.1 dB.

With exact measurements, blend of 5 gives 15.5 dB against 11.7 for nearest of 5 at 300 Hz after
5 cm. It is worse than keeping when the head has not moved at all (20.5 against 32.4 dB), because
the line does not pass through every measurement.

## Decision
- `promote`

## Conclusion
Blend the five. With errors it was as good as or better than every other way at each distance,
also without moving, where it averages out reading errors. Three positions side by side do
little, since the head also moves back and forth. Errors of this size cost much of what the
simulator promises with exact readings.

## Next Step
Wire `solve/ear_positions.py` into the ear session. A sound field model that needs fewer holds looked
possible in a first study, with a modest gain; it waits until one measured position works on hardware.

## Notes
The measured positions are where the user was asked to sit, not where the camera saw them. The
error sizes are guesses. The model study is not in this repository: with 8 holds it did about as well
as nearest of 5 (10 holds), 0.2 to 0.9 dB better in the median room after 10 cm, with 2 cm and 4%
errors and a head unlike the model.
