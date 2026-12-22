# Experiment: LG default refined narrowband profile hardware validation

## Status
- `failed`
- Start time: 2026-06-23 19:35 UTC

## Purpose
Validate the refined narrowband controller profile from the second full simulation pass on live LG `default` hardware.

## Hypothesis
The refined narrowband profile will improve live hold behavior relative to the prior live profile and move closer to the absolute target.

## Control
The previous narrowband hardware validation and the replay-selected live profile.

## Variable
The updated narrowband controller profile in `src/anc_profiles.py`.

## Primary Metric
Five-round mean absolute source-only reduction.

## Stop Condition
Stop after one phone prep and one bounded hardware benchmark run.

## Result
- The phone prep succeeded.
- The hardware benchmark completed but failed the acceptance gate.
- Five-round mean source-only baseline RMS was `-59.231619816660036 dBFS`.
- Five-round mean final-hold reduction was `-8.594889159639916 dB`.
- `1 / 5` rounds were positive on final-hold reduction.
- The refined profile improved the live metric slightly, but not enough to clear the absolute target.
