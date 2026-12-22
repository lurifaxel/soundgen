# Current Understanding: LG default-source hold-margin improvement

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 12:11 UTC`
- Scope: the LG H870 `default` source and the canonical 180 Hz 10-second hold benchmark

## What We Know
- The canonical LG benchmark still runs repeatably and produces the same report schema.
- The hold-margin candidate is sensitive to small hold-profile changes.
- Several candidate profiles produced at least one strong round.
- The best single candidate round in the latest sweep reached `1.633180643627405 dB`.
- The best three-round aggregate so far still missed the `0.5 dB` improvement target.

## What Seems Non-Viable
- Relock-only tuning as the sole lever.
- Predictive tracking without careful thresholding.
- Treating a single strong round as evidence of a stable gain.

## What Still Looks Plausible
- A small, systematic parameter sweep over predictive confidence, horizon, and relock count.
- A benchmark metric that keeps the canonical comparator but reduces outlier sensitivity.
- A future geometry change if the LG `default` path remains unstable after one more structured search.

## Current Constraint
- Final-hold volatility dominates the outcome more than the choice of one exact candidate profile.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile with the same report schema.
- Candidate variants tested: relock-only, predictive tracking, predictive plus relock, and tighter predictive thresholds.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `relock`: the correction loop used when the hold starts to drift.
- `predictive track`: a segment-wise hold controller that nudges the candidate based on recent control segments.

## Most Useful Next Experiments
- Sweep a small grid of predictive thresholds and relock counts.
- Compare mean and median candidate-vs-canonical deltas from the same run set.
- If the sweep still misses, revisit whether the benchmark geometry needs a change.

## What To Change
- Predictive confidence threshold.
- Predictive horizon.
- Final-hold relock count.
- Possibly the aggregate statistic used for the comparator.

## What Not To Spend Time On
- More one-off manual tuning of a single candidate profile.
- Reworking the baseline report schema.
- Reopening the LG source choice.

## Evidence Links
- [2026-06-18_11-08_lg_default_hold_margin_candidate.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_11-08_lg_default_hold_margin_candidate.md)
- [runs/lg_default_hold_margin_benchmark/20260618-115517_lg_default_hold_margin_benchmark/summary.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_hold_margin_benchmark/20260618-115517_lg_default_hold_margin_benchmark/summary.json)
- [runs/lg_default_hold_margin_benchmark/20260618-120336_lg_default_hold_margin_benchmark/summary.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_hold_margin_benchmark/20260618-120336_lg_default_hold_margin_benchmark/summary.json)
- [runs/lg_default_hold_margin_benchmark/20260618-114700_lg_default_hold_margin_benchmark/summary.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_hold_margin_benchmark/20260618-114700_lg_default_hold_margin_benchmark/summary.json)

## Notes
- The latest sweep is informative, not decisive.
- The goal remains active, but the next step should be a structured sweep rather than more ad hoc guessing.
