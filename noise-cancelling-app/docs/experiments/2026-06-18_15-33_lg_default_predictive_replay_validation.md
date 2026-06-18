# Experiment: LG default predictive replay validation

## Status
- `done`
- Start time: 2026-06-18:15-27-57
- End time:   2026-06-18:15-33-00

## Purpose
Use the existing replay path as a narrow simulation surrogate for the latest LG `default` predictive hold artifacts.

## Hypothesis
If replay can separate the candidate update rules on the saved raw audio, then the next live stabilization step can stay narrow and measurable.

## Control
- Same predictive 180 Hz artifact set from the latest LG run.
- Same replay harness and raw-audio scoring path.

## Variable
- Candidate transition rule selection in replay.

## Primary Metric
- Predicted residual tone improvement for each replayed control-law variant.

## Stop Condition
- Stop after one replay pass and one summary extraction.

## Setup
- Device(s): none, offline replay only.
- Artifact run: `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search`
- Replay output: `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay`

## Results
- Replay found one raw capture pair and produced a non-empty variant ranking.
- `complex-step normalization` and `fallback/relock logic` tied for the best predicted improvement at `13.127962500872684 dB`.
- `confidence gating` followed at `12.041199826559236 dB`.
- `update clipping` improved by `4.536944361446217 dB`.
- `raw_capture_failure_mode` remained non-empty, so the run still reflects a real control-versus-candidate delta.

## Decision
- `useful`

## Conclusion
Replay is useful here as a narrow simulator, but only for ranking small transition rules against saved raw audio.

## Next Step
Promote the narrow replay-winning gating behavior into the live tracker and verify it on the LG benchmark.
