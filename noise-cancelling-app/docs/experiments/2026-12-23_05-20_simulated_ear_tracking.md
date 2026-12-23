# Experiment: where the camera says the ears are, simulated

## Status
- `done`
- Date: 2026-12-23. Simulation only: no camera, no images, no people.

## Purpose
Find out how far off ear positions from the MacBook camera could be, and what has to be
measured to bring them within about 3 cm, the figure the ear simulation suggests aiming for.

## Hypothesis
The distance to the screen is the weak direction, because one camera cannot tell face size from
distance.

## Control
The tracker fits an average face to 17 rigid points of it. Each case is another person, head
position (40 cm across, 27 cm deep, 16 cm high) and turn (35 degrees left and right).

Spreads, one standard deviation, all estimates and none measured:

| Unknown to the tracker | Spread |
| --- | --- |
| Face size | 5% |
| Face shape, each point and direction | 3 mm |
| Ears relative to the face | 5 to 8 mm |
| Where a face point is seen in the image | 1.5 pixels |
| Camera field of view | 5% |
| Lid angle | 5 degrees, or 1 degree when it is read or typed in |
| The distance a person measures for calibration | 1 cm |

## Variable
What is measured once: nothing, the distance between the pupils, the distance from the camera to
the eyes, or both. And whether the lid angle is known.

## Primary Metric
Distance between the reported and the true ear, both ears, 500 cases.

## Run Command
```bash
python -m noise_cancelling.simulate_tracking
```

## Results
In cm.

| Measured once | Lid angle | Median | 9 in 10 within | Across | Depth | Up |
| --- | --- | --- | --- | --- | --- | --- |
| nothing | assumed | 6.7 | 12.0 | 0.5 | 3.5 | 4.1 |
| pupil distance | assumed | 6.5 | 12.4 | 0.5 | 3.5 | 4.3 |
| distance to the eyes | assumed | 4.9 | 10.5 | 0.6 | 1.3 | 4.3 |
| both | assumed | 5.2 | 11.1 | 0.5 | 1.3 | 4.6 |
| nothing | known | 3.7 | 8.4 | 0.5 | 3.1 | 1.2 |
| pupil distance | known | 3.7 | 7.6 | 0.5 | 3.1 | 1.3 |
| distance to the eyes | known | 2.2 | 3.9 | 0.6 | 1.2 | 1.1 |
| both | known | 2.2 | 3.7 | 0.5 | 1.0 | 1.2 |

Across, depth and up are median errors along one direction.

## Decision
- `promote`

## Conclusion
Depth is weak, as expected, and the lid angle matters as much: 5 degrees moves the reported
height by about 4 cm. One tape measurement of the distance plus the lid angle gives 2.2 cm in the
median case. Without either, about 7 cm. Asking for the pupil distance adds little.

## Next Step
Run the whole chain on images, so that finding the face in the picture is included. With a Mac:
read the lid angle (MacBooks since 2019 are reported to have a sensor, for example through
[maclidsensor](https://pypi.org/project/maclidsensor/); not tried), and compare positions with
a ruler.

## Notes
Not included: a face that is not found, hair or glasses over the points, poor light, a camera
whose place in the screen differs from `see/camera.py`, and delay while the head moves.
