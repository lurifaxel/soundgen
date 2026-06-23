# Experiment: LG default live v6 replay hardware benchmark

## Status
- `failed`
- Start time: 2026-06-23 20:28 UTC

## Purpose
Validate the replay-selected v6 cell on hardware with a bounded five-round benchmark.

## Hypothesis
The replay-selected v6 cell will preserve enough absolute quieting to beat the current hardware baseline.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected candidate settings from `runs/tmp_lg_default_live_v6_replay_search/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop after one bounded benchmark run.

## Results
- The five-round benchmark completed.
- Candidate mean final-hold reduction was `-6.351 dB`.
- Canonical mean final-hold reduction was `-3.589 dB`.
- Candidate trailed canonical by `2.762 dB`.
- The benchmark failed.

## Conclusion
The v6 replay family did not hold up on hardware.
