# Experiment: LG default replay matrix durability check

## Status
- `done`
- Start time: 2026-06-23 08:12 UTC
- End time:   2026-06-23 08:12 UTC

## Purpose
Inspect the new replay perturbation matrix for the LG `default` hold path and see whether it isolates a durable gate candidate.

## Hypothesis
If the replay matrix is informative, one cell should rank clearly above the others once stale telemetry and update mismatch penalties are taken into account.

## Control
- Latest LG predictive 180 Hz replay artifact from `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search`
- Same replay scoring path used by the current controller surrogate

## Variable
- Replay matrix settings over raw-window, confidence, stability, and complex-gain

## Primary Metric
- Durability-ranked replay cell score

## Stop Condition
- Stop after one replay matrix pass and one ranking summary

## Setup
- Device(s): none, offline replay only
- Replay output: `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay_matrix`

## Results
- The matrix contained 16 cells.
- The best ranked cell was `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`.
- That cell kept the replay-winning `complex-step normalization` variant on top.
- `raw_window_sec=0.1` consistently shifted the best variant to `error-window length`, but with much weaker improvement.
- `update_mismatch_count` stayed at `2` across all cells.
- `replayed_update_count` stayed at `2` across all cells.
- `stale_sample_count` stayed at `7` and `freeze_reason` stayed `stale_telemetry`.

## Decision
- `useful`

## Conclusion
- The replay matrix does separate weaker and stronger raw-window choices.
- The current blocker is still stale telemetry and replay mismatch behavior, not the absence of a ranking harness.

