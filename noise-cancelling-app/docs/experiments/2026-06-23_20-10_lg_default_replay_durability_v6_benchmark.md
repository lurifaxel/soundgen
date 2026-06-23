# Experiment: LG default replay durability v6 benchmark

## Status
- `done`
- Start time: 2026-06-23 20:10 UTC

## Purpose
Check whether the v6 replay-selected LG default candidate improves hardware quieting relative to the prior replay family.

## Hypothesis
The v6 replay cell may hold up better on hardware than the earlier trial-04 family.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected candidate settings from `runs/tmp_replay_check_lg_default_loose_r1_v6/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop after one bounded benchmark run.

## Results
- The five-round benchmark completed.
- Candidate mean final-hold reduction was `-9.338 dB`.
- Canonical mean final-hold reduction was `-11.778 dB`.
- Candidate beat canonical by `2.440 dB`.
- Candidate passed the script benchmark gate and the stronger relative gate.
- The absolute source-only target was still not met.

## Conclusion
The v6 replay family is better than the earlier live family, but it still does not hit the absolute objective.
