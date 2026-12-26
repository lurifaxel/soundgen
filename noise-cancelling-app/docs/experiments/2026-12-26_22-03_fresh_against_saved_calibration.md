# Experiment: is the saved calibration as good as a fresh one?

## Status
- `done`. 2026-12-26, phone propped, nobody at the Mac.

## Method
`runs/fresh_vs_saved.py` (local): fresh ear calibration, then a restart on the saved one, four times, each with `c`
at the phone's spot. 150 Hz from the other MacBook at 60, Mac volume 55. Rehearsed first on the made-up desk.

## Results
Runs `runs/live-ears/20261226-220346-473474` to `-221004-658395`, eight in turn, fresh then saved.

Left ear, dB quieter, on against off.

| Round | Fresh | Saved | Speaker test apart |
| --- | --- | --- | --- |
| 1 | 27.1 | 23.4 | 0.049 |
| 2 | 13.9 | 36.3 | 0.053 |
| 3 | 21.6 | 26.1 | 0.047 |
| 4 | 25.0 | 22.8 | 0.030 |
| median | 23 | 25 | |

- Quiet after 29 to 30 s fresh, 13 s saved. All saved runs reused without the phone.
- With nothing moved, the speaker test read close to its 0.05 limit.

## Limits
One spot, one pitch, minutes apart. A single check swings by 10 to 20 dB.

## Decision
`keep` the saved start. `tune` the limit.

## Next Step
Set the limit from how far a moved Mac reads against these unmoved ones.
