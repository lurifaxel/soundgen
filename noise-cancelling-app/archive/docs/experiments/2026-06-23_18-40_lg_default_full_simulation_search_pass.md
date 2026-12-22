# Experiment: LG default full simulation search pass

## Status
- `done`
- Start time: 2026-06-23 18:40 UTC

## Purpose
Run the full simulation optimizer to see whether a broader offline search finds a more durable LG `default` candidate than the current replay frontier.

## Hypothesis
A full offline pass over the simulation grid will surface a candidate with stronger validation and phone-like behavior than the quick screen alone.

## Control
The current replay frontier and the latest quick simulation winner.

## Variable
Run the optimizer in full mode so every candidate is evaluated against train, validation, phone-validation, and no-signal slices.

## Primary Metric
Best candidate `passed_thresholds` status, validation robust score, and phone-validation worst-case reduction.

## Stop Condition
Stop after one full optimizer run and one result review.

## Result
- The full optimizer found a better simulation winner.
- Best config: `filter_len=80`, `step_size=0.0225`, `leak=1e-5`, `output_limit=0.7`.
- Best validation robust score: `12.266801002796912`.
- Best phone-validation robust score: `13.306923235585124`.
- The new winner passed all thresholds.
