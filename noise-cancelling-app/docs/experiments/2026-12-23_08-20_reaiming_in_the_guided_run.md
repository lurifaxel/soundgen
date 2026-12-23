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
The pieces work together and re-aiming helps. These figures are far better than the hardware will
give: the room is smooth, the tones low, the reading errors small and the camera perfect. The model
with 4% reading and 2 cm position errors gave about 4 dB of gain, not 9 to 18.

## Next Step
`python scripts/first_run.py --positions 3` on the Mac, after a first run with one position works.
