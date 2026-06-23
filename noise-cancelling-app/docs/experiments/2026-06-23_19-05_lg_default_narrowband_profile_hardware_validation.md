# Experiment: LG default narrowband profile hardware validation

## Status
- `blocked`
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
- The hardware benchmark failed before scoring.
- `JBL Flip 5` was not resolvable as a Mac output device.
- The current Mac output list only exposed built-in and virtual devices.
