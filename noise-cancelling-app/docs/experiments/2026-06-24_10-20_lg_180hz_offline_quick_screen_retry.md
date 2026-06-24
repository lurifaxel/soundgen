# Experiment: LG 180 Hz offline quick screen retry

## Status
- `failed`
- Start time: 2026-06-24 10:20 UTC
- End time: 2026-06-24 10:20 UTC

## Purpose
Check whether a fresh quick offline screen can find a stronger LG `default` candidate than the currently promoted hardware profile.

## Hypothesis
A narrow adaptive screen around the saved best config will surface a better source-only candidate without reopening the full grid.

## Control
The promoted offline winner from the prior quick screen, currently used as the live `narrowband` profile.

## Variable
Rerun `tests/optimize_sim.py --mode quick` against the current saved best config.

## Primary Metric
Validation robust score, validation worst-case reduction, and whether the shortlisted best beats the current promoted profile.

## Stop Condition
Stop after one quick offline screen and one result review.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: current persisted best config, quick screening limit, top-k shortlist
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: `859676026e5de053d52062f792fac8174385600f`
- Hardware check: not required for this pass

## Setup Command
None.

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode quick`

## Procedure
1. Inspect the current saved best config.
2. Run the quick optimizer once.
3. Compare the shortlisted winner with the promoted profile.
4. Keep the current profile if the screen does not clearly improve validation quality.

## Expected Failure Mode
The quick screen finds a candidate, but it is weaker than the current promoted profile on validation quality.

## Artifacts
- `runs/sim_optimization.json`

## Results
- The quick screen returned `filter_len=64`, `step_size=0.03`, `leak=1e-5`, `output_limit=0.7`.
- Training and validation remained positive, but the validation robust score and worst-case reduction were weaker than the current promoted profile.
- The screen did not justify a hardware promotion.

## Decision
- `discard`

## Conclusion
- The offline frontier moved, but not in the right direction for hardware promotion.

## Next Step
Broaden the offline search or change the ranking signal before retrying hardware.

