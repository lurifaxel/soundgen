# Experiment: LG default live v4 replay hardware benchmark

## Status
- `failed`
- Start time: 2026-06-23 20:50 UTC

## Purpose
Validate the round-04 replay-selected cell on hardware with a bounded five-round benchmark.

## Hypothesis
The round-04 replay-selected cell will hold up better on hardware than the earlier replay-search cells.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected candidate settings from `runs/tmp_lg_default_live_v4_replay_search/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop after one bounded benchmark run.

## Results
- The five-round benchmark completed.
- Candidate mean final-hold reduction was `-8.845 dB`.
- Canonical mean final-hold reduction was `-0.862 dB`.
- Candidate trailed canonical by `7.984 dB`.
- The benchmark failed.

## Conclusion
The round-04 replay family still did not reach the hardware target.
