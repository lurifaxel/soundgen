# Experiment: LG default follow-up refined simulation pass

## Status
- `failed`
- Start time: 2026-06-23 19:50 UTC

## Purpose
Run another full simulation search around the current best profile to see whether the offline winner can be tightened again.

## Hypothesis
The latest live profile is still underperforming on hardware, but a nearby offline seed may improve it further.

## Control
The current refined narrowband profile and the previous refined simulation winner.

## Variable
Run the optimizer in full mode again using the persisted best config.

## Primary Metric
Best candidate `passed_thresholds` status, validation robust score, and phone-validation worst-case reduction.

## Stop Condition
Stop after one full optimizer run and one result review.

## Result
- The pass was interrupted before it completed.
- No new offline winner was produced.
- The current best simulation winner remains the refined narrowband profile from the prior pass.
