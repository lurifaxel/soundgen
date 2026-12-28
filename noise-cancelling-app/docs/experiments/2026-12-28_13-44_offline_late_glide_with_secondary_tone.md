# Experiment: offline late glide with a secondary tone

## Status
- `done`. Started 2026-12-28 13:44 UTC.

## Purpose
Reproduce the late loss in the [phone comparison](2026-12-28_13-32_optional_recalibrated_steady_and_glide.md).

## Hypothesis
A 93 Hz tone introduced during playback may reduce 120 Hz cancellation more strongly during a nominal glide.

## Control
Run steady and nominal glide signals without the secondary tone.

## Variable
Add a 93 Hz tone at 18 seconds to each signal. Use 0.0002 peak against a 0.0028 primary.

## Primary Metric
Compare primary-tone reduction in the 12 to 16, 27 to 31, and 42 to 46 second windows.

## Stop Condition
Stop at 48 simulated seconds or a controller stop. Stop on unexpected replay errors.

## Setup
- Simulated Mac and existing saved-setting model only. No hardware or audio devices.
- Use the existing glide phase, speaker paths and controller.
- Checkout before the run: ad3d9f24dcd021e6d5a0153bec14805cc7c3ecaf.

## Setup Command
None.

## Run Command
```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_secondary
```

## Artifacts
- `scripts/simulate_glide_secondary.py` prints window metrics and controller observations.

## Results
The score is modeled listening-point change. Negative values mean quieter.

| Signal | 12 to 16 s | 27 to 31 s | 42 to 46 s |
| --- | --- | --- | --- |
| Steady, no extra | -15.54 | -16.47 | -16.40 dB |
| Steady, extra | -15.54 | -16.47 | -15.99 dB |
| Nominal, no extra | -8.37 | -8.41 | -8.43 dB |
| Nominal, extra | -8.37 | -8.41 | -8.35 dB |

Both extra-tone runs completed the 93 Hz test at 35.7 s.
The steady and nominal command magnitudes remained near 0.0048 and 0.0035 across the test.
Nominal updates skipped from 33.9 to 36.7 s. No controller stopped.

## Decision
`repeat` with a measured source or path change.

## Conclusion
The secondary tone and its test did not reproduce the late loss in this model.
The listening proxy differs from the phone measurement and cannot establish the real cause.

## Next Step
Compare any observed loss with the steady control and the saved phone windows.
