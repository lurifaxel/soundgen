# Experiment: moving the aim when the ears were only measured with a phone

## Status
- `done`
- Date: 2026-12-23. Simulation only.

## Purpose
[Following a moving head](2026-12-23_05-45_following_a_moving_head.md) assumed that the noise and
speakers are known wherever the aim is. In the app they are known only where the phone was held.
What can the camera's movement be used for then?

## Hypothesis
A model of the head can move the measurement far enough to help.

## Control
The room and desk of [the ear simulation](2026-12-23_05-05_simulated_ears.md), two signals, 100
rooms. The head moves a set distance, a third as much up and down as sideways. Camera errors as in
[the tracking simulation](2026-12-23_05-20_simulated_ear_tracking.md), calibrated. The measurements
are exact.

## Variable
Keep the start's measurement; correct its speaker part with the head model; pick the nearest of 3
measured positions (start, 8 cm left, 8 cm right) or of 5 (also 8 cm forward and back); or measure
where the head is (not possible for a user).

## Primary Metric
Reduction over both ears in dB, median.

## Run Command
```bash
python -m noise_cancelling.simulate_reaim
```

About 5 minutes.

## Results
| Moved | Hz | Keep | Head model | Nearest of 3 | Nearest of 5 | Exact |
| --- | --- | --- | --- | --- | --- | --- |
| 5 cm | 200 | 13.9 | 13.8 | 13.9 | 14.4 | 32.7 |
| 5 cm | 300 | 10.3 | 10.7 | 10.8 | 11.7 | 25.0 |
| 10 cm | 200 | 10.0 | 9.5 | 10.2 | 14.7 | 33.2 |
| 10 cm | 300 | 6.5 | 6.7 | 7.3 | 12.3 | 22.6 |
| 10 cm | 500 | 3.9 | 3.6 | 4.5 | 8.9 | 27.9 |
| 15 cm | 200 | 7.2 | 6.2 | 7.7 | 9.9 | 60.0 |
| 15 cm | 300 | 3.9 | 4.1 | 5.1 | 8.1 | 31.8 |

## Decision
- `reject` the head model, `promote` measuring more positions

## Conclusion
The hypothesis is wrong: correcting with a head model gains nothing, since the echoes and the
noise at the new place are not in it. The camera helps once the ears have been measured at more
places: with 5 positions, about 5 dB more than keeping after a 10 cm move. Within 5 cm of the
start, keeping the first measurement is as good, and no camera is needed.

## Next Step
With hardware: first see that one measured position works at all. Then measure at a second one,
10 cm away, and switch by the camera.

## Notes
Five positions mean ten phone holds, and all of it again when the noise moves. Positions between
the measured ones are not interpolated. The 60 dB figures are the simulator's ceiling.
