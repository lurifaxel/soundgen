# Experiment: does following the ears help when the head moves?

## Status
- `done`
- Date: 2026-12-23. Simulation only.

## Purpose
Step 2 of [ear tracking](../paths/ear-tracking.md): with the camera's errors and a head that
moves, does following beat not following by at least 3 dB at 300 Hz?

## Hypothesis
It does once the head has moved more than the camera is off.

## Control
The room, desk and MacBook of [the ear simulation](2026-12-23_05-05_simulated_ears.md), two
signals, 100 rooms and noise positions. The head moves a set distance in a random direction and
turns up to 20 degrees. The camera's errors are those of
[the tracking simulation](2026-12-23_05-20_simulated_ear_tracking.md).

## Variable
Aim at the start, at where the camera says the ears are, at the start plus the movement the camera
saw, or at the true place. Calibrated (distance to the eyes and lid angle) or not.

## Primary Metric
Reduction over both ears in dB, median.

## Run Command
```bash
python -m noise_cancelling.simulate_following
python -m noise_cancelling.simulate_following --uncalibrated
```

About 4 minutes each.

## Results
At 300 Hz.

| Moved | Not following | Camera's place | Camera's movement | Camera's movement, uncalibrated | Exactly |
| --- | --- | --- | --- | --- | --- |
| 0 cm | 32.4 | 15.3 | 20.4 | 21.0 | 32.4 |
| 5 cm | 9.6 | 16.7 | 20.4 | 19.4 | 28.1 |
| 10 cm | 6.0 | 16.3 | 21.5 | 18.8 | 26.9 |
| 20 cm | 2.2 | 15.7 | 20.5 | 16.2 | 23.5 |

Camera's place, uncalibrated: 8 to 9 dB at every distance.

Gain from following the movement over not following, calibrated:

| Moved | 150 Hz | 200 Hz | 300 Hz | 500 Hz |
| --- | --- | --- | --- | --- |
| 5 cm | 5.2 | 11.5 | 10.8 | 13.9 |
| 10 cm | 8.1 | 12.5 | 15.5 | 15.3 |
| 20 cm | 11.7 | 17.6 | 18.3 | 17.5 |

Another seed (`--seed 2`) gave 10.7, 15.4 and 15.7 dB at 300 Hz for 5, 10 and 20 cm.

## Decision
- `promote`

## Conclusion
Following passes the 3 dB bar from 5 cm of movement. Follow the camera's **movement** from where
the anti-noise was set up, not its absolute place: what the camera gets wrong about this person
stays much the same and cancels. That works without any calibration.

## A dead zone does not pay
Would it help to ignore small movements? Same setup, 60 cases, calibrated; the aim stays at the start
while the camera sees less than the dead zone. Median in dB at 200 Hz (300 Hz):

| Moved | Follow always | Dead zone 2 cm | 3 cm | 4 cm | 6 cm |
| --- | --- | --- | --- | --- | --- |
| 0 cm | 25.6 (20.7) | 29.1 (21.2) | 29.1 (21.2) | 29.1 (21.2) | 29.1 (21.2) |
| 2 cm | 25.3 (18.0) | 24.3 (17.5) | 20.2 (16.3) | 17.6 (14.1) | 16.7 (13.2) |
| 4 cm | 24.3 (19.7) | 24.3 (19.7) | 24.3 (19.7) | 21.9 (19.3) | 16.0 (12.3) |

A dead zone helps only a head that has not moved at all, and costs more than it gives from 2 cm on.
So follow always. (These 60 cases are not those of the table above, so the 0 cm figures differ.)

## Next Step
With hardware: compare the
camera's reported movement with a ruler.

## Notes
These are upper limits. The noise and speakers are taken to be known exactly wherever the aim is,
which the app cannot do. The large figures at 0 cm with no error (32 dB and more) come from that.
Delay between the head moving and the sound following is not simulated. The camera errors assume
the face is found in every frame.
