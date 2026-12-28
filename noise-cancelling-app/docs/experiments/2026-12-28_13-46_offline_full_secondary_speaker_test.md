# Experiment: offline full secondary speaker test

## Status
- `done`. Started 2026-12-28 13:46 UTC.

## Purpose
Test whether the full secondary speaker test explains the late glide loss.

## Hypothesis
A full test freezes the primary command long enough to lose cancellation during drift.

## Control
Compare steady and nominal glide signals without the secondary tone.

## Variable
Introduce 93 Hz at 18 seconds. Allow the controller to perform its normal full speaker test.

## Primary Metric
Compare primary microphone reduction in the 12 to 16, 27 to 31, and 42 to 46 second windows.

## Stop Condition
Stop at 48 simulated seconds or a controller stop.

## Setup
- Scale the simulated speaker path to magnitude 0.055 at 120 Hz.
- Limit saved settings and known paths to within 1 Hz of 120 Hz.
- Use an illustrative 0.55 saved cancellation factor to target about 7 dB reduction.
- Use the existing 0.0028 primary and 0.0002 secondary peaks.
- No hardware or audio devices. The actual saved phone setting is not reproduced.
- Start from the checkout recorded in the [first replay](2026-12-28_13-44_offline_late_glide_with_secondary_tone.md).

## Setup Command
None.

## Run Command
```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_full_test
```

## Artifacts
- `scripts/simulate_glide_full_test.py` prints window scores and test intervals.

## Results
The initial run used the controller's one-round fast exit at 33.85 to 41.10 seconds.
Nominal windows were -6.87, -6.88 and -4.96 dB with the extra tone.
Without it, the nominal windows were -6.87, -6.88 and -6.89 dB.
Steady late change was -6.84 dB with the extra tone and -6.92 dB without it.

The hardware test took 13.65 seconds across two rounds.
Repeat with the quick exit disabled and the secondary introduced at 10 seconds.
This aims to align the test with the observed hardware interval.
Use `OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_full_test --two-rounds`.

The two-round replay used a 10 s secondary onset and disabled the one-round fast exit.
The nominal full test ran from 25.85 to 38.90 s, close to the observed 24.96 to 38.61 s.

| Signal | 12 to 16 s | 27 to 31 s | 42 to 46 s |
| --- | --- | --- | --- |
| Steady, no extra | -6.92 | -6.95 | -6.92 dB |
| Steady, extra | -6.92 | -7.02 | -6.81 dB |
| Nominal, no extra | -6.87 | -6.88 | -6.89 dB |
| Nominal, extra | -6.87 | -6.72 | -5.15 dB |

The primary command magnitude remained 0.0283 across the nominal test.
No controller stopped. The speaker path and saved factor are illustrative.

The full test produced 1.73 dB of late nominal loss against its control.
The hardware comparison lost about 4.5 dB between its middle and late windows.
This supports testing the frozen-command mechanism, but does not explain the full measured loss.

## Next Step
Compare frozen command phase and estimated source level against synchronized hardware logs.
