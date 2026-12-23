# Experiment: re-aiming from the camera in the guided run

## Status
- `done` in the made-up room, `planned` on hardware.
- Date: 2026-12-23.

## Purpose
[Blending measured positions](2026-12-23_07-20_blending_measured_positions.md) was only tried in a
model. Does the whole run (measure, follow, re-aim from the head's movement) work end to end?

## Hypothesis
After a 5 cm head movement, re-aiming is at least 3 dB quieter than leaving the aim as it was.

## Control
The made-up room of `first_run/rehearsal.py`: two tones (150 and 300 Hz), 1% reading error, a camera
that sees the movement exactly. The same hold at each ear compares both aims.

## Variable
Aim updated from the head's position, or left as first set.

## Primary Metric
Reduction at each ear in dB after moving 5 cm to the right, between measured places.

## Run Command
```bash
python scripts/first_run.py --rehearse --positions 3   # or 5; press Enter at each step
```

## Results

| Positions measured | Ear | Re-aimed | Not re-aimed |
| --- | --- | --- | --- |
| 3 | left | 31.8 | 22.8 |
| 3 | right | 29.2 | 11.0 |
| 5 | left | 33.9 | 22.5 |
| 5 | right | 22.0 | 11.1 |

## Decision
- `promote`

## Conclusion
The pieces work together. The figures above are not what to expect: the head moved exactly sideways,
between two measured places, the camera was perfect, the reading errors were 1% and the positions exact.

The model of [blending](2026-12-23_07-20_blending_measured_positions.md), with 4% reading errors, 2 cm
position errors, camera errors and movement in any direction, is the better guide (200 and 300 Hz):

| Moved | Keep | Blend of 3 | Blend of 5 |
| --- | --- | --- | --- |
| 5 cm | 12.2, 9.5 | 12.7, 9.6 | 15.9, 13.8 |
| 10 cm | 9.2, 6.6 | 9.9, 6.6 | 13.1, 11.1 |

The direction matters most. In the same model with the head moving only sideways and a perfect
camera, 3 positions gain 2 to 4.5 dB at 5 cm. So 3 positions are not worth their holds; 5 gain about 4 dB.

## Next Step
`python scripts/first_run.py --positions 5` on the Mac, after a first run with one position works.
