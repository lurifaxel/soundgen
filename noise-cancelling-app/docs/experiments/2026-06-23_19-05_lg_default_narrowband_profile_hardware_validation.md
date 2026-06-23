# Experiment: LG default narrowband profile hardware validation

## Status
- `failed`
- Start time: 2026-06-23 19:05 UTC

## Purpose
Validate whether the updated narrowband controller profile from the full simulation winner improves the live LG `default` benchmark.

## Hypothesis
The lower-gain, shorter narrowband profile will reduce hardware hold variance and improve absolute source-only quieting.

## Control
The prior LG default acceptance benchmark and replay-selected live profile.

## Variable
The updated narrowband controller profile in `src/anc_profiles.py`.

## Primary Metric
Five-round mean absolute source-only reduction.

## Stop Condition
Stop after one phone prep and one bounded hardware benchmark run.

## Result
- The phone prep succeeded.
- The hardware benchmark completed but failed the acceptance gate.
- Five-round mean source-only baseline RMS was `-60.68167412361544 dBFS`.
- Five-round mean final-hold reduction was `-9.185999013506654 dB`.
- `2 / 5` rounds were positive on final-hold reduction.
- `JBL Flip 5` is visible again and connected.
- The updated narrowband profile did not close the absolute target.
