# Experiment: LG default live validation tuned gain

## Status
- `done`
- Start time: 2026-06-23 08:33 UTC
- End time:   2026-06-23 08:33 UTC

## Purpose
Validate the replay-selected live gate parameters on the LG `default` hold path.

## Hypothesis
If the replay-selected gate is durable, a 3-round LG benchmark should beat the canonical hold mean without increasing variance.

## Control
- Canonical LG hold benchmark on the same device pair

## Variable
- Predictive live settings: confidence, stability, and complex gain

## Primary Metric
- Candidate minus canonical final-hold reduction mean

## Stop Condition
- Stop after two benchmark passes with different predictive settings

## Setup
- Device(s): LG H870, JBL Flip 5, MacBook Pro Speakers
- Run outputs:
  - `runs/lg_default_hold_margin_benchmark/20260623-082405_lg_default_hold_margin_benchmark`
  - `runs/lg_default_hold_margin_benchmark/20260623-082853_lg_default_hold_margin_benchmark`

## Results
- With `min_confidence_db=3.0`, `min_stability_score=0.25`, and `complex_gain=0.5625`, the candidate beat canonical on mean hold reduction by `1.03 dB`.
- That same run still had worse candidate variance than canonical.
- With `min_confidence_db=5.0`, `min_stability_score=0.5`, and `complex_gain=0.5625`, the candidate lost to canonical by `1.60 dB` on mean hold reduction.

## Decision
- `not yet`

## Conclusion
- The replay-selected gain helps mean hold reduction.
- The remaining blocker is variance and round-to-round durability, not just the live gain setting.

