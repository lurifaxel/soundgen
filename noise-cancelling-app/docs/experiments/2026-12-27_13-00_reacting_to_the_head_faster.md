# Reacting to the head faster (from saved camera logs and simulation)

## Status
- `done`. Cloud container, 2026-12-27, about 12:50 to 13:20 UTC. Written after the runs. Nothing played.

## Where the time went
From the camera seeing the head move to the sound changing, by the code:

- `HeadPosition.offset` is the median of the last 15 sightings at 12 a second: about 0.6 s behind a moving head.
- A new aim was set after a reading of the noise but played only with the next reading: another 0.6 s.

## Changed
- A new aim is played at once, between readings (`EarFollower.turn`).
- The aim follows `HeadPosition.ahead`: a line through the sightings of the last 0.3 s, carried 0.2 s on, only when
  the head is faster than about 4 cm/s and by 4 cm at most. `offset` is unchanged for noting places that are held.

## Method
The camera logs of axel's app runs `runs/user/20261226-214457`, `-214613` and `-222602`. "Where the head was" is a
line through the sightings 0.25 s to each side, so the camera's own errors are not counted. The estimate made at
each reading is compared with that over the 0.6 s it is played, with 0.13 s from frame to estimate (assumed).

## Results
Aim behind or off the head, in cm (median / 9 in 10 under):

| | all the time | head moving (39%) |
| --- | --- | --- |
| before | 1.3 / 6.9 | 2.8 / 17.4 |
| after | 0.7 / 2.4 | 1.5 / 4.6 |

Without carrying ahead (the line only, played at once) it is 1.5 / 4.9 moving: nearly all the gain is from the two
waits, the prediction adds little.

Simulated, 100 spots at each ear, four blended, camera 1 cm off, 96 rooms: median dB at both ears by the error above.

| error | 0 cm | 1.5 cm | 2.8 cm | 4.6 cm | 7 cm | 17 cm |
| --- | --- | --- | --- | --- | --- | --- |
| 450 Hz | 10.6 | 10.0 | 8.8 | 7.3 | 5.3 | 2.3 |
| 900 Hz | 10.2 | 9.6 | 6.5 | 5.0 | 2.2 | -1.2 |

So at 900 Hz a moving head goes from 6.5 to 9.6 dB at the median error, and at the worst tenth from louder than
nothing to 5 dB.

## What it does not do
With one measurement at each ear (the default) there is nothing to re-aim from, so this changes nothing there. It
acts with `--spots`, `w` or several positions.

## Learning the real ear places from the phone's marker: not built
In `-222602` the marker's microphone sat 5 to 6 cm from the model's ear (left -4.3, -2.5, -1.9 cm; right 4.6, -1.6,
-3.6: right, towards the screen, up), with 1 to 2 cm spread. That is mostly where the phone was held, so it cannot
say where the ears are. It also would gain little: spots and positions are measured and looked up through the same
camera model, so a constant error in ear places or distance scale cancels.

## Limits
Three runs, one person, sitting. The estimate's timing is assumed, not measured on the Mac. Aims now change between
readings, in one step as before. Not tried with sound.

## Decision
`keep`

## Next Step
When sound is wanted again: `--spots` at 600 to 900 Hz, check with `c` after moving.
