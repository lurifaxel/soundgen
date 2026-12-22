# Experiment: LG default replay-winner gate promotion replay

## Status
- `planned`
- Start time: 2026-06-23:06-51-00

## Purpose
Re-run the narrow replay pass for the latest LG `default` raw artifact before any live validation.

## Hypothesis
If replay still ranks the normalized complex-step or fallback/relock gate ahead of the current rule, then the next live benchmark stays bounded and measurable.

## Control
- Same LG replay harness.
- Same latest predictive 180 Hz raw artifact.

## Variable
- Promoted replay gate versus the current live rule.

## Primary Metric
- Predicted replay improvement and winner ranking.

## Stop Condition
- Stop after one replay pass and one summary extraction.

## Setup
- Device(s): none, offline replay only.
- Artifact run: `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search`
- Replay output: `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay`

## Setup Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search --output-dir runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay --raw-window-sec 0.2`

## Procedure
1. Run replay on the latest predictive 180 Hz artifact.
2. Inspect the winner ranking and predicted improvement.
3. Decide whether the live benchmark should follow.

## Expected Failure Mode
Replay does not separate the promoted gate from the current rule by enough margin.

## Artifacts
- `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay/replay_report.json`

## Notes
- This is replay-only. No live hardware validation yet.
