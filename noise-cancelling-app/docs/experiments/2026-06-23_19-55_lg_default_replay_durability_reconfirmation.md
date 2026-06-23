# Experiment: LG default replay durability reconfirmation

## Status
- `failed`
- Start time: 2026-06-23 19:55 UTC

## Purpose
Rerun the best known replay-selected LG default hold benchmark on hardware after the offline search improvements.

## Hypothesis
The replay-selected durable candidate still beats canonical, even after the offline search harness changed.

## Control
The earlier trial-04 replay durability benchmark.

## Variable
The current hardware environment and a fresh five-round benchmark run.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop after one bounded benchmark run.

## Results
- The five-round benchmark completed.
- Candidate mean final-hold reduction was `-10.096 dB`.
- Canonical mean final-hold reduction was `-5.909 dB`.
- Candidate mean absolute source-only reduction stayed below target.
- The candidate did not pass the benchmark gate.

## Conclusion
The replay-selected family still does not meet the absolute hardware target.
