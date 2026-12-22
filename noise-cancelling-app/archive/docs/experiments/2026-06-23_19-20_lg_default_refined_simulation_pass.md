# Experiment: LG default refined simulation pass

## Status
- `done`
- Start time: 2026-06-23 19:20 UTC

## Purpose
Run a second full simulation search around the current best profile to look for a nearby controller seed with better durability and phone-like behavior.

## Hypothesis
The first full winner was close but not enough for hardware.
A refined pass around that winner may find a better nearby profile.

## Control
The current narrowband profile winner from the previous full simulation pass.

## Variable
Run the optimizer in full mode again, using the persisted best config as the refinement seed.

## Primary Metric
Best candidate `passed_thresholds` status, validation robust score, and phone-validation worst-case reduction.

## Stop Condition
Stop after one full optimizer run and one result review.

## Result
- The refined full optimizer found a better simulation winner.
- Best config: `filter_len=64`, `step_size=0.0225`, `leak=1e-5`, `output_limit=0.9`.
- Best validation robust score: `13.819540285492096`.
- Best phone-validation robust score: `13.301902835242599`.
- The new winner passed all thresholds.
