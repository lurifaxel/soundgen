# Experiment: LG default earlier-round replay sweep

## Status
- `completed`
- Start time: 2026-06-23 21:05 UTC

## Purpose
Replay the earlier live benchmark rounds to see whether one of them produces a better offline candidate than the later replay searches.

## Hypothesis
An earlier hardware round may contain a replayable cell with better absolute behavior than the later round-04 and round-05 artifacts.

## Control
The later live replay searches from round-04 and round-05.

## Variable
The round-01 and round-02 live quiet-spot artifacts from the hardware benchmark.

## Primary Metric
Replay durability score and centered raw-capture reduction.

## Stop Condition
Stop after one replay pass per source artifact.

## Result
- Round 01 replay selected `raw_capture_rms_reduction_db = -16.304564612617668`.
- Round 02 replay selected `raw_capture_rms_reduction_db = -9.923488563834212`.
- Neither earlier round beat the current replay frontier.
- The sweep did not produce a better hardware candidate.
