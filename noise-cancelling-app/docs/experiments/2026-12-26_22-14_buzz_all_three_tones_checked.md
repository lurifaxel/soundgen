# Experiment: the three-tone buzz again, with all tones taken in

## Status
- `done`. 2026-12-26, phone propped.

## Method
Ear mode at 562229f (PR 256), `buzz-150Hz.wav` at player volume 26, Mac volume 70, fresh calibration, `c` at the left
ear. `runs/live-ears/20261226-221414-476053`.

## Results
| dB quieter | 150 Hz | 300 Hz | 450 Hz | all |
| --- | --- | --- | --- | --- |
| built-in, left | 20 | 14 | 19 | |
| built-in, right | 19 | 16 | 16 | |
| `c`, left | 23 | 8 | 14 | 18.4 |

- The per-tone `c` figures are worked out from its logged readings; the app gives the total.
- It warned that 300 Hz fits poorly at both ears (58%, 59%), and 300 Hz did worst.
- Cancelling 38 s after the start.

## Limits
One run, one spot, right ear not checked, nobody listening.

## Decision
`keep`. Have axel listen.

## Next Step
Find why 300 Hz fits poorly; the takes are now saved with the run.
