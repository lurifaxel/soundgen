# Experiment: LG 180 Hz offline quick screen

## Status
- `completed`
- Start time: 2026-06-24 10:04 UTC
- End time: 2026-06-24 10:04 UTC

## Purpose
Find a stronger offline candidate for the LG `default` fast loop before the next hardware promotion.

## Hypothesis
The quick simulation screen will surface a controller that beats the current narrowband profile on the offline validation set.

## Control
The current narrowband profile in `src/anc_profiles.py`.

## Variable
Run `tests/optimize_sim.py --mode quick` against the current search space.

## Primary Metric
Simulation `robust_score` and threshold pass status.

## Stop Condition
Stop after one quick optimization run.

## Setup
- Device(s): Mac simulation only
- Signal type: ANC simulation scenarios
- Control path: `tests/optimize_sim.py`
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode quick`

## Procedure
1. Run the quick optimizer once.
2. Inspect the selected config and validation metrics.
3. Use the winner only if it is better than the current narrowband profile.

## Expected Failure Mode
The quick screen fails to improve the current narrowband profile.

## Artifacts
- `runs/sim_optimization.json`

## Results
- The quick screen selected `filter_len=48`, `step_size=0.02812`, `leak=1e-5`, `output_limit=1.0`.
- Validation `robust_score` was `14.763172741410331`.
- The candidate passed thresholds.
- The new winner improved the offline score over the current narrowband profile.

## Decision
- `promote`

## Conclusion
- The fast loop has a stronger offline candidate than the previous narrowband profile.

## Next Step
Promote the new offline winner into the LG `narrowband` profile and rerun the one-round hardware smoke.
